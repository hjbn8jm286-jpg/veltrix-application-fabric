from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from apps.integrity_verify.module import ingest  # noqa: E402
from apps.text_browse.module import browse_text, emit_digest  # noqa: E402
from fabric.errors import DependencyError, ManifestError, PermissionDenied  # noqa: E402
from fabric.manifest import sign_module_dict  # noqa: E402
from fabric.runtime import FabricRuntime, content_digest  # noqa: E402
from fabric.types import LayoutRect  # noqa: E402

DEMO_SECRET = bytes.fromhex("11" * 32)


class FoundatioE2ETest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="fabric-e2e-"))
        self.rt = FabricRuntime(self.tmp / "runtime", identity_secret=DEMO_SECRET)
        # Ensure manifests exist.
        from scripts.gen_manifests import main as gen

        gen()
        self.rt.install_app_manifest(ROOT / "apps/text_browse/manifest.app.json")
        self.rt.install_app_manifest(ROOT / "apps/integrity_verify/manifest.app.json")
        self.m_text = self.rt.install_module_manifest(
            ROOT / "apps/text_browse/manifest.module.json"
        )
        self.m_verify = self.rt.install_module_manifest(
            ROOT / "apps/integrity_verify/manifest.module.json"
        )
        self.rt.register_handler("mod.text.browse", "browse", browse_text)
        self.rt.register_handler("mod.text.browse", "emit", emit_digest)
        self.rt.register_handler("mod.integrity.verify", "ingest", ingest)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_13_step_real_composition(self) -> None:
        steps = []
        resource = "file:fixtures/sample.txt"
        sample = (ROOT / "fixtures/sample.txt").read_text(encoding="utf-8")
        expected_digest = content_digest(sample)

        # 1. Start two real apps/modules
        self.rt.start_module("mod.text.browse")
        self.rt.start_module("mod.integrity.verify")
        steps.append({"step": 1, "ok": True, "detail": "both modules RUNNING"})

        # 2. Register real capability modules (already installed+handlers)
        self.assertIn("browse", [c.name for c in self.m_text.capabilities])
        self.assertIn("ingest", [c.name for c in self.m_verify.capabilities])
        steps.append({"step": 2, "ok": True})

        # 3. Split from original apps
        self.rt.split_module("mod.text.browse")
        self.rt.split_module("mod.integrity.verify")
        self.assertTrue(self.rt.modules["mod.text.browse"].split_from_app)
        steps.append({"step": 3, "ok": True})

        # 4. Resize / layout
        self.rt.set_layout("mod.text.browse", LayoutRect(10, 10, 480, 320))
        self.rt.set_layout("mod.integrity.verify", LayoutRect(500, 10, 400, 320))
        self.assertEqual(self.rt.modules["mod.text.browse"].layout.w, 480)
        steps.append({"step": 4, "ok": True})

        # Grant explicit permissions (declaration alone is insufficient)
        self.rt.permissions.grant(
            self.rt.subject_of("mod.text.browse"),
            resource,
            ["read", "file", "dataflow", "execute"],
        )
        self.rt.permissions.grant(
            self.rt.subject_of("mod.integrity.verify"),
            resource,
            ["read", "execute", "dataflow"],
        )

        # 5. Compose workspace
        comp = self.rt.compose(
            "comp.foundatio.demo",
            ["mod.text.browse", "mod.integrity.verify"],
            [
                {
                    "from": "mod.text.browse",
                    "to": "mod.integrity.verify",
                    "capability": "ingest",
                }
            ],
            "ws.foundatio.demo",
            auth_grants={},  # already granted above; composition must not auto-widen
        )
        self.assertEqual(comp.members, ["mod.text.browse", "mod.integrity.verify"])
        steps.append({"step": 5, "ok": True})

        # 6–7. Real capability dataflow + real computation
        browsed = self.rt.invoke(
            "mod.text.browse", "browse", {"name": "sample.txt"}, resource=resource
        )
        self.assertEqual(browsed["digest"], expected_digest)
        self.assertEqual(browsed["text"], sample)
        emitted = self.rt.invoke(
            "mod.text.browse",
            "emit",
            {"resource": resource, "include_text": True},
            resource=resource,
            require="dataflow",
        )
        result = self.rt.transfer(
            "comp.foundatio.demo",
            {
                "from": "mod.text.browse",
                "to": "mod.integrity.verify",
                "capability": "ingest",
            },
            {
                "resource": resource,
                "text": emitted["text"],
                "digest": emitted["digest"],
            },
            resource=resource,
        )
        self.assertTrue(result["ok"])
        self.assertFalse(result["simulated"])
        self.assertEqual(result["actual_digest"], expected_digest)
        self.assertIsInstance(result["analysis_score"], int)
        steps.append({"step": 6, "ok": True, "dataflow": True})
        steps.append(
            {
                "step": 7,
                "ok": True,
                "actual_digest": result["actual_digest"],
                "analysis_score": result["analysis_score"],
            }
        )

        # 8. Save composition/workspace state
        path = self.rt.save_workspace("ws.foundatio.demo")
        self.assertTrue(path.exists())
        steps.append({"step": 8, "ok": True, "path": str(path)})

        # 9–10. Revoke verify module info permission; subsequent access denied
        self.rt.revoke_module_resource("mod.integrity.verify", resource)
        with self.assertRaises(PermissionDenied):
            self.rt.invoke(
                "mod.integrity.verify",
                "ingest",
                {"resource": resource, "text": sample, "digest": expected_digest},
                resource=resource,
            )
        steps.append({"step": 9, "ok": True})
        steps.append({"step": 10, "ok": True, "denied_after_revoke": True})

        # 11. Detach modules and run independently
        self.rt.detach_module("comp.foundatio.demo", "mod.text.browse")
        # text module still has grant
        again = self.rt.invoke(
            "mod.text.browse", "browse", {"name": "sample.txt"}, resource=resource
        )
        self.assertEqual(again["digest"], expected_digest)
        steps.append({"step": 11, "ok": True, "independent": True})

        # Recompose for cold restore fixture with revoke preserved
        self.rt.compose(
            "comp.foundatio.demo",
            ["mod.text.browse", "mod.integrity.verify"],
            [
                {
                    "from": "mod.text.browse",
                    "to": "mod.integrity.verify",
                    "capability": "ingest",
                }
            ],
            "ws.foundatio.demo",
        )
        self.rt.save_workspace("ws.foundatio.demo")

        # 12–13. Cold restore; revoked permission must not return
        # Simulate process death: new runtime, reinstall manifests/handlers, restore state.
        rt2 = FabricRuntime(self.tmp / "runtime", identity_secret=DEMO_SECRET)
        rt2.install_app_manifest(ROOT / "apps/text_browse/manifest.app.json")
        rt2.install_app_manifest(ROOT / "apps/integrity_verify/manifest.app.json")
        rt2.install_module_manifest(ROOT / "apps/text_browse/manifest.module.json")
        rt2.install_module_manifest(ROOT / "apps/integrity_verify/manifest.module.json")
        rt2.register_handler("mod.text.browse", "browse", browse_text)
        rt2.register_handler("mod.text.browse", "emit", emit_digest)
        rt2.register_handler("mod.integrity.verify", "ingest", ingest)
        rt2.start_module("mod.text.browse")
        rt2.start_module("mod.integrity.verify")
        ws = rt2.cold_restore("ws.foundatio.demo")
        self.assertEqual(ws.layouts["mod.text.browse"].w, 480.0)
        self.assertEqual(
            rt2.modules["mod.text.browse"].state.get("last_digest"), expected_digest
        )
        with self.assertRaises(PermissionDenied):
            rt2.invoke(
                "mod.integrity.verify",
                "ingest",
                {"resource": resource, "text": sample, "digest": expected_digest},
                resource=resource,
            )
        # text module grant still valid after restore
        browsed2 = rt2.invoke(
            "mod.text.browse", "browse", {"name": "sample.txt"}, resource=resource
        )
        self.assertEqual(browsed2["digest"], expected_digest)
        steps.append({"step": 12, "ok": True, "restored_layout_w": ws.layouts["mod.text.browse"].w})
        steps.append({"step": 13, "ok": True, "revoked_stays_revoked": True})

        report = {
            "suite": "foundatio-13-step",
            "runtime_tier": "host-bridge",
            "native_el0": "BLOCKED",
            "production_clearance": False,
            "live_market": 0,
            "expected_digest": expected_digest,
            "steps": steps,
            "metrics": self.rt.metrics + rt2.metrics,
            "pass": all(s["ok"] for s in steps),
        }
        out = ROOT / "reports" / "foundatio-13-step.json"
        out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        self.assertTrue(report["pass"])

    def test_malicious_manifest_and_cycles(self) -> None:
        bad = {
            "module_id": "../evil",
            "app_id": "app.evil",
            "version": "0.0.1",
            "developer": "attacker",
            "capabilities": [
                {
                    "name": "x",
                    "input_type": "a",
                    "output_type": "b",
                }
            ],
            "dependencies": [],
            "permissions_required": ["read"],
            "resource_limits": {"request_root": True},
            "state_schema": "x",
            "composable": True,
        }
        signed = sign_module_dict(bad, self.rt.identity)
        path = self.tmp / "evil.json"
        path.write_text(json.dumps(signed), encoding="utf-8")
        with self.assertRaises(ManifestError):
            self.rt.install_module_manifest(path)

        # forged signature
        forged = dict(signed)
        forged["module_id"] = "mod.forged"
        forged["resource_limits"] = {}
        path2 = self.tmp / "forged.json"
        path2.write_text(json.dumps(forged), encoding="utf-8")
        with self.assertRaises(ManifestError):
            self.rt.install_module_manifest(path2)

        self.rt.start_module("mod.text.browse")
        self.rt.start_module("mod.integrity.verify")
        self.rt.split_module("mod.text.browse")
        self.rt.split_module("mod.integrity.verify")
        with self.assertRaises(DependencyError):
            self.rt.compose(
                "comp.cycle",
                ["mod.text.browse", "mod.integrity.verify"],
                [
                    {
                        "from": "mod.text.browse",
                        "to": "mod.integrity.verify",
                        "capability": "ingest",
                    },
                    {
                        "from": "mod.integrity.verify",
                        "to": "mod.text.browse",
                        "capability": "browse",
                    },
                ],
                "ws.cycle",
            )

    def test_crash_isolation(self) -> None:
        self.rt.start_module("mod.text.browse")
        self.rt.start_module("mod.integrity.verify")

        def boom(runtime, mod, payload):  # noqa: ANN001
            raise RuntimeError("boom")

        self.rt.register_handler("mod.integrity.verify", "ingest", boom)
        self.rt.permissions.grant(
            self.rt.subject_of("mod.integrity.verify"),
            "file:fixtures/sample.txt",
            ["execute", "read"],
        )
        with self.assertRaises(RuntimeError):
            self.rt.invoke(
                "mod.integrity.verify",
                "ingest",
                {"resource": "file:fixtures/sample.txt"},
                resource="file:fixtures/sample.txt",
            )
        self.assertEqual(self.rt.modules["mod.integrity.verify"].lifecycle.value, "crashed")
        # Other module still runnable.
        self.rt.permissions.grant(
            self.rt.subject_of("mod.text.browse"),
            "file:fixtures/sample.txt",
            ["read", "file", "execute"],
        )
        out = self.rt.invoke(
            "mod.text.browse",
            "browse",
            {"name": "sample.txt"},
            resource="file:fixtures/sample.txt",
        )
        self.assertIn("digest", out)

    def test_traditional_window_preserved(self) -> None:
        info = self.rt.traditional_window("app.text.browse")
        self.assertTrue(info["supported"])
        self.assertEqual(info["mode"], "traditional_window")


class PerformanceSmokeTest(unittest.TestCase):
    def test_measure_baseline(self) -> None:
        from scripts.gen_manifests import main as gen

        gen()
        tmp = Path(tempfile.mkdtemp(prefix="fabric-perf-"))
        try:
            rt = FabricRuntime(tmp, identity_secret=DEMO_SECRET)
            rt.install_app_manifest(ROOT / "apps/text_browse/manifest.app.json")
            rt.install_module_manifest(ROOT / "apps/text_browse/manifest.module.json")
            rt.register_handler("mod.text.browse", "browse", browse_text)
            rt.start_module("mod.text.browse")
            resource = "file:fixtures/sample.txt"
            rt.permissions.grant(
                rt.subject_of("mod.text.browse"), resource, ["read", "file", "execute"]
            )
            t0 = time.perf_counter()
            for _ in range(50):
                rt.invoke(
                    "mod.text.browse",
                    "browse",
                    {"name": "sample.txt"},
                    resource=resource,
                )
            elapsed = (time.perf_counter() - t0) * 1000
            report = {
                "invokes": 50,
                "total_ms": round(elapsed, 3),
                "avg_ms": round(elapsed / 50, 3),
                "runtime_tier": "host-bridge",
                "note": "Baseline only; not a VOS hardware gate.",
            }
            (ROOT / "reports" / "performance-smoke.json").write_text(
                json.dumps(report, indent=2) + "\n", encoding="utf-8"
            )
            self.assertLess(report["avg_ms"], 50.0)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
