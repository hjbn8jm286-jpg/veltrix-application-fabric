"""Host vs VOS-native adaptation boundary for Application Fabric."""

from .host import HostAdapter
from .native import NativeAdapter

__all__ = ["HostAdapter", "NativeAdapter"]
