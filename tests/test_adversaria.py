from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fabric.adversaria.async_flow import AsyncMailbox, AsyncResult  # noqa: E402
from fabric.adversaria.cache_security import RevocableCache  # noqa: E402
from fabric.adversaria.capability_ctx import (  # noqa: E402
    bind_capability,
    reuse_forbidden,
    verify_capability,
)
from fabric.adversaria.closure import (  # noqa: E402
    ClosureState,
    assert_closure,
    union_instead_of_intersect,
)
from fabric.adversaria.concurrent_harness import ConcurrentHarness, HarnessError  # noqa: E402
from fabric.adversaria.multi_source import (  # noqa: E402
    build_abc_report_graph,
    revoke_one_source,
)
from fabric.adversaria.mutation import (  # noqa: E402
    mutant_ignore_composition_id,
    mutant_skip_source_check,
    mutant_union_decide,
)
from fabric.adversaria.shared_module import CallContext, IsolationError, SharedModuleBroker  # noqa: E402
from fabric.adversaria.topologies import TopologyKind, build_topology, detect_cycle  # noqa: E402
from fabric.probatio.authority import AuthContext, decide  # noqa: E402
from fabric.probatio.algebra import no_expansion  # noqa: E402


SECRET = b"adversaria-test-secret"


class AdversariaTest(unittest.TestCase):
    def test_topologies_and_cycle_reject(self) -> None:
        for kind in TopologyKind:
            spec = build_topology(kind)
            self.assertTrue(spec.members)
            self.assertFalse(detect_cycle(spec.members, spec.edges))
        cyclic = detect_cycle(
            ["a", "b"],
            [{"from": "a", "to": "b"}, {"from": "b", "to": "a"}],
        )
        self.assertTrue(cyclic)

    def test_closure_no_expansion_negative_union(self) -> None:
        st = ClosureState()
        st.grant("s", "r", {"read", "write"})
        st.grant("s", "r", {"read", "execute"})  # intersect → {read}
        self.assertEqual(st.effective[("s", "r")], {"read"})
        assert_closure(st)
        st.revoke("s", "r")
        assert_closure(st)
        # Negative: union would enlarge
        bad = union_instead_of_intersect({"read"}, {"write"})
        self.assertFalse(no_expansion({"read"}, bad))

    def test_shared_module_isolation(self) -> None:
        broker = SharedModuleBroker("mod.shared")
        broker.grant("compA", "alice", "res", {"read", "execute"})
        broker.grant("compB", "bob", "res", {"read", "execute"})
        # alice cannot use bob's composition grant
        with self.assertRaises(IsolationError):
            broker.invoke(
                CallContext("compB", "alice", "private", "res", 1),
                {"x": 1},
            )
        broker.invoke(CallContext("compA", "alice", "private", "res", 1), {"a": 1})
        broker.invoke(CallContext("compB", "bob", "public", "res", 1), {"b": 2})
        broker.assert_no_bleed("compA", "compB")
        self.assertNotEqual(
            broker.cache_of("compA"),
            broker.cache_of("compB"),
        )

    def test_capability_context_binding(self) -> None:
        tok = bind_capability(
            secret=SECRET,
            subject_id="s1",
            module_id="m1",
            composition_id="c1",
            workspace_id="w1",
            resource="r1",
            operations={"read", "execute"},
            generation=3,
            ttl_s=30,
        )
        self.assertTrue(
            verify_capability(
                tok,
                secret=SECRET,
                subject_id="s1",
                module_id="m1",
                composition_id="c1",
                workspace_id="w1",
                resource="r1",
                operation="read",
                generation=3,
            )
        )
        self.assertTrue(reuse_forbidden(tok, other_composition_id="c2"))
        self.assertFalse(
            verify_capability(
                tok,
                secret=SECRET,
                subject_id="s1",
                module_id="m1",
                composition_id="c2",  # wrong composition
                workspace_id="w1",
                resource="r1",
                operation="read",
                generation=3,
            )
        )
        # expired
        tok2 = bind_capability(
            secret=SECRET,
            subject_id="s1",
            module_id="m1",
            composition_id="c1",
            workspace_id="w1",
            resource="r1",
            operations={"read"},
            generation=1,
            ttl_s=0.01,
        )
        time.sleep(0.02)
        self.assertFalse(
            verify_capability(
                tok2,
                secret=SECRET,
                subject_id="s1",
                module_id="m1",
                composition_id="c1",
                workspace_id="w1",
                resource="r1",
                operation="read",
                generation=1,
            )
        )

    def test_multi_source_partial_revoke(self) -> None:
        g, report = build_abc_report_graph()
        self.assertTrue(report.accessible({"A": True, "B": True, "C": True}))
        self.assertFalse(report.accessible({"A": True, "B": False, "C": True}))
        blocked = revoke_one_source(g, "B")
        self.assertIn("R", blocked)
        self.assertIn("J", blocked)

    def test_async_revalidate_on_delivery(self) -> None:
        box = AsyncMailbox()
        box.enqueue(
            AsyncResult("op1", "c1", "s1", "r1", {"ok": True}, issued_generation=1)
        )
        grants = {("s1", "r1", "c1"): True}

        def check(s, r, c):
            return grants.get((s, r, c), False)

        # revoke before delivery
        grants[("s1", "r1", "c1")] = False
        got = box.deliver(
            check=check,
            current_generation=1,
            composition_alive=lambda c: True,
        )
        self.assertEqual(got, [])
        # stale generation
        grants[("s1", "r1", "c1")] = True
        box.enqueue(
            AsyncResult("op2", "c1", "s1", "r1", {"ok": True}, issued_generation=1)
        )
        got2 = box.deliver(
            check=check,
            current_generation=2,
            composition_alive=lambda c: True,
        )
        self.assertEqual(got2, [])

    def test_cache_revocation(self) -> None:
        cache = RevocableCache()
        cache.put("derived:R", {"body": "x"}, authorized=True)
        cache.revoke_prefix("derived:")
        with self.assertRaises(PermissionError):
            cache.get("derived:R")

    def test_concurrent_harness_mismatch_detected(self) -> None:
        h = ConcurrentHarness(n_participants=2)
        with self.assertRaises(HarnessError):
            h.run([("only_one", lambda: 1)])

    def test_concurrent_harness_revoke_race(self) -> None:
        from fabric.permission import PermissionService

        ps = PermissionService()
        ps.grant("s", "r", ["read"])
        n_readers = 4
        h = ConcurrentHarness(n_participants=n_readers + 1, barrier_timeout_s=2.0)

        def reader():
            h.sync("reader")
            return ps.check("s", "r", "read", raise_on_deny=False)

        def revoker():
            h.sync("revoker")
            ps.revoke("s", "r")
            return "revoked"

        workers = [(f"r{i}", reader) for i in range(n_readers)] + [("rev", revoker)]
        h.run(workers)
        self.assertFalse(ps.check("s", "r", "read", raise_on_deny=False))

    def test_mutation_caught(self) -> None:
        # Real decide denies Host-only
        ctx = AuthContext(
            subject_authenticated=True,
            host_allows=True,
            prisma_allows=False,
            capability_allows=True,
            in_composition_scope=True,
            dataflow_allows=True,
            revoked=False,
            expired=False,
        )
        self.assertFalse(decide(ctx).allowed)
        # Mutant would allow — test detects divergence
        self.assertTrue(mutant_union_decide(ctx).allowed)
        self.assertNotEqual(decide(ctx).allowed, mutant_union_decide(ctx).allowed)
        self.assertTrue(mutant_skip_source_check(False, True))
        self.assertTrue(mutant_ignore_composition_id("c1", "c2"))

    def test_cross_composition_noninterference_public(self) -> None:
        from fabric.probatio.provenance import ProvenanceGraph, ProvenanceNode

        def g(secret: str) -> ProvenanceGraph:
            pg = ProvenanceGraph()
            pg.add(ProvenanceNode("pub", "source", "o", "public", 1, meta={"resource": "p"}))
            pg.add(
                ProvenanceNode(
                    "priv",
                    "source",
                    "o",
                    "private",
                    1,
                    meta={"resource": secret, "digest": secret},
                )
            )
            return pg

        a, b = g("AAA"), g("BBB")
        self.assertFalse(a.would_leak_via_counts("guest", {"public"}, a, b))

    def test_nested_depth_limit(self) -> None:
        st = ClosureState()
        with self.assertRaises(AssertionError):
            for _ in range(100):
                st.allocate(200)


if __name__ == "__main__":
    unittest.main()
