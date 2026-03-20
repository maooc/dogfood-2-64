"""Plugin data model for plugman."""

import dataclasses
from typing import List, Dict, Optional, Any
from packaging.requirements import Requirement
from packaging.version import Version


@dataclasses.dataclass
class Plugin:
    """Represents a plugin with its metadata and state."""
    
    name: str
    version: str
    description: str = ""
    author: str = ""
    author_email: str = ""
    dependencies: List[str] = dataclasses.field(default_factory=list)
    entry_point: str = ""
    enabled: bool = False
    installed: bool = False
    metadata: Dict[str, Any] = dataclasses.field(default_factory=dict)
    path: Optional[str] = None
    
    def __post_init__(self):
        self._version_obj = Version(self.version)
        self._dependencies_parsed = [Requirement(dep) for dep in self.dependencies]
    
    @property
    def version_obj(self) -> Version:
        """Get parsed version object."""
        return self._version_obj
    
    @property
    def dependencies_parsed(self) -> List[Requirement]:
        """Get parsed dependencies."""
        return self._dependencies_parsed
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert plugin to dictionary representation."""
        return dataclasses.asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Plugin':
        """Create plugin from dictionary."""
        return cls(**data)
    
    def meets_requirement(self, requirement: Requirement) -> bool:
        """Check if plugin meets a version requirement."""
        return self.name == requirement.name and self.version_obj in requirement.specifier
    
    def __lt__(self, other: 'Plugin') -> bool:
        """Compare plugins by name and version."""
        if self.name != other.name:
            return self.name < other.name
        return self.version_obj < other.version_obj
    
    def __eq__(self, other: object) -> bool:
        """Check if two plugins are equal."""
        if not isinstance(other, Plugin):
            return NotImplemented
        return (self.name == other.name and 
                self.version == other.version)
    
    def __hash__(self) -> int:
        """Hash plugin for dictionary keys."""
        return hash((self.name, self.version))
