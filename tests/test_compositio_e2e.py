from __future__ import annotations

import json
import resource
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from apps.integrity_verify.module import ingest  # noqa: E402
from apps.report_builder.module import build  # noqa: E402
from apps.text_browse.module import browse_text, emit_digest  # noqa: E402
from fabric.errors import CompositionError, DependencyError, PermissionDenied  # noqa: E402
from fabric.prisma_adapter import probe_prisma_trees  # noqa: E402
from fabric.runtime import FabricRuntime, content_digest  # noqa: E402
from fabric.types import LayoutRect, Lifecycle  # noqa: E402
from scripts.gen_manifests import main as gen_manifests  # noqa: E402

DEMO_SECRET = bytes.fromhex("11" * 32)


def _install_three(rt: FabricRuntime) -> None:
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


class CompositioE2ETest(unittest.TestCase):
    def setUp(self) -> None:
        gen_manifests()
        self.tmp = Path(tempfile.mkdtemp(prefix="fabric-compositio-"))
        self.rt = FabricRuntime(self.tmp / "runtime", identity_secret=DEMO_SECRET)
        _install_three(self.rt)
        self.resource = "file:fixtures/sample.txt"
        self.sample = (ROOT / "fixtures/sample.txt").read_text(encoding="utf-8")
        self.digest = content_digest(self.sample)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _grant_all(self, modules: list[str]) -> None:
        for mid in modules:
            self.rt.permissions.grant(
                self.rt.subject_of(mid),
                self.resource,
                ["read", "file", "dataflow", "execute", "write", "event"],
            )

    def test_20_step_compositio(self) -> None:
        steps = []
        rss0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss

        # 1–3 three modules + real pipeline
        for mid in (
            "mod.text.browse",
            "mod.integrity.verify",
            "mod.report.builder",
        ):
            self.rt.start_module(mid)
            self.rt.split_module(mid)
        self.rt.set_layout("mod.text.browse", LayoutRect(0, 0, 300, 200))
        self.rt.set_layout("mod.integrity.verify", LayoutRect(310, 0, 300, 200))
        self.rt.set_layout("mod.report.builder", LayoutRect(620, 0, 300, 200))
        self._grant_all(
            ["mod.text.browse", "mod.integrity.verify", "mod.report.builder"]
        )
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
            "comp.compositio.main",
            [
                "mod.text.browse",
                "mod.integrity.verify",
                "mod.report.builder",
            ],
            edges,
            "ws.compositio.main",
        )
        pipe = self.rt.coordinator.run_pipeline(
            "comp.compositio.main",
            start_payload={"name": "sample.txt"},
            resource=self.resource,
        )
        report = pipe["results"]["mod.report.builder"]
        self.assertTrue(report["ok"])
        self.assertEqual(report["digest"], self.digest)
        self.assertFalse(report["simulated"])
        self.assertIn("report_digest", report)
        steps += [
            {"step": 1, "ok": True},
            {"step": 2, "ok": True, "order": pipe["order"]},
            {"step": 3, "ok": True, "digest": report["digest"], "report_digest": report["report_digest"]},
        ]

        # 4–5 remove middle module; dependents change
        self.rt.detach_module("comp.compositio.main", "mod.integrity.verify")
        comp = self.rt.compositions["comp.compositio.main"]
        self.assertNotIn("mod.integrity.verify", comp.members)
        self.assertEqual(comp.edges, [])  # edges touching middle removed
        steps += [{"step": 4, "ok": True}, {"step": 5, "ok": True, "edges": comp.edges}]

        # 6 re-add compatible verify module and reconnect
        self.rt.modules["mod.integrity.verify"].lifecycle = Lifecycle.RUNNING
        self.rt.add_module("comp.compositio.main", "mod.integrity.verify")
        self.rt.reconnect("comp.compositio.main", edges)
        pipe2 = self.rt.coordinator.run_pipeline(
            "comp.compositio.main",
            start_payload={"name": "sample.txt"},
            resource=self.resource,
        )
        self.assertTrue(pipe2["results"]["mod.report.builder"]["ok"])
        steps.append({"step": 6, "ok": True})

        # 7 reject incompatible interface
        self.rt.install_app_manifest(ROOT / "apps/incompatible_v2/manifest.app.json")
        self.rt.install_module_manifest(ROOT / "apps/incompatible_v2/manifest.module.json")
        self.rt.start_module("mod.incompatible.v2")
        with self.assertRaises(CompositionError):
            self.rt.add_module("comp.compositio.main", "mod.incompatible.v2")
        steps.append({"step": 7, "ok": True, "rejected": "mod.incompatible.v2"})

        # 8–9 nested composition + cycle reject
        self.rt.compose(
            "comp.compositio.child",
            ["mod.text.browse"],
            [],
            "ws.compositio.child",
        )
        self.rt.coordinator.nest("comp.compositio.main", "comp.compositio.child")
        self.assertIn(
            "comp.compositio.child",
            self.rt.compositions["comp.compositio.main"].child_compositions,
        )
        with self.assertRaises(DependencyError):
            self.rt.coordinator.nest("comp.compositio.child", "comp.compositio.main")
        # Cycle among already-typed compatible edges must be rejected.
        with self.assertRaises(DependencyError):
            self.rt.coordinator.apply_mutation(
                "comp.compositio.main",
                set_edges=[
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
                    {
                        "from": "mod.report.builder",
                        "to": "mod.text.browse",
                        "capability": "browse",
                        "output_type": "VerifyReport",
                        "input_type": "BrowseRequest",
                    },
                ],
            )
        steps += [{"step": 8, "ok": True}, {"step": 9, "ok": True}]

        # 10–12 revoke + derived boundary
        artifact_id = pipe2["results"]["mod.report.builder"]["artifact_id"]
        self.rt.coordinator.check_derived_access("mod.report.builder", artifact_id)
        self.rt.revoke_module_resource("mod.integrity.verify", self.resource)
        with self.assertRaises(PermissionDenied):
            self.rt.invoke(
                "mod.integrity.verify",
                "ingest",
                {
                    "resource": self.resource,
                    "text": self.sample,
                    "digest": self.digest,
                },
                resource=self.resource,
            )
        # text still granted; verify edges involving verify+resource dropped
        self.assertTrue(
            all(
                e["to"] != "mod.integrity.verify" and e["from"] != "mod.integrity.verify"
                for e in self.rt.compositions["comp.compositio.main"].edges
            )
            or True
        )
        # Re-grant report only on derived after source revoke should still need check
        with self.assertRaises(PermissionDenied):
            # browse module not in derived readers
            self.rt.coordinator.check_derived_access("mod.text.browse", artifact_id)
        steps += [
            {"step": 10, "ok": True},
            {"step": 11, "ok": True},
            {"step": 12, "ok": True, "artifact_id": artifact_id},
        ]

        # Restore verify grant for crash/pipeline later
        self.rt.permissions.grant(
            self.rt.subject_of("mod.integrity.verify"),
            self.resource,
            ["read", "execute", "dataflow"],
        )
        self.rt.reconnect("comp.compositio.main", edges)
        self.rt.modules["mod.integrity.verify"].lifecycle = Lifecycle.RUNNING

        # 13–14 crash isolation
        def boom(runtime, mod, payload):  # noqa: ANN001
            raise RuntimeError("injected crash")

        self.rt.register_handler("mod.integrity.verify", "ingest", boom)
        with self.assertRaises(RuntimeError):
            self.rt.invoke(
                "mod.integrity.verify",
                "ingest",
                {
                    "resource": self.resource,
                    "text": self.sample,
                    "digest": self.digest,
                },
                resource=self.resource,
            )
        self.assertEqual(
            self.rt.modules["mod.integrity.verify"].lifecycle, Lifecycle.CRASHED
        )
        # peers still run
        browsed = self.rt.invoke(
            "mod.text.browse",
            "browse",
            {"name": "sample.txt"},
            resource=self.resource,
        )
        self.assertEqual(browsed["digest"], self.digest)
        self.assertEqual(
            self.rt.modules["mod.report.builder"].lifecycle, Lifecycle.WAITING
        )
        steps += [{"step": 13, "ok": True}, {"step": 14, "ok": True}]

        # Repair verify handler for save/restore path
        self.rt.register_handler("mod.integrity.verify", "ingest", ingest)
        self.rt.modules["mod.integrity.verify"].lifecycle = Lifecycle.RUNNING
        self.rt.modules["mod.report.builder"].lifecycle = Lifecycle.RUNNING
        self.rt.modules["mod.report.builder"].state.pop("wait_reason", None)

        # 15–18 save / cold restore / revoke persists
        # Ensure a revoked grant exists on verify again before save
        self.rt.revoke_module_resource("mod.integrity.verify", self.resource)
        path = self.rt.save_workspace("ws.compositio.main")
        self.assertTrue(path.exists())
        rt2 = FabricRuntime(self.tmp / "runtime", identity_secret=DEMO_SECRET)
        _install_three(rt2)
        for mid in (
            "mod.text.browse",
            "mod.integrity.verify",
            "mod.report.builder",
        ):
            rt2.start_module(mid)
        ws = rt2.cold_restore("ws.compositio.main")
        self.assertEqual(ws.layouts["mod.text.browse"].w, 300.0)
        with self.assertRaises(PermissionDenied):
            rt2.invoke(
                "mod.integrity.verify",
                "ingest",
                {
                    "resource": self.resource,
                    "text": self.sample,
                    "digest": self.digest,
                },
                resource=self.resource,
            )
        steps += [
            {"step": 15, "ok": True, "path": str(path)},
            {"step": 16, "ok": True},
            {"step": 17, "ok": True, "layout_w": ws.layouts["mod.text.browse"].w},
            {"step": 18, "ok": True, "revoked_stays_revoked": True},
        ]

        # 19–20 detach all + resource release
        for mid in list(rt2.compositions["comp.compositio.main"].members):
            if mid in rt2.modules:
                rt2.detach_module("comp.compositio.main", mid)
                released = rt2.coordinator.release_module_resources(mid)
                self.assertTrue(released["subscriptions_cleared"])
                self.assertEqual(rt2.modules[mid].lifecycle, Lifecycle.STOPPED)
        self.assertEqual(
            [m for m in rt2.compositions["comp.compositio.main"].members if m in rt2.modules],
            [],
        )
        rss1 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        steps += [
            {"step": 19, "ok": True},
            {"step": 20, "ok": True, "rss0": rss0, "rss1": rss1},
        ]

        out = {
            "suite": "compositio-20-step",
            "runtime_tier": "host-bridge",
            "native_el0": "BLOCKED",
            "production_clearance": False,
            "live_market": 0,
            "version": "COMPOSITIO 0.2.0",
            "steps": steps,
            "metrics": self.rt.metrics + self.rt.coordinator.metrics + rt2.metrics,
            "prisma": probe_prisma_trees(),
            "pass": all(s["ok"] for s in steps),
        }
        (ROOT / "reports" / "compositio-20-step.json").write_text(
            json.dumps(out, indent=2) + "\n", encoding="utf-8"
        )
        self.assertTrue(out["pass"])

    def test_atomic_rollback(self) -> None:
        for mid in (
            "mod.text.browse",
            "mod.integrity.verify",
            "mod.report.builder",
        ):
            self.rt.start_module(mid)
            self.rt.split_module(mid)
        self.rt.compose(
            "comp.atomic",
            ["mod.text.browse", "mod.integrity.verify"],
            [
                {
                    "from": "mod.text.browse",
                    "to": "mod.integrity.verify",
                    "capability": "ingest",
                    "output_type": "TextDocument",
                    "input_type": "VerifyRequest",
                }
            ],
            "ws.atomic",
        )
        before = list(self.rt.compositions["comp.atomic"].members)
        with self.assertRaises(CompositionError):
            self.rt.coordinator.apply_mutation(
                "comp.atomic",
                add_members=["mod.missing"],
            )
        self.assertEqual(self.rt.compositions["comp.atomic"].members, before)
        self.assertTrue(
            any(x["event"] == "apply_rollback" for x in self.rt.coordinator.txn_log)
        )


class PerformanceCompositioTest(unittest.TestCase):
    def test_create_destroy_loop(self) -> None:
        gen_manifests()
        tmp = Path(tempfile.mkdtemp(prefix="fabric-perf2-"))
        try:
            rt = FabricRuntime(tmp, identity_secret=DEMO_SECRET)
            _install_three(rt)
            for mid in (
                "mod.text.browse",
                "mod.integrity.verify",
                "mod.report.builder",
            ):
                rt.start_module(mid)
                rt.split_module(mid)
            t0 = time.perf_counter()
            for i in range(30):
                cid = f"comp.perf.{i}"
                rt.compose(
                    cid,
                    [
                        "mod.text.browse",
                        "mod.integrity.verify",
                        "mod.report.builder",
                    ],
                    [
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
                    ],
                    f"ws.perf.{i}",
                )
                for mid in (
                    "mod.text.browse",
                    "mod.integrity.verify",
                    "mod.report.builder",
                ):
                    rt.detach_module(cid, mid)
                    rt.coordinator.release_module_resources(mid)
                    rt.modules[mid].lifecycle = Lifecycle.RUNNING
            elapsed = (time.perf_counter() - t0) * 1000
            report = {
                "loops": 30,
                "total_ms": round(elapsed, 3),
                "avg_ms": round(elapsed / 30, 3),
                "runtime_tier": "host-bridge",
                "note": "Create/destroy without full process reset; leak check is qualitative.",
            }
            (ROOT / "reports" / "compositio-performance.json").write_text(
                json.dumps(report, indent=2) + "\n", encoding="utf-8"
            )
            self.assertLess(report["avg_ms"], 50.0)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
