class FabricError(Exception):
    """Base Application Fabric error."""


class ManifestError(FabricError):
    """Invalid or malicious module/application manifest."""


class PermissionDenied(FabricError):
    """Capability/permission check failed."""


class CompositionError(FabricError):
    """Invalid composition graph or lifecycle transition."""


class StateError(FabricError):
    """Persistent state load/save/migration failure."""


class DependencyError(FabricError):
    """Missing, cyclic, or incompatible dependency."""
