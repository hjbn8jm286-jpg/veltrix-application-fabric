from __future__ import annotations

from dataclasses import dataclass, field


class LeaseError(Exception):
    pass


@dataclass
class ResourceLease:
    lease_id: str
    composition_id: str
    module_id: str
    quota: int
    used: int = 0
    cancelled: bool = False


@dataclass
class LeaseBroker:
    leases: dict[str, ResourceLease] = field(default_factory=dict)
    # composition_id -> lease_ids
    by_comp: dict[str, set[str]] = field(default_factory=dict)

    def acquire(
        self, lease_id: str, composition_id: str, module_id: str, quota: int
    ) -> ResourceLease:
        lease = ResourceLease(lease_id, composition_id, module_id, quota)
        self.leases[lease_id] = lease
        self.by_comp.setdefault(composition_id, set()).add(lease_id)
        return lease

    def use(self, lease_id: str, units: int = 1) -> None:
        lease = self.leases[lease_id]
        if lease.cancelled:
            raise LeaseError("lease cancelled")
        if lease.used + units > lease.quota:
            raise LeaseError("quota exceeded")
        lease.used += units

    def release_composition(self, composition_id: str) -> set[str]:
        """Exit one composition — must not cancel other compositions' leases."""
        ids = set(self.by_comp.get(composition_id, set()))
        for lid in ids:
            self.leases[lid].cancelled = True
        self.by_comp.pop(composition_id, None)
        return ids

    def active_for(self, composition_id: str) -> list[ResourceLease]:
        return [
            self.leases[i]
            for i in self.by_comp.get(composition_id, set())
            if not self.leases[i].cancelled
        ]
