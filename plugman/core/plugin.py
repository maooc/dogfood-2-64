"""Plugin data structures and state management."""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
import json


class PluginState(Enum):
    """Plugin state enumeration."""
    INSTALLED = "installed"
    ENABLED = "enabled"
    DISABLED = "disabled"
    UNINSTALLED = "uninstalled"


@dataclass
class PluginInfo:
    """Plugin metadata information."""
    name: str
    version: str
    description: str = ""
    author: str = ""
    entry_point: str = ""
    dependencies: List[str] = field(default_factory=list)
    python_version: Optional[str] = None
    homepage: Optional[str] = None
    license: Optional[str] = None
    keywords: List[str] = field(default_factory=list)
    classifiers: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "author": self.author,
            "entry_point": self.entry_point,
            "dependencies": self.dependencies,
            "python_version": self.python_version,
            "homepage": self.homepage,
            "license": self.license,
            "keywords": self.keywords,
            "classifiers": self.classifiers,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PluginInfo":
        """Create from dictionary."""
        return cls(
            name=data.get("name", ""),
            version=data.get("version", "0.0.0"),
            description=data.get("description", ""),
            author=data.get("author", ""),
            entry_point=data.get("entry_point", ""),
            dependencies=data.get("dependencies", []),
            python_version=data.get("python_version"),
            homepage=data.get("homepage"),
            license=data.get("license"),
            keywords=data.get("keywords", []),
            classifiers=data.get("classifiers", []),
        )
    
    @classmethod
    def from_yaml(cls, data: Dict[str, Any]) -> "PluginInfo":
        """Create from YAML data (plugin.yaml format)."""
        return cls(
            name=data.get("name", ""),
            version=data.get("version", "0.0.0"),
            description=data.get("description", ""),
            author=data.get("author", ""),
            entry_point=data.get("entry_point", data.get("entry-point", "")),
            dependencies=data.get("dependencies", []),
            python_version=data.get("python_version", data.get("python-version")),
            homepage=data.get("homepage"),
            license=data.get("license"),
            keywords=data.get("keywords", []),
            classifiers=data.get("classifiers", []),
        )


@dataclass
class Plugin:
    """Plugin instance with state and metadata."""
    info: PluginInfo
    state: PluginState = PluginState.UNINSTALLED
    path: Optional[Path] = None
    installed_at: Optional[str] = None
    enabled_at: Optional[str] = None
    
    def __post_init__(self):
        if isinstance(self.path, str):
            self.path = Path(self.path)
    
    @property
    def name(self) -> str:
        return self.info.name
    
    @property
    def version(self) -> str:
        return self.info.version
    
    @property
    def is_enabled(self) -> bool:
        return self.state == PluginState.ENABLED
    
    @property
    def is_installed(self) -> bool:
        return self.state in (PluginState.INSTALLED, PluginState.ENABLED, PluginState.DISABLED)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "info": self.info.to_dict(),
            "state": self.state.value,
            "path": str(self.path) if self.path else None,
            "installed_at": self.installed_at,
            "enabled_at": self.enabled_at,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Plugin":
        """Create from dictionary."""
        return cls(
            info=PluginInfo.from_dict(data.get("info", {})),
            state=PluginState(data.get("state", "uninstalled")),
            path=Path(data["path"]) if data.get("path") else None,
            installed_at=data.get("installed_at"),
            enabled_at=data.get("enabled_at"),
        )
    
    def to_json(self) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> "Plugin":
        """Deserialize from JSON string."""
        return cls.from_dict(json.loads(json_str))
