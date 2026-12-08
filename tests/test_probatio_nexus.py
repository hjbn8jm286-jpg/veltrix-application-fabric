from __future__ import annotations

import json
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
from fabric.permission import (  # noqa: E402
    PermissionService,
    mac_with_secret,
    verify_with_secret,
)
from fabric.probatio.algebra import (  # noqa: E402
    PermissionTerm,
    compose_intersect,
    derived_requires_all_sources,
    no_expansion,
    shrink,
)
from fabric.probatio.authority import AuthContext, decide, union_enlarge_forbidden  # noqa: E402
from fabric.probatio.model_check import (  # noqa: E402
    check_dual_plane_conjunction,
    check_sm_bounded,
)
from fabric.probatio.provenance import ProvenanceGraph, ProvenanceNode  # noqa: E402
from fabric.probatio.revocation import RevocationEvent, propagate_revocation  # noqa: E402
from fabric.probatio.state_machine import (  # noqa: E402
    CompositionSM,
    Phase,
    Transition,
    restore_does_not_revive_auth,
)
from fabric.runtime import FabricRuntime  # noqa: E402
from fabric.types import CompositionRecord, LayoutRect, WorkspaceRecord  # noqa: E402
from scripts.gen_manifests import main as gen_manifests  # noqa: E402

DEMO = bytes.fromhex("11" * 32)


def _legacy_derived_or_logic(ok_source: bool, ok_art: bool) -> bool:
    """AF-SEC-01 pre-fix behavior (anti-pattern) for reproduction evidence."""
    return ok_source or ok_art


class ProbatioNexusTest(unittest.TestCase):
    def setUp(self) -> None:
        gen_manifests()
        self.tmp = Path(tempfile.mkdtemp(prefix="fabric-probatio-"))

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    # --- Dual plane / algebra ---
    def test_dual_plane_never_union_enlarge(self) -> None:
        self.assertTrue(union_enlarge_forbidden(True, False))
        d = decide(
            AuthContext(
                subject_authenticated=True,
                host_allows=True,
                prisma_allows=False,
                capability_allows=True,
                in_composition_scope=True,
                dataflow_allows=True,
                revoked=False,
                expired=False,
            )
        )
        self.assertFalse(d.allowed)
        d2 = decide(
            AuthContext(
                subject_authenticated=True,
                host_allows=False,
                prisma_allows=True,
                capability_allows=True,
                in_composition_scope=True,
                dataflow_allows=True,
                revoked=False,
                expired=False,
            )
        )
        self.assertFalse(d2.allowed)
        d3 = decide(
            AuthContext(
                subject_authenticated=True,
                host_allows=True,
                prisma_allows=True,
                capability_allows=True,
                in_composition_scope=True,
                dataflow_allows=True,
                revoked=False,
                expired=False,
            )
        )
        self.assertTrue(d3.allowed)

    def test_model_check_dual_plane(self) -> None:
        r = check_dual_plane_conjunction()
        self.assertTrue(r.ok, r.violations[:3])
        self.assertGreater(r.states_explored, 100)

    def test_capability_algebra_no_expansion(self) -> None:
        a = PermissionTerm("s", "r", frozenset({"read", "write"}))
        b = PermissionTerm("s", "r", frozenset({"read", "execute"}))
        j = compose_intersect(a, b)
        self.assertIsNotNone(j)
        assert j is not None
        self.assertEqual(j.kinds, frozenset({"read"}))
        self.assertTrue(no_expansion({"read", "write"}, {"read"}))
        self.assertFalse(no_expansion({"read"}, {"read", "write"}))
        self.assertIsNone(shrink(j, {"read"}))

    # --- Provenance + multi-level derive (Ch7) ---
    def test_multilevel_derive_revoke_source_a(self) -> None:
        g = ProvenanceGraph()
        g.add(
            ProvenanceNode(
                "A",
                "source",
                "owner",
                "private",
                1,
                meta={"resource": "src:A"},
            )
        )
        g.add(
            ProvenanceNode(
                "B", "transform", "mod.b", "private", 1, parents=["A"], module_id="mod.b"
            )
        )
        g.add(
            ProvenanceNode(
                "C", "report", "mod.c", "restricted", 1, parents=["B"], module_id="mod.c"
            )
        )
        g.add(
            ProvenanceNode(
                "D", "index", "mod.d", "restricted", 1, parents=["C"], module_id="mod.d"
            )
        )
        g.add(
            ProvenanceNode(
                "E", "summary", "mod.e", "restricted", 1, parents=["D"], module_id="mod.e"
            )
        )
        prop = propagate_revocation(
            g,
            RevocationEvent(subject="owner", resource="src:A", generation=2),
            pending_ops={"op:E:export", "op:unrelated"},
            caches={"cache:C", "cache:other"},
        )
        for n in ("A", "B", "C", "D", "E"):
            self.assertIn(n, prop.blocked_nodes)
        self.assertIn("op:E:export", prop.cancelled_ops)
        self.assertIn("cache:C", prop.cache_invalidations)
        # Multi-source: all sources required
        self.assertTrue(derived_requires_all_sources([True, True]))
        self.assertFalse(derived_requires_all_sources([True, False]))

    def test_af_sec_01_old_vs_new(self) -> None:
        # Old: artifact grant alone suffices
        self.assertTrue(_legacy_derived_or_logic(False, True))
        # New runtime: source required
        rt = FabricRuntime(self.tmp / "r1", identity_secret=DEMO)
        from apps.report_builder.module import build  # noqa: F401
        from apps.text_browse.module import browse_text  # noqa: F401

        rt.install_app_manifest(ROOT / "apps/text_browse/manifest.app.json")
        rt.install_app_manifest(ROOT / "apps/report_builder/manifest.app.json")
        rt.install_module_manifest(ROOT / "apps/text_browse/manifest.module.json")
        rt.install_module_manifest(ROOT / "apps/report_builder/manifest.module.json")
        mid = "mod.report.builder"
        rt.start_module(mid)
        sid = rt.subject_of(mid)
        resource = "file:srcA"
        art = "report:chain"
        rt.coordinator.register_derived(
            art,
            source_resource=resource,
            producer=mid,
            digest="ab",
            readers=[sid, mid],
        )
        rt.permissions.grant(sid, f"derived:{art}", ["read"])
        # no source grant
        with self.assertRaises(PermissionDenied):
            rt.coordinator.check_derived_access(mid, art)
        rt.permissions.grant(sid, resource, ["read"])
        rt.coordinator.check_derived_access(mid, art)
        rt.permissions.revoke(sid, resource)
        with self.assertRaises(PermissionDenied):
            rt.coordinator.check_derived_access(mid, art)

    # --- Snapshot / identity / tombstone (AF-SEC-02/03/05) ---
    def test_af_sec_02_mac_binds_generation(self) -> None:
        ps = PermissionService()
        ps.grant("s", "r", ["read"])
        snap = ps.snapshot(mac_fn=mac_with_secret(DEMO))
        self.assertIn("mac", snap)
        self.assertIn("tombstones", snap)
        snap2 = dict(snap)
        snap2["generation"] = 999
        with self.assertRaises(StateError):
            PermissionService().restore(
                snap2, verify_fn=verify_with_secret(DEMO), require_mac=True
            )

    def test_af_sec_03_05_restore_boundaries(self) -> None:
        rt = FabricRuntime(self.tmp / "r2", identity_secret=DEMO)
        rt.install_app_manifest(ROOT / "apps/text_browse/manifest.app.json")
        rt.install_module_manifest(ROOT / "apps/text_browse/manifest.module.json")
        rt.start_module("mod.text.browse")
        sid = rt.subject_of("mod.text.browse")
        rt.permissions.grant(sid, "file:x", ["read"])
        rt.permissions.revoke(sid, "file:x")
        rt.workspaces["ws.p"] = WorkspaceRecord(
            workspace_id="ws.p",
            name="p",
            composition_id="comp.p",
            layouts={"mod.text.browse": LayoutRect()},
        )
        rt.compositions["comp.p"] = CompositionRecord(
            composition_id="comp.p",
            version="1",
            members=["mod.text.browse"],
            edges=[],
            workspace_id="ws.p",
            auth_grants={},
        )
        path = rt.save_workspace("ws.p")
        # Tamper subject
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw["modules"]["mod.text.browse"]["subject_id"] = "vid:fabric:module:evil"
        # Keep permission MAC intact — identity spoof still fails
        path.write_text(json.dumps(raw), encoding="utf-8")
        rt2 = FabricRuntime(self.tmp / "r2", identity_secret=DEMO)
        rt2.install_app_manifest(ROOT / "apps/text_browse/manifest.app.json")
        rt2.install_module_manifest(ROOT / "apps/text_browse/manifest.module.json")
        rt2.start_module("mod.text.browse")
        from fabric.errors import FabricError

        with self.assertRaises(FabricError):
            rt2.cold_restore("ws.p")

        # Tombstone: revoke then restore older snap
        ps = PermissionService()
        ps.grant("s", "r", ["read"])
        old = ps.snapshot(mac_fn=mac_with_secret(DEMO))
        ps.revoke("s", "r")
        ps.restore(old, verify_fn=verify_with_secret(DEMO), require_mac=True)
        with self.assertRaises(PermissionDenied):
            ps.check("s", "r", "read")

    # --- Concurrency AF-SEC-04 ---
    def test_af_sec_04_concurrent_revoke_read(self) -> None:
        ps = PermissionService()
        ps.grant("s", "r", ["read", "execute"])
        n_readers = 8
        barrier = threading.Barrier(n_readers + 1)
        results: list[str] = []

        def reader() -> None:
            barrier.wait()
            for _ in range(50):
                ok = ps.check("s", "r", "read", raise_on_deny=False)
                results.append("allow" if ok else "deny")

        def revoker() -> None:
            barrier.wait()
            ps.revoke("s", "r")

        with ThreadPoolExecutor(max_workers=n_readers + 1) as pool:
            futs = [pool.submit(reader) for _ in range(n_readers)]
            futs.append(pool.submit(revoker))
            for f in as_completed(futs):
                f.result()
        # After join, must be denied (linearization: revoke happened)
        with self.assertRaises(PermissionDenied):
            ps.check("s", "r", "read")
        self.assertTrue(len(results) > 0)

    # --- State machine + restore auth ---
    def test_composition_sm_restore_no_auth(self) -> None:
        sm = CompositionSM()
        sm.step(Transition.CREATE)
        sm.step(Transition.ATTACH)
        sm.step(Transition.CONNECT)
        sm.step(Transition.GRANT, auth_ok=True)
        self.assertTrue(sm.auth_live)
        sm.step(Transition.SAVE)
        sm.step(Transition.RESTORE)
        self.assertTrue(restore_does_not_revive_auth(sm))
        with self.assertRaises(Exception):
            sm.step(Transition.EXECUTE, auth_ok=False)

    def test_model_check_sm(self) -> None:
        r = check_sm_bounded(5)
        self.assertTrue(r.ok, r.counterexamples[:2])
        self.assertGreater(r.states_explored, 10)

    # --- Noninterference (bounded) ---
    def test_noninterference_provenance_views(self) -> None:
        def build(private_label: str) -> ProvenanceGraph:
            g = ProvenanceGraph()
            g.add(
                ProvenanceNode(
                    "pub",
                    "source",
                    "owner",
                    "public",
                    1,
                    meta={"resource": "pub"},
                )
            )
            g.add(
                ProvenanceNode(
                    "priv",
                    "source",
                    "owner",
                    "private",
                    1,
                    meta={"resource": private_label, "digest": private_label},
                )
            )
            g.add(
                ProvenanceNode(
                    "rep",
                    "report",
                    "owner",
                    "restricted",
                    1,
                    parents=["priv"],
                    meta={"body_len": len(private_label)},
                )
            )
            return g

        ga = build("SECRET-AAA")
        gb = build("SECRET-BBB-DIFFERENT")
        # Low subject only sees public
        leak = ga.would_leak_via_counts("guest", {"public"}, ga, gb)
        self.assertFalse(leak)
        va = ga.view_for("guest", readable_partitions={"public"})
        vb = gb.view_for("guest", readable_partitions={"public"})
        self.assertEqual(va, vb)
        # Must not expose private digests to guest
        self.assertTrue(all(n["node_id"] != "priv" for n in va["nodes"]))

    # --- Fault injection ---
    def test_fault_missing_mac_denies_restore(self) -> None:
        ps = PermissionService()
        ps.grant("s", "r", ["read"])
        snap = ps.snapshot()  # no mac
        with self.assertRaises(StateError):
            PermissionService().restore(
                snap, verify_fn=verify_with_secret(DEMO), require_mac=True
            )

    def test_fault_prisma_unconfirmed_denies(self) -> None:
        d = decide(
            AuthContext(
                subject_authenticated=True,
                host_allows=True,
                prisma_allows=None,
                capability_allows=True,
                in_composition_scope=True,
                dataflow_allows=True,
                revoked=False,
                expired=False,
            )
        )
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "prisma_unconfirmed")

    def test_model_impl_differential_decide(self) -> None:
        """Same inputs → abstract decide matches expected conjunction."""
        for host, prisma, expect in [
            (True, True, True),
            (True, False, False),
            (False, True, False),
            (True, None, False),
        ]:
            d = decide(
                AuthContext(
                    subject_authenticated=True,
                    host_allows=host,
                    prisma_allows=prisma,
                    capability_allows=True,
                    in_composition_scope=True,
                    dataflow_allows=True,
                    revoked=False,
                    expired=False,
                )
            )
            self.assertEqual(d.allowed, expect, (host, prisma, d.reason))


if __name__ == "__main__":
    unittest.main()
