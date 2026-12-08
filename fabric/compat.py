from __future__ import annotations

import re


_SIMPLE = re.compile(
    r"^\s*(>=|>|<=|<|==)?\s*(\d+)(?:\.(\d+))?(?:\.(\d+))?\s*$"
)


def _parse_version(v: str) -> tuple[int, int, int]:
    parts = str(v).strip().split(".")
    nums = []
    for i in range(3):
        try:
            nums.append(int(parts[i]) if i < len(parts) else 0)
        except ValueError as exc:
            raise ValueError(f"bad version: {v}") from exc
    return nums[0], nums[1], nums[2]


def version_in_range(version: str, spec: str) -> bool:
    """Minimal semver-ish range: '>=1.0,<2.0' or '==1.0' or '1.0'."""
    version_t = _parse_version(version)
    clauses = [c.strip() for c in spec.split(",") if c.strip()]
    if not clauses:
        return True
    for clause in clauses:
        m = _SIMPLE.match(clause)
        if not m:
            # bare version means exact major.minor compatible floor
            try:
                return version_t[:2] == _parse_version(clause)[:2]
            except ValueError:
                return False
        op = m.group(1) or "=="
        bound = (
            int(m.group(2)),
            int(m.group(3) or 0),
            int(m.group(4) or 0),
        )
        if op == "==" and version_t != bound:
            return False
        if op == ">=" and not (version_t >= bound):
            return False
        if op == ">" and not (version_t > bound):
            return False
        if op == "<=" and not (version_t <= bound):
            return False
        if op == "<" and not (version_t < bound):
            return False
    return True
