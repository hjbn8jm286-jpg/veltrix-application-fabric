from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fabric.adapters.host import HostAdapter  # noqa: E402
from fabric.adapters.native import NativeAdapter  # noqa: E402
from fabric.errors import PermissionDenied  # noqa: E402
from fabric.native_matrix import build_native_interface_matrix  # noqa: E402
from fabric.portable import PORTABLE_CORE_VERSION, RUNTIME_CONTRACT  # noqa: E402
from fabric.prisma_adapter import probe_prisma_trees  # noqa: E402
from fabric.prisma_live import PRISMA_COMMIT, PrismaLiveStore  # noqa: E402


PASS = "nativitas-3a-test-only-kdf"


class Nativitas3ATest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="fabric-nativitas-"))
        self.store = PrismaLiveStore(self.tmp / "sovereign", password=PASS)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_01_pin_real_prisma(self) -> None:
        info = self.store.pin_info()
        self.assertEqual(info["prisma_commit"], PRISMA_COMMIT)
        self.assertEqual(info["adapter"], "test-not-vid")
        probe = probe_prisma_trees()
        self.assertEqual(probe["sovereign_api"], "WIRED")
        self.assertTrue(Path(probe["fabric_prisma_bin"]).is_file())

    def test_02_save_composition_and_module_state(self) -> None:
        ids = self.store.save_composition_bundle(
            composition={
                "composition_id": "cmp-3a",
                "members": [
                    "mod.text.browse",
                    "mod.integrity.verify",
                    "mod.report.builder",
                ],
                "edges": [{"from": "mod.text.browse", "to": "mod.integrity.verify"}],
            },
            workspace={"workspace_id": "ws-3a", "name": "NATIVITAS-3A"},
            module_states={
                "mod.text.browse": {"cursor": 0, "path": "fixtures/sample.txt"},
                "mod.integrity.verify": {"last_digest": None},
                "mod.report.builder": {"reports": []},
            },
            capability_refs={
                "mod.text.browse": ["browse", "emit"],
                "mod.integrity.verify": ["ingest"],
                "mod.report.builder": ["build"],
            },
            dependency_graph={
                "nodes": [
                    "mod.text.browse",
                    "mod.integrity.verify",
                    "mod.report.builder",
                ],
                "edges": [
                    ["mod.text.browse", "mod.integrity.verify"],
                    ["mod.integrity.verify", "mod.report.builder"],
                ],
            },
            authorization_ref={
                "historical": True,
                "grants_note": "not a live credential",
            },
            layout={
                "mod.text.browse": {"x": 0, "y": 0, "w": 300, "h": 200},
                "mod.integrity.verify": {"x": 310, "y": 0, "w": 300, "h": 200},
                "mod.report.builder": {"x": 620, "y": 0, "w": 300, "h": 200},
            },
            execution_evidence={
                "phase": "3A",
                "sha256_computed_on": "host-bridge-pending-native",
            },
        )
        self.assertIn("composition", ids)
        self.assertIn("module_state:mod.text.browse", ids)
        # derived report in restricted
        self.store.put_json(
            kind="execution_evidence",
            name="Report.derived.json",
            payload={"sha256": "abc", "derived": True, "subject_bound": "auditor"},
            partition="restricted",
        )
        loaded = self.store.get_json(
            name="Composition.cmp-3a.json",
            partition="public",
            subject="owner",
        )
        self.assertEqual(loaded["composition_id"], "cmp-3a")

    def test_03_differential_vistas_grant_revoke_cold(self) -> None:
        self.store.save_composition_bundle(
            composition={"composition_id": "cmp-vista", "members": ["a", "b"]},
            workspace={"workspace_id": "ws-vista", "name": "vista"},
            module_states={"mod.text.browse": {"cursor": 1}},
            authorization_ref={"epoch": 1},
            layout={"mod.text.browse": {"x": 0, "y": 0, "w": 100, "h": 100}},
            execution_evidence={"report": "private-derived"},
        )
        self.store.put_json(
            kind="execution_evidence",
            name="Report.derived.json",
            payload={"body": "derived-report-secret"},
            partition="restricted",
        )

        self.store.grant("guest", "public", "read")
        self.store.grant("analyst", "private", "read")
        self.store.grant("auditor", "restricted", "read")

        guest = self.store.project("guest")
        self.assertIn("public", guest)
        self.assertNotIn("private", guest)
        self.assertNotIn("restricted", guest)

        analyst = self.store.project("analyst")
        self.assertIn("private", analyst)
        names = [o["name"] for o in analyst["private"]]
        self.assertTrue(any(n.startswith("ModuleState.") for n in names))

        auditor = self.store.project("auditor")
        self.assertIn("restricted", auditor)

        # guest must not read private plaintext
        with self.assertRaises(PermissionDenied):
            self.store.get_json(
                name="ModuleState.mod.text.browse.json",
                partition="private",
                subject="guest",
            )

        # revoke analyst private
        gen = self.store.revoke("analyst", "private", "read")
        self.assertGreaterEqual(gen, 1)
        with self.assertRaises(PermissionDenied):
            self.store.get_json(
                name="ModuleState.mod.text.browse.json",
                partition="private",
                subject="analyst",
            )
        # project after full revoke may deny rather than empty-view — both are safe.
        try:
            vista = self.store.project("analyst")
            self.assertNotIn("private", vista)
        except PermissionDenied:
            pass

        # derived report: guest denied
        with self.assertRaises(PermissionDenied):
            self.store.get_json(
                name="Report.derived.json",
                partition="restricted",
                subject="guest",
            )

        # cold restore: new store handle, same container files
        cold = PrismaLiveStore(
            self.tmp / "sovereign",
            password=PASS,
            container_name=self.store.container_name,
        )
        self.assertTrue(cold.container_path.exists())
        self.assertTrue(cold.auth_sidecar.exists())
        with self.assertRaises(PermissionDenied):
            cold.get_json(
                name="ModuleState.mod.text.browse.json",
                partition="private",
                subject="analyst",
            )
        # guest still sees public after cold open
        g2 = cold.project("guest")
        self.assertIn("public", g2)
        # old grant does not resurrect
        with self.assertRaises(PermissionDenied):
            cold.get_json(
                name="ModuleState.mod.text.browse.json",
                partition="private",
                subject="analyst",
            )

    def test_04_portable_core_and_adapters(self) -> None:
        self.assertTrue(PORTABLE_CORE_VERSION.startswith("0.3"))
        self.assertEqual(RUNTIME_CONTRACT["composition"], "portable")
        host = HostAdapter(self.tmp / "host")
        host.enable_live_prisma(PASS)
        self.assertEqual(host.tier, "host-bridge")
        self.assertTrue(host.status()["live_prisma"])
        native = NativeAdapter()
        ready = native.readiness()
        self.assertEqual(ready["tier"], "vos-native")
        self.assertEqual(ready["status"], "BLOCKED")
        self.assertFalse(ready["production_clearance"])
        self.assertEqual(ready["live_market"], 0)

    def test_05_native_matrix_honest(self) -> None:
        matrix = build_native_interface_matrix()
        self.assertEqual(matrix["phase3b"], "BLOCKED")
        self.assertFalse(matrix["production_clearance"])
        names = {i["name"] for i in matrix["interfaces"]}
        for required in (
            "V-Kernel",
            "EL0",
            "V-IPC",
            "V-SHM",
            "Capability",
            "v_desktop",
            "Prisma native service",
            "V-ID",
        ):
            self.assertIn(required, names)
        # Do not claim V-IPC implemented without evidence
        vip = next(i for i in matrix["interfaces"] if i["name"] == "V-IPC")
        self.assertIn("UNVERIFIED", vip["status"])

    def test_06_limitations_documented(self) -> None:
        limits = self.store.limitations()
        self.assertTrue(any(".auth" in x for x in limits))
        self.assertTrue(any("clawed back" in x or "disclosed" in x for x in limits))
        dumped = json.dumps(self.store.pin_info())
        self.assertIn(PRISMA_COMMIT, dumped)


if __name__ == "__main__":
    unittest.main()
