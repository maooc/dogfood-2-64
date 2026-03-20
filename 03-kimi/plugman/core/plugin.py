"""Plugin data models."""

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class PluginStatus(Enum):
    """Plugin status enumeration."""
    INSTALLED = "installed"
    ENABLED = "enabled"
    DISABLED = "disabled"
    ERROR = "error"
    UNINSTALLED = "uninstalled"


@dataclass
class PluginMetadata:
    """Plugin metadata."""
    name: str
    version: str
    description: str = ""
    author: str = ""
    email: str = ""
    url: str = ""
    license: str = "MIT"
    tags: List[str] = field(default_factory=list)
    entry_point: str = "plugin.py"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PluginMetadata":
        """Create from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class PluginDependency:
    """Plugin dependency."""
    name: str
    version_constraint: str = "*"
    optional: bool = False


@dataclass
class Plugin:
    """Plugin representation."""
    metadata: PluginMetadata
    path: Path
    status: PluginStatus = PluginStatus.INSTALLED
    dependencies: List[PluginDependency] = field(default_factory=list)
    enabled_at: Optional[datetime] = None
    installed_at: Optional[datetime] = None
    config: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if self.installed_at is None:
            self.installed_at = datetime.now()
    
    @property
    def id(self) -> str:
        """Get plugin unique identifier."""
        return f"{self.metadata.name}@{self.metadata.version}"
    
    @property
    def is_enabled(self) -> bool:
        """Check if plugin is enabled."""
        return self.status == PluginStatus.ENABLED
    
    @property
    def entry_file(self) -> Path:
        """Get plugin entry file path."""
        return self.path / self.metadata.entry_point
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "metadata": self.metadata.to_dict(),
            "path": str(self.path),
            "status": self.status.value,
            "dependencies": [
                {"name": d.name, "version_constraint": d.version_constraint, "optional": d.optional}
                for d in self.dependencies
            ],
            "enabled_at": self.enabled_at.isoformat() if self.enabled_at else None,
            "installed_at": self.installed_at.isoformat() if self.installed_at else None,
            "config": self.config,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Plugin":
        """Create from dictionary."""
        metadata = PluginMetadata.from_dict(data.get("metadata", {}))
        
        dependencies = [
            PluginDependency(**d) for d in data.get("dependencies", [])
        ]
        
        enabled_at = None
        if data.get("enabled_at"):
            enabled_at = datetime.fromisoformat(data["enabled_at"])
        
        installed_at = None
        if data.get("installed_at"):
            installed_at = datetime.fromisoformat(data["installed_at"])
        
        return cls(
            metadata=metadata,
            path=Path(data["path"]),
            status=PluginStatus(data.get("status", "installed")),
            dependencies=dependencies,
            enabled_at=enabled_at,
            installed_at=installed_at,
            config=data.get("config", {}),
        )
    
    def save_manifest(self) -> None:
        """Save plugin manifest to disk."""
        manifest_path = self.path / "plugin.json"
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
    
    @classmethod
    def load_from_path(cls, path: Path) -> Optional["Plugin"]:
        """Load plugin from path."""
        manifest_path = path / "plugin.json"
        if not manifest_path.exists():
            return None
        
        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            data["path"] = str(path)
            return cls.from_dict(data)
        except (json.JSONDecodeError, KeyError, ValueError):
            return None
    
    def enable(self) -> None:
        """Enable the plugin."""
        self.status = PluginStatus.ENABLED
        self.enabled_at = datetime.now()
    
    def disable(self) -> None:
        """Disable the plugin."""
        self.status = PluginStatus.DISABLED
        self.enabled_at = None
