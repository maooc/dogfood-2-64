"""Version handling utilities."""

import re
from dataclasses import dataclass
from typing import Optional, List


@dataclass(frozen=True, order=True)
class Version:
    """Semantic version representation."""
    
    major: int
    minor: int = 0
    patch: int = 0
    prerelease: Optional[str] = None
    build: Optional[str] = None
    
    def __str__(self) -> str:
        version = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            version += f"-{self.prerelease}"
        if self.build:
            version += f"+{self.build}"
        return version
    
    @classmethod
    def parse(cls, version_str: str) -> "Version":
        """Parse a version string into a Version object."""
        pattern = r'^(?P<major>\d+)(?:\.(?P<minor>\d+))?(?:\.(?P<patch>\d+))?(?:-(?P<prerelease>[a-zA-Z0-9.]+))?(?:\+(?P<build>[a-zA-Z0-9.]+))?$'
        match = re.match(pattern, version_str.strip())
        
        if not match:
            raise ValueError(f"Invalid version string: {version_str}")
        
        groups = match.groupdict()
        return cls(
            major=int(groups['major']),
            minor=int(groups['minor'] or 0),
            patch=int(groups['patch'] or 0),
            prerelease=groups['prerelease'],
            build=groups['build']
        )
    
    def satisfies(self, constraint: str) -> bool:
        """Check if this version satisfies a constraint."""
        return VersionConstraint(constraint).matches(self)


class VersionConstraint:
    """Version constraint parser and checker."""
    
    def __init__(self, constraint: str):
        self.constraint = constraint.strip()
        self._parsed = self._parse()
    
    def _parse(self) -> List[tuple]:
        """Parse constraint into list of (operator, version) tuples."""
        if not self.constraint or self.constraint == '*':
            return []
        
        parts = self.constraint.split(',')
        result = []
        
        for part in parts:
            part = part.strip()
            if part.startswith('>='):
                result.append(('>=', Version.parse(part[2:])))
            elif part.startswith('<='):
                result.append(('<=', Version.parse(part[2:])))
            elif part.startswith('>'):
                result.append(('>', Version.parse(part[1:])))
            elif part.startswith('<'):
                result.append(('<', Version.parse(part[1:])))
            elif part.startswith('^'):
                version = Version.parse(part[1:])
                result.append(('>=', version))
                result.append(('<', Version(version.major + 1, 0, 0)))
            elif part.startswith('~'):
                version = Version.parse(part[1:])
                result.append(('>=', version))
                result.append(('<', Version(version.major, version.minor + 1, 0)))
            elif part.startswith('='):
                result.append(('=', Version.parse(part[1:])))
            else:
                result.append(('=', Version.parse(part)))
        
        return result
    
    def matches(self, version: Version) -> bool:
        """Check if a version matches this constraint."""
        if not self._parsed:
            return True
        
        for op, target in self._parsed:
            if op == '=' and version != target:
                return False
            elif op == '>' and not (version > target):
                return False
            elif op == '<' and not (version < target):
                return False
            elif op == '>=' and not (version >= target):
                return False
            elif op == '<=' and not (version <= target):
                return False
        
        return True
    
    def __str__(self) -> str:
        return self.constraint
