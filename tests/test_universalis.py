from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fabric.universalis.alternatives import scorecard  # noqa: E402
from fabric.universalis.async_migrate import AsyncTaskMigrator, PendingTask  # noqa: E402
from fabric.universalis.contract import CapabilityContract, Sensitivity  # noqa: E402
from fabric.universalis.formal_sm import DynPhase, DynTransition, DynamicCompositionSM  # noqa: E402
from fabric.universalis.hot_replace import HotReplacePlan, ReplacePhase, hot_replace  # noqa: E402
from fabric.universalis.lease import LeaseBroker, LeaseError  # noqa: E402
from fabric.universalis.migrate import StateBlob, migrate_state  # noqa: E402
from fabric.universalis.negotiate import NegotiationRequest, negotiate  # noqa: E402
from fabric.universalis.recover import OpState, RecoverableLog  # noqa: E402
from fabric.universalis.transaction import CompositionTxn, TxnError  # noqa: E402
from fabric.universalis.typesys import contracts_compatible, types_compatible  # noqa: E402
from fabric.universalis.versioned_graph import VersionedComposition  # noqa: E402


def _cap(
    cid: str,
    *,
    ver: str = "1.0",
    inp: str = "TextDocument",
    out: str = "VerifyRequest",
    sens: Sensitivity = Sensitivity.INTERNAL,
    rng: str = ">=1.0,<2.0",
) -> CapabilityContract:
    return CapabilityContract(
        capability_id=cid,
        interface_version=ver,
        input_type=inp,
        output_type=out,
        sensitivity=sens,
        compatible_range=rng,
    )


class UniversalisTest(unittest.TestCase):
    def test_three_architecture_scorecard(self) -> None:
        cards = scorecard()
        self.assertEqual(len(cards), 3)
        names = {c["name"] for c in cards}
        self.assertIn("A_StaticBoundedDAG", names)
        self.assertIn("B_VersionedCompositionGraph", names)
        self.assertIn("C_EventDrivenTransactional", names)

    def test_type_compat_not_auth(self) -> None:
        self.assertTrue(types_compatible("TextDocument", "VerifyRequest"))
        prod = _cap("emit", out="TextDocument", sens=Sensitivity.RESTRICTED)
        cons = _cap("ingest", inp="VerifyRequest", sens=Sensitivity.PUBLIC)
        # sensitivity downgrade forbidden
        self.assertFalse(contracts_compatible(prod, cons))
        cons2 = _cap("ingest", inp="VerifyRequest", sens=Sensitivity.RESTRICTED)
        self.assertTrue(contracts_compatible(prod, cons2))

    def test_negotiate_dual_plane_and_types(self) -> None:
        prod = _cap("emit", out="TextDocument")
        cons = _cap("ingest", inp="VerifyRequest")
        ok = negotiate(
            NegotiationRequest(
                producer=prod,
                consumer=cons,
                subject_authenticated=True,
                composition_id="c1",
                host_allows=True,
                prisma_allows=True,
                resource_ok=True,
                dependency_ok=True,
            )
        )
        self.assertTrue(ok.accepted)
        self.assertEqual(ok.mode, "full")
        deny = negotiate(
            NegotiationRequest(
                producer=prod,
                consumer=cons,
                subject_authenticated=True,
                composition_id="c1",
                host_allows=True,
                prisma_allows=False,
                resource_ok=True,
                dependency_ok=True,
            )
        )
        self.assertFalse(deny.accepted)

    def test_versioned_graph_no_overwrite(self) -> None:
        g = VersionedComposition("c1")
        g.commit(members=["m1"], edges=[], auth_generation=1)
        self.assertEqual(g.current, 1)
        restored = g.restore_as_current(0, auth_generation=5)
        self.assertEqual(restored.version, 2)
        self.assertEqual(restored.auth_generation, 5)
        self.assertNotEqual(restored.auth_generation, 0)

    def test_composition_txn_atomic_rollback(self) -> None:
        g = VersionedComposition("c1")
        g.commit(members=["m1", "m2"], edges=[], auth_generation=1)
        txn = CompositionTxn(g)
        txn.begin()
        txn.add_member("m3")
        txn.set_edges([{"from": "m1", "to": "m2"}])

        def bad_validate(members, edges):
            raise RuntimeError("boom")

        with self.assertRaises(TxnError):
            txn.commit(validate=bad_validate)
        self.assertEqual(g.current, 1)
        self.assertEqual(g.versions[1].members, ["m1", "m2"])

        txn.begin()
        txn.add_member("m3")
        v = txn.commit()
        self.assertEqual(v, 2)
        self.assertIn("m3", g.versions[2].members)

    def test_hot_replace_no_grant_copy(self) -> None:
        g = VersionedComposition("c1")
        g.commit(
            members=["old", "peer"],
            edges=[{"from": "old", "to": "peer", "capability": "ingest"}],
            auth_generation=1,
        )
        old_c = _cap("emit", out="TextDocument")
        new_c = _cap("emit2", out="TextDocument")
        plan = HotReplacePlan("old", "new", [old_c], [new_c])
        # deny reauth
        r = hot_replace(g, plan, auth_generation=2, grant_new=False, migrate_ok=True)
        self.assertEqual(r.phase, ReplacePhase.ROLLBACK)
        # success path
        plan2 = HotReplacePlan("old", "new", [old_c], [new_c])
        r2 = hot_replace(g, plan2, auth_generation=3, grant_new=True, migrate_ok=True)
        self.assertEqual(r2.phase, ReplacePhase.DONE)
        self.assertIn("reauth_fresh_only", r2.log)
        self.assertIn("new", g.versions[g.current].members)
        self.assertNotIn("old", g.versions[g.current].members)

    def test_state_migrate_strips_auth_cache(self) -> None:
        blob = StateBlob(
            schema="mod.v1",
            schema_version="1",
            config={"x": 1},
            cache={"auth:token": "steal", "tmp": 1},
            provenance_refs=["A"],
            auth_generation_at_save=1,
        )
        out = migrate_state(
            blob,
            target_schema="mod.v1",
            target_version="2",
            current_auth_generation=4,
            allow_schemas={"mod.v1"},
        )
        self.assertNotIn("auth:token", out.cache)
        self.assertEqual(out.auth_generation_at_save, 4)

    def test_async_task_migration(self) -> None:
        m = AsyncTaskMigrator()
        m.enqueue(
            PendingTask("op1", "old", 1, "s", "r", {"v": 1}, 1)
        )
        m.on_module_replaced("old", "new")
        self.assertEqual(m.queue, [])
        self.assertEqual(len(m.late), 1)
        self.assertFalse(
            m.accept_result(
                m.late[0],
                current_version=2,
                current_auth_generation=1,
                check=lambda s, r: True,
                composition_alive=True,
            )
        )

    def test_shared_lease_isolation(self) -> None:
        b = LeaseBroker()
        b.acquire("L1", "compA", "shared", 5)
        b.acquire("L2", "compB", "shared", 5)
        b.use("L1", 2)
        b.release_composition("compA")
        with self.assertRaises(LeaseError):
            b.use("L1", 1)
        # compB still ok
        b.use("L2", 1)
        self.assertEqual(len(b.active_for("compB")), 1)

    def test_recoverable_idempotent_ops(self) -> None:
        log = RecoverableLog()
        log.begin("op1", "c1")
        log.complete("op1", side_effects=["email:sent"])
        again = log.begin("op1", "c1")
        self.assertEqual(again.state, OpState.DUPLICATE)

    def test_dynamic_sm_path(self) -> None:
        sm = DynamicCompositionSM()
        sm.step(DynTransition.CONNECT)
        sm.step(DynTransition.NEGOTIATE)
        sm.step(DynTransition.ACCEPT)
        self.assertEqual(sm.phase, DynPhase.READY)
        sm.step(DynTransition.EXECUTE)
        sm.step(DynTransition.DRAIN)
        sm.step(DynTransition.REPLACE)
        sm.step(DynTransition.MIGRATE)
        sm.step(DynTransition.EXECUTE)
        sm.step(DynTransition.REVOKE)
        self.assertEqual(sm.phase, DynPhase.REVOKED)
        with self.assertRaises(ValueError):
            sm.step(DynTransition.EXECUTE, auth_ok=False)

    def test_model_impl_differential_negotiate(self) -> None:
        prod = _cap("p", out="TextDocument")
        cons = _cap("c", inp="VerifyRequest")
        for host, prisma, expect in [
            (True, True, True),
            (True, False, False),
            (False, True, False),
        ]:
            r = negotiate(
                NegotiationRequest(
                    producer=prod,
                    consumer=cons,
                    subject_authenticated=True,
                    composition_id="c",
                    host_allows=host,
                    prisma_allows=prisma,
                    resource_ok=True,
                    dependency_ok=True,
                )
            )
            self.assertEqual(r.accepted, expect)


if __name__ == "__main__":
    unittest.main()
