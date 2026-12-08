from __future__ import annotations

import json
import random
import shutil
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fabric.errors import PermissionDenied, StateError  # noqa: E402
from fabric.formal.invariants import (  # noqa: E402
    InvariantViolation,
    assert_composition_invariants,
    assert_derived_invariants,
    assert_permission_invariants,
)
from fabric.permission import (  # noqa: E402
    PermissionService,
    mac_with_secret,
    verify_with_secret,
)
from fabric.runtime import FabricRuntime  # noqa: E402
from fabric.types import LayoutRect  # noqa: E402
from scripts.gen_manifests import main as gen_manifests  # noqa: E402

DEMO_SECRET = bytes.fromhex("11" * 32)


def _install_three(rt: FabricRuntime) -> None:
    from apps.integrity_verify.module import ingest
    from apps.report_builder.module import build
    from apps.text_browse.module import browse_text, emit_digest

    rt.install_app_manifest(ROOT / "apps/text_browse/manifest.app.json")
    rt.install_app_manifest(ROOT / "apps/integrity_verify/manifest.app.json")
    rt.install_app_manifest(ROOT / "apps/report_builder/manifest.app.json")
    rt.install_module_manifest(ROOT / "apps/text_browse/manifest.module.json")
    rt.install_module_manifest(ROOT / "apps/integrity_verify/manifest.module.json")
    rt.install_module_manifest(ROOT / "apps/report_builder/manifest.module.json")
    rt.register_handler("mod.text.browse", "browse", browse_text)
    rt.register_handler("mod.text.browse", "emit", emit_digest)
    rt.register_handler("mod.integrity.verify", "ingest", ingest)
    rt.register_handler("mod.report.builder", "build", build)


class MaximaFormalTest(unittest.TestCase):
    def setUp(self) -> None:
        gen_manifests()
        self.tmp = Path(tempfile.mkdtemp(prefix="fabric-maxima-"))
        self.rt = FabricRuntime(self.tmp / "runtime", identity_secret=DEMO_SECRET)
        _install_three(self.rt)
        self.resource = "file:fixtures/sample.txt"
        for mid in (
            "mod.text.browse",
            "mod.integrity.verify",
            "mod.report.builder",
        ):
            self.rt.start_module(mid)
            self.rt.split_module(mid)
            self.rt.permissions.grant(
                self.rt.subject_of(mid),
                self.resource,
                ["read", "file", "dataflow", "execute", "write", "event"],
            )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_derived_source_revoke_not_bypassed_by_artifact_grant(self) -> None:
        """Adversarial: derived:* alone must not survive source revoke."""
        sid = self.rt.subject_of("mod.report.builder")
        artifact_id = "report:deadbeefdeadbeef"
        self.rt.coordinator.register_derived(
            artifact_id,
            source_resource=self.resource,
            producer="mod.report.builder",
            digest="00" * 32,
            readers=[sid, "mod.report.builder"],
        )
        self.rt.permissions.grant(sid, f"derived:{artifact_id}", ["read"])
        self.rt.coordinator.check_derived_access("mod.report.builder", artifact_id)
        self.rt.permissions.revoke(sid, self.resource)
        with self.assertRaises(PermissionDenied):
            self.rt.coordinator.check_derived_access("mod.report.builder", artifact_id)
        with self.assertRaises(InvariantViolation):
            assert_derived_invariants(self.rt, artifact_id, "mod.report.builder")

    def test_permission_mac_rejects_tamper(self) -> None:
        secret = DEMO_SECRET
        ps = PermissionService()
        ps.grant("s1", "r1", ["read"])
        snap = ps.snapshot(mac_fn=mac_with_secret(secret))
        snap["grants"][0]["kinds"] = ["read", "write", "execute"]  # tamper
        with self.assertRaises(StateError):
            PermissionService().restore(
                snap, verify_fn=verify_with_secret(secret), require_mac=True
            )

    def test_tombstone_blocks_snapshot_resurrection(self) -> None:
        ps = PermissionService()
        ps.grant("s1", "r1", ["read"])
        old = ps.snapshot(mac_fn=mac_with_secret(DEMO_SECRET))
        ps.revoke("s1", "r1")
        # Attacker presents pre-revoke snapshot with valid MAC from that moment —
        # but in-memory tombstone must still win when merging into live service.
        ps.restore(old, verify_fn=verify_with_secret(DEMO_SECRET), require_mac=True)
        with self.assertRaises(PermissionDenied):
            ps.check("s1", "r1", "read")

    def test_subject_spoof_on_cold_restore_rejected(self) -> None:
        self.rt.workspaces["ws.maxima"] = type(
            "WS",
            (),
            {
                "workspace_id": "ws.maxima",
                "name": "maxima",
                "composition_id": None,
                "layouts": {
                    "mod.text.browse": LayoutRect(0, 0, 100, 100),
                },
                "saved_at": None,
            },
        )()
        # Minimal composition for save path
        from fabric.types import CompositionRecord, WorkspaceRecord

        self.rt.workspaces["ws.maxima"] = WorkspaceRecord(
            workspace_id="ws.maxima",
            name="maxima",
            composition_id="comp.maxima",
            layouts={"mod.text.browse": LayoutRect(0, 0, 100, 100)},
        )
        self.rt.compositions["comp.maxima"] = CompositionRecord(
            composition_id="comp.maxima",
            version="1",
            members=["mod.text.browse"],
            edges=[],
            workspace_id="ws.maxima",
            auth_grants={},
        )
        path = self.rt.save_workspace("ws.maxima")
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw["modules"]["mod.text.browse"]["subject_id"] = "vid:fabric:module:attacker"
        path.write_text(json.dumps(raw, indent=2), encoding="utf-8")
        # Re-sign permissions alone wouldn't help subject spoof — remint check catches it.
        # But MAC still present on permissions; subject spoof is separate field.
        rt2 = FabricRuntime(self.tmp / "runtime", identity_secret=DEMO_SECRET)
        _install_three(rt2)
        rt2.start_module("mod.text.browse")
        from fabric.errors import FabricError

        with self.assertRaises(FabricError):
            rt2.cold_restore("ws.maxima")

    def test_concurrent_grant_revoke_check(self) -> None:
        ps = PermissionService()
        errors: list[BaseException] = []

        def worker(i: int) -> None:
            try:
                sub = f"s{i % 4}"
                res = f"r{i % 3}"
                ps.grant(sub, res, ["read", "write"])
                ps.check(sub, res, "read", raise_on_deny=False)
                if i % 5 == 0:
                    ps.revoke(sub, res)
                ps.check(sub, res, "read", raise_on_deny=False)
                assert_permission_invariants(ps)
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        with ThreadPoolExecutor(max_workers=16) as pool:
            futs = [pool.submit(worker, i) for i in range(200)]
            for f in as_completed(futs):
                f.result()
        self.assertEqual(errors, [])
        assert_permission_invariants(ps)

    def test_random_composition_mutations_preserve_invariants(self) -> None:
        edges = [
            {
                "from": "mod.text.browse",
                "to": "mod.integrity.verify",
                "capability": "ingest",
                "output_type": "TextDocument",
                "input_type": "VerifyRequest",
            },
            {
                "from": "mod.integrity.verify",
                "to": "mod.report.builder",
                "capability": "build",
                "output_type": "VerifyResult",
                "input_type": "ReportRequest",
            },
        ]
        self.rt.compose(
            "comp.maxima.fuzz",
            members=[
                "mod.text.browse",
                "mod.integrity.verify",
                "mod.report.builder",
            ],
            edges=edges,
            workspace_id="ws.maxima.fuzz",
        )
        rng = random.Random(42)
        for _ in range(40):
            op = rng.choice(["noop", "reconnect", "detach_add", "cycle_reject"])
            try:
                if op == "reconnect":
                    self.rt.reconnect("comp.maxima.fuzz", edges)
                elif op == "detach_add":
                    self.rt.detach_module("comp.maxima.fuzz", "mod.report.builder")
                    self.rt.add_module("comp.maxima.fuzz", "mod.report.builder")
                    self.rt.reconnect("comp.maxima.fuzz", edges)
                elif op == "cycle_reject":
                    bad = edges + [
                        {
                            "from": "mod.report.builder",
                            "to": "mod.text.browse",
                            "capability": "browse",
                            "output_type": "VerifyReport",
                            "input_type": "BrowseRequest",
                        },
                        {
                            "from": "mod.text.browse",
                            "to": "mod.report.builder",
                            "capability": "build",
                            "output_type": "TextDocument",
                            "input_type": "ReportRequest",
                        },
                    ]
                    # May or may not be a cycle depending on graph; force clear cycle
                    cyclic = [
                        {
                            "from": "mod.text.browse",
                            "to": "mod.integrity.verify",
                            "capability": "ingest",
                            "output_type": "TextDocument",
                            "input_type": "VerifyRequest",
                        },
                        {
                            "from": "mod.integrity.verify",
                            "to": "mod.text.browse",
                            "capability": "browse",
                            "output_type": "VerifyResult",
                            "input_type": "BrowseRequest",
                        },
                    ]
                    with self.assertRaises(Exception):
                        self.rt.reconnect("comp.maxima.fuzz", cyclic)
            finally:
                assert_composition_invariants(self.rt, "comp.maxima.fuzz")
                assert_permission_invariants(self.rt.permissions)

    def test_permission_property_random_ops(self) -> None:
        ps = PermissionService()
        rng = random.Random(7)
        subjects = [f"s{i}" for i in range(5)]
        resources = [f"r{i}" for i in range(5)]
        for _ in range(300):
            s = rng.choice(subjects)
            r = rng.choice(resources)
            op = rng.choice(["grant", "revoke", "check", "snap"])
            if op == "grant":
                ps.grant(s, r, rng.sample(["read", "write", "execute"], k=rng.randint(1, 3)))
            elif op == "revoke":
                ps.revoke(s, r)
            elif op == "check":
                ps.check(s, r, "read", raise_on_deny=False)
            else:
                snap = ps.snapshot(mac_fn=mac_with_secret(DEMO_SECRET))
                other = PermissionService()
                other.restore(
                    snap, verify_fn=verify_with_secret(DEMO_SECRET), require_mac=True
                )
                assert_permission_invariants(other)
            assert_permission_invariants(ps)


if __name__ == "__main__":
    unittest.main()
