from __future__ import annotations

"""Real Prisma SOVEREIGN host integration via fabric-prisma CLI.

Pins prisma-core @ 57c5aa979d755a3119dc63cbc8a5bdafae018a78.
Does not vendor crypto/auth; does not modify freeze sources.
Identity adapter remains test-not-vid until Native V-ID is ready.
"""

import hashlib
import json
import os
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .errors import FabricError, PermissionDenied, StateError

PRISMA_COMMIT = "57c5aa979d755a3119dc63cbc8a5bdafae018a78"
PRISMA_ADAPTER = "test-not-vid"
DEFAULT_PARTITIONS = {
    "composition": "public",
    "workspace": "public",
    "module_state": "private",
    "capability_ref": "private",
    "dependency_graph": "private",
    "authorization_ref": "restricted",
    "layout": "public",
    "execution_evidence": "restricted",
}


def resolve_fabric_prisma_bin() -> Path:
    env = os.environ.get("FABRIC_PRISMA_BIN")
    candidates = []
    if env:
        candidates.append(Path(env))
    candidates.extend(
        [
            Path("/Users/dangzihao/Veltrix-Prisma/target/release/fabric-prisma"),
            Path(__file__).resolve().parents[1]
            / "tools"
            / "fabric-prisma"
            / "target"
            / "release"
            / "fabric-prisma",
        ]
    )
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return path
    raise FabricError(
        "fabric-prisma binary not found; build tools/fabric-prisma "
        "with CARGO_TARGET_DIR=/Users/dangzihao/Veltrix-Prisma/target --offline"
    )


@dataclass
class PrismaPin:
    commit: str = PRISMA_COMMIT
    core_path: str = "deps/prisma-sovereign-57c5aa9/prisma-core"
    adapter: str = PRISMA_ADAPTER
    binary: str = ""
    binary_sha256: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "prisma_commit": self.commit,
            "prisma_core_path": self.core_path,
            "adapter": self.adapter,
            "binary": self.binary,
            "binary_sha256": self.binary_sha256,
        }


@dataclass
class PrismaLiveStore:
    """Sovereign composition state via real Container create/put/get/grant/revoke/project."""

    root: Path
    password: str
    container_name: str = "FabricComposition.prsm"
    bin: Path | None = None
    pin: PrismaPin = field(default_factory=PrismaPin)
    # Host-side index of object names per logical kind (not an authority for auth).
    index: dict[str, list[str]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.root = Path(self.root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.bin = Path(self.bin) if self.bin else resolve_fabric_prisma_bin()
        digest = hashlib.sha256(self.bin.read_bytes()).hexdigest()
        self.pin.binary = str(self.bin)
        self.pin.binary_sha256 = digest
        self._tmp = self.root / ".tmp"
        self._tmp.mkdir(exist_ok=True)
        self.index_path = self.root / "object-index.json"
        if self.index_path.exists():
            self.index = json.loads(self.index_path.read_text(encoding="utf-8"))

    @property
    def container_path(self) -> Path:
        return self.root / self.container_name

    @property
    def auth_sidecar(self) -> Path:
        return Path(str(self.container_path) + ".auth")

    def _run(self, args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
        cmd = [str(self.bin), *args]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if check and proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "").strip()
            if "permission denied" in err.lower() or "denied" in err.lower():
                raise PermissionDenied(err or "prisma denied")
            raise StateError(err or f"fabric-prisma failed: {args[0]}")
        return proc

    def pin_info(self) -> dict[str, str]:
        proc = self._run(["pin"])
        out = dict(self.pin.to_dict())
        for line in proc.stdout.splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
        return out

    def ensure_container(self) -> None:
        if self.container_path.exists():
            return
        self._run(
            [
                "create",
                "--out",
                str(self.container_path),
                "--password",
                self.password,
            ]
        )

    def _persist_index(self) -> None:
        self.index_path.write_text(
            json.dumps(self.index, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    def put_json(
        self,
        *,
        kind: str,
        name: str,
        payload: dict[str, Any],
        partition: str | None = None,
    ) -> str:
        self.ensure_container()
        part = partition or DEFAULT_PARTITIONS.get(kind, "private")
        # Scrub secret-like keys — saved state must not become a credential.
        scrubbed = _scrub(payload)
        fd, tmp = tempfile.mkstemp(prefix="fabric-put-", dir=str(self._tmp))
        os.close(fd)
        tmp_path = Path(tmp)
        try:
            tmp_path.write_text(
                json.dumps(scrubbed, ensure_ascii=False, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            proc = self._run(
                [
                    "put",
                    "--container",
                    str(self.container_path),
                    "--password",
                    self.password,
                    "--partition",
                    part,
                    "--name",
                    name,
                    "--input",
                    str(tmp_path),
                ]
            )
        finally:
            try:
                tmp_path.unlink()
            except OSError:
                pass
        obj_id = ""
        for line in proc.stdout.splitlines():
            if line.startswith("put ") and "id=" in line:
                obj_id = line.split("id=", 1)[1].strip()
        self.index.setdefault(kind, [])
        if name not in self.index[kind]:
            self.index[kind].append(name)
        self._persist_index()
        return obj_id

    def get_json(
        self,
        *,
        name: str,
        partition: str,
        subject: str = "owner",
    ) -> dict[str, Any]:
        self.ensure_container()
        fd, tmp = tempfile.mkstemp(prefix="fabric-get-", dir=str(self._tmp))
        os.close(fd)
        tmp_path = Path(tmp)
        try:
            self._run(
                [
                    "get",
                    "--container",
                    str(self.container_path),
                    "--password",
                    self.password,
                    "--subject",
                    subject,
                    "--partition",
                    partition,
                    "--name",
                    name,
                    "--output",
                    str(tmp_path),
                ]
            )
            data = json.loads(tmp_path.read_text(encoding="utf-8"))
        finally:
            try:
                tmp_path.unlink()
            except OSError:
                pass
        if not isinstance(data, dict):
            raise StateError(f"expected object JSON for {name}")
        return data

    def grant(self, subject: str, partition: str, rights: str = "read") -> int:
        self.ensure_container()
        proc = self._run(
            [
                "grant",
                "--container",
                str(self.container_path),
                "--password",
                self.password,
                "--subject",
                subject,
                "--partition",
                partition,
                "--rights",
                rights,
            ]
        )
        return _parse_generation(proc.stdout)

    def revoke(self, subject: str, partition: str, rights: str = "read") -> int:
        self.ensure_container()
        proc = self._run(
            [
                "revoke",
                "--container",
                str(self.container_path),
                "--password",
                self.password,
                "--subject",
                subject,
                "--partition",
                partition,
                "--rights",
                rights,
            ]
        )
        return _parse_generation(proc.stdout)

    def project(self, subject: str) -> dict[str, list[dict[str, Any]]]:
        """Differential vista: only partitions/objects the subject may READ."""
        self.ensure_container()
        proc = self._run(
            [
                "project",
                "--container",
                str(self.container_path),
                "--password",
                self.password,
                "--subject",
                subject,
            ]
        )
        # project may print nothing for empty; denial raises PermissionDenied
        partitions: dict[str, list[dict[str, Any]]] = {}
        current: str | None = None
        for line in proc.stdout.splitlines():
            line = line.strip()
            if line.startswith("partition="):
                # partition=public objects=1
                part = line.split("partition=", 1)[1].split()[0]
                current = part
                partitions[current] = []
            elif line.startswith(" ") or (line and not line.startswith("partition=")):
                # "  Name bytes=N" from CLI (leading spaces stripped above → Name bytes=N)
                if "bytes=" in line and current is not None:
                    name = line.split("bytes=", 1)[0].strip()
                    size = int(line.split("bytes=", 1)[1].strip())
                    partitions[current].append({"name": name, "bytes": size})
        return partitions

    def generation(self) -> int:
        self.ensure_container()
        proc = self._run(
            [
                "generation",
                "--container",
                str(self.container_path),
                "--password",
                self.password,
            ]
        )
        return _parse_generation(proc.stdout)

    def save_composition_bundle(
        self,
        *,
        composition: dict[str, Any],
        workspace: dict[str, Any],
        module_states: dict[str, dict[str, Any]],
        capability_refs: dict[str, Any] | None = None,
        dependency_graph: dict[str, Any] | None = None,
        authorization_ref: dict[str, Any] | None = None,
        layout: dict[str, Any] | None = None,
        execution_evidence: dict[str, Any] | None = None,
    ) -> dict[str, str]:
        """Persist sovereign composition objects into real partitions."""
        ids: dict[str, str] = {}
        cid = composition.get("composition_id", "composition")
        ids["composition"] = self.put_json(
            kind="composition",
            name=f"Composition.{cid}.json",
            payload=composition,
            partition=DEFAULT_PARTITIONS["composition"],
        )
        wid = workspace.get("workspace_id", "workspace")
        ids["workspace"] = self.put_json(
            kind="workspace",
            name=f"Workspace.{wid}.json",
            payload=workspace,
            partition=DEFAULT_PARTITIONS["workspace"],
        )
        for mid, state in module_states.items():
            ids[f"module_state:{mid}"] = self.put_json(
                kind="module_state",
                name=f"ModuleState.{mid}.json",
                payload=state,
                partition=DEFAULT_PARTITIONS["module_state"],
            )
        if capability_refs is not None:
            ids["capability_ref"] = self.put_json(
                kind="capability_ref",
                name=f"CapabilityRef.{cid}.json",
                payload=capability_refs,
                partition=DEFAULT_PARTITIONS["capability_ref"],
            )
        if dependency_graph is not None:
            ids["dependency_graph"] = self.put_json(
                kind="dependency_graph",
                name=f"DependencyGraph.{cid}.json",
                payload=dependency_graph,
                partition=DEFAULT_PARTITIONS["dependency_graph"],
            )
        if authorization_ref is not None:
            # Historical grants recorded here are NOT a bypass of live Prisma rights.
            payload = dict(authorization_ref)
            payload["note"] = (
                "authorization_ref is historical evidence only; "
                "live Container grants/revokes remain authoritative"
            )
            ids["authorization_ref"] = self.put_json(
                kind="authorization_ref",
                name=f"AuthorizationRef.{cid}.json",
                payload=payload,
                partition=DEFAULT_PARTITIONS["authorization_ref"],
            )
        if layout is not None:
            ids["layout"] = self.put_json(
                kind="layout",
                name=f"Layout.{wid}.json",
                payload=layout,
                partition=DEFAULT_PARTITIONS["layout"],
            )
        if execution_evidence is not None:
            ids["execution_evidence"] = self.put_json(
                kind="execution_evidence",
                name=f"ExecutionEvidence.{cid}.json",
                payload=execution_evidence,
                partition=DEFAULT_PARTITIONS["execution_evidence"],
            )
        return ids

    def limitations(self) -> list[str]:
        return [
            "Container and .auth sidecar must roll back together; partial restore is unsafe.",
            "TEST_ONLY KDF / OpenPolicy::TEST — not production clearance.",
            f"Identity adapter={PRISMA_ADAPTER}; Native V-ID not claimed.",
            "Already lawfully disclosed plaintext cannot be clawed back after revoke.",
            "Saved authorization_ref is historical; cannot bypass live grant/revoke.",
        ]


def _scrub(obj: Any, path: str = "") -> Any:
    forbidden = ("secret", "private_key", "api_key", "password", "token")
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            lk = str(k).lower()
            if any(f in lk for f in forbidden):
                raise StateError(f"refused to persist secret-like field: {path}.{k}")
            out[k] = _scrub(v, f"{path}.{k}")
        return out
    if isinstance(obj, list):
        return [_scrub(x, f"{path}[]") for x in obj]
    return obj


def _parse_generation(stdout: str) -> int:
    for line in stdout.splitlines():
        if "generation=" in line:
            return int(line.split("generation=", 1)[1].strip())
    return -1
