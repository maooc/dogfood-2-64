"""Version checking and comparison utilities."""

from dataclasses import dataclass
from typing import Dict, Optional, Tuple
import re
import urllib.request
import urllib.error
import json

from packaging.version import Version, InvalidVersion


PYPI_API_URL = "https://pypi.org/pypi/{package}/json"
REQUEST_TIMEOUT = 10


@dataclass
class VersionInfo:
    """Version information with comparison support."""
    version: str
    parsed: Version
    
    def __init__(self, version_str: str):
        self.version = version_str
        try:
            self.parsed = Version(version_str)
        except InvalidVersion:
            self.parsed = Version("0.0.0")
    
    def __str__(self) -> str:
        return self.version
    
    def __repr__(self) -> str:
        return f"VersionInfo({self.version})"
    
    def __eq__(self, other) -> bool:
        if isinstance(other, VersionInfo):
            return self.parsed == other.parsed
        if isinstance(other, str):
            return self.parsed == Version(other)
        return NotImplemented
    
    def __lt__(self, other) -> bool:
        if isinstance(other, VersionInfo):
            return self.parsed < other.parsed
        if isinstance(other, str):
            return self.parsed < Version(other)
        return NotImplemented
    
    def __le__(self, other) -> bool:
        return self == other or self < other
    
    def __gt__(self, other) -> bool:
        if isinstance(other, VersionInfo):
            return self.parsed > other.parsed
        if isinstance(other, str):
            return self.parsed > Version(other)
        return NotImplemented
    
    def __ge__(self, other) -> bool:
        return self == other or self > other
    
    @property
    def major(self) -> int:
        return self.parsed.major
    
    @property
    def minor(self) -> int:
        return self.parsed.minor
    
    @property
    def patch(self) -> int:
        return self.parsed.micro


@dataclass
class UpdateInfo:
    """Information about available updates."""
    package_name: str
    current_version: str
    latest_version: str
    has_update: bool
    source: str = "pypi"
    error: Optional[str] = None


class PyPIClient:
    """Client for fetching package information from PyPI."""
    
    _cache: Dict[str, Tuple[str, str]] = {}
    
    @classmethod
    def get_latest_version(cls, package_name: str, timeout: int = REQUEST_TIMEOUT) -> Optional[str]:
        """
        Get the latest version of a package from PyPI.
        
        Args:
            package_name: Name of the package to check
            timeout: Request timeout in seconds
            
        Returns:
            Latest version string, or None if not found
        """
        if package_name in cls._cache:
            return cls._cache[package_name][0]
        
        url = PYPI_API_URL.format(package=package_name)
        
        try:
            request = urllib.request.Request(
                url,
                headers={"Accept": "application/json", "User-Agent": "plugman/1.0.0"}
            )
            
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = json.loads(response.read().decode('utf-8'))
                
            info = data.get("info", {})
            latest_version = info.get("version")
            
            if latest_version:
                cls._cache[package_name] = (latest_version, url)
                return latest_version
                
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise
        except (urllib.error.URLError, json.JSONDecodeError, KeyError):
            return None
        
        return None
    
    @classmethod
    def clear_cache(cls) -> None:
        """Clear the version cache."""
        cls._cache.clear()


class VersionChecker:
    """Check and compare plugin versions."""
    
    @staticmethod
    def parse_version(version_str: str) -> VersionInfo:
        """Parse version string to VersionInfo."""
        return VersionInfo(version_str)
    
    @staticmethod
    def compare(v1: str, v2: str) -> int:
        """
        Compare two version strings.
        Returns: -1 if v1 < v2, 0 if v1 == v2, 1 if v1 > v2
        """
        ver1 = VersionInfo(v1)
        ver2 = VersionInfo(v2)
        if ver1 < ver2:
            return -1
        elif ver1 > ver2:
            return 1
        return 0
    
    @staticmethod
    def is_compatible(required: str, actual: str) -> bool:
        """Check if actual version is compatible with required version."""
        req = VersionInfo(required)
        act = VersionInfo(actual)
        return act >= req
    
    @staticmethod
    def parse_requirement(req_str: str) -> Tuple[str, Optional[str]]:
        """
        Parse a requirement string like 'package>=1.0.0'.
        Returns (package_name, version_constraint) or (package_name, None).
        """
        pattern = r'^([a-zA-Z0-9_-]+)\s*([<>=!]+)\s*([0-9][\w.]*)?$'
        match = re.match(pattern, req_str.strip())
        if match:
            name = match.group(1)
            operator = match.group(2)
            version = match.group(3)
            if version:
                return (name, f"{operator}{version}")
            return (name, None)
        
        name_pattern = r'^([a-zA-Z0-9_-]+)$'
        name_match = re.match(name_pattern, req_str.strip())
        if name_match:
            return (name_match.group(1), None)
        
        return (req_str.strip(), None)
    
    @staticmethod
    def check_version_constraint(version: str, constraint: str) -> bool:
        """
        Check if version satisfies the constraint.
        Constraint format: '>=1.0.0', '<2.0.0', '==1.5.0', etc.
        """
        if not constraint:
            return True
        
        ver = VersionInfo(version)
        
        if constraint.startswith(">="):
            return ver >= constraint[2:]
        elif constraint.startswith("<="):
            return ver <= constraint[2:]
        elif constraint.startswith("=="):
            return ver == constraint[2:]
        elif constraint.startswith("!="):
            return ver != constraint[2:]
        elif constraint.startswith(">"):
            return ver > constraint[1:]
        elif constraint.startswith("<"):
            return ver < constraint[1:]
        elif constraint.startswith("~="):
            base = constraint[2:]
            base_ver = VersionInfo(base)
            return (ver >= base and 
                    ver.major == base_ver.major and 
                    ver.minor == base_ver.minor)
        
        return ver == constraint
    
    @staticmethod
    def check_for_update(
        package_name: str,
        current_version: str,
        timeout: int = REQUEST_TIMEOUT
    ) -> UpdateInfo:
        """
        Check if a package has an update available on PyPI.
        
        Args:
            package_name: Name of the package to check
            current_version: Currently installed version
            timeout: Request timeout in seconds
            
        Returns:
            UpdateInfo with update availability
        """
        try:
            latest_version = PyPIClient.get_latest_version(package_name, timeout)
            
            if latest_version is None:
                return UpdateInfo(
                    package_name=package_name,
                    current_version=current_version,
                    latest_version=current_version,
                    has_update=False,
                    error="Package not found on PyPI"
                )
            
            has_update = VersionChecker.compare(current_version, latest_version) < 0
            
            return UpdateInfo(
                package_name=package_name,
                current_version=current_version,
                latest_version=latest_version,
                has_update=has_update
            )
            
        except Exception as e:
            return UpdateInfo(
                package_name=package_name,
                current_version=current_version,
                latest_version=current_version,
                has_update=False,
                error=str(e)
            )
    
    @staticmethod
    def check_dependency_updates(
        dependencies: list,
        timeout: int = REQUEST_TIMEOUT
    ) -> list:
        """
        Check for updates for a list of dependencies.
        
        Args:
            dependencies: List of requirement strings
            timeout: Request timeout in seconds
            
        Returns:
            List of UpdateInfo for each dependency
        """
        results = []
        
        for dep in dependencies:
            pkg_name, constraint = VersionChecker.parse_requirement(dep)
            
            try:
                latest = PyPIClient.get_latest_version(pkg_name, timeout)
                
                if latest:
                    current = constraint.lstrip("<>=!") if constraint else "unknown"
                    has_update = constraint is None or not VersionChecker.check_version_constraint(
                        latest, constraint
                    )
                    
                    results.append(UpdateInfo(
                        package_name=pkg_name,
                        current_version=current,
                        latest_version=latest,
                        has_update=has_update
                    ))
                else:
                    results.append(UpdateInfo(
                        package_name=pkg_name,
                        current_version=constraint or "unknown",
                        latest_version="unknown",
                        has_update=False,
                        error="Package not found"
                    ))
            except Exception as e:
                results.append(UpdateInfo(
                    package_name=pkg_name,
                    current_version=constraint or "unknown",
                    latest_version="unknown",
                    has_update=False,
                    error=str(e)
                ))
        
        return results
