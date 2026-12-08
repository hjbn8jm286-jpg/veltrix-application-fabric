# SDK-13-INTERFACE-INVENTORY

Path: `/Users/dangzihao/Documents/ChatGPT/Veltrix-Romantica/sdk/`  
Package: `__version__ = "0.2.0-preview"`

Exported services (`sdk/services/__init__.py`):
VIDService, VMemoryService, VVaultService, VDriveService, VIPCService, VEventService,
VAgentService, VTaskService, VPermissionService, VAuditService, VSyncService, VThemeService, VPackageService
(+ VMeterService extension)

| Service | Module file | Notes |
| --- | --- | --- |
| V-ID | vid.py | VIDService |
| V-Memory | vmemory.py | VMemoryService |
| V-Vault | vvault.py | VVaultService |
| V-Drive | vdrive.py | VDriveService |
| V-IPC | vipc.py | VIPCService |
| V-Event | vevent.py | VEventService |
| V-Agent | vagent.py | VAgentService |
| V-Task | vtask.py | VTaskService |
| V-Permission | vpermission.py | VPermissionService, ALL_CAPABILITIES |
| V-Audit | vaudit.py | VAuditService |
| V-Sync | vsync.py | VSyncService |
| V-Theme | vtheme.py | VThemeService, THEMES |
| V-Package | vpackage.py | VPackageService |

iCloud materialization prevented exhaustive per-method scraping this round; exports above are from a successful read of `services/__init__.py`. Fabric does not vendor these modules.
