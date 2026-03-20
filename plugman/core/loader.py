"""Plugin loader with isolation support."""

import importlib
import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
import hashlib
import shutil
import tempfile


PLUGIN_MODULE_PREFIX = "_plugman_isolated_"
PLUGIN_MODULE_PREFIX_NORMAL = "plugman_plugin_"


@dataclass
class IsolatedModule:
    """Tracks an isolated module for cleanup."""
    name: str
    path: Path
    sys_path_added: Optional[str] = None


class PluginLoader:
    """Load plugins with optional isolation."""
    
    def __init__(self, plugins_dir: Optional[Path] = None):
        self.plugins_dir = plugins_dir or Path.home() / ".plugman" / "plugins"
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        self._loaded_modules: Dict[str, Any] = {}
        self._isolated_modules: Dict[str, IsolatedModule] = {}
    
    def discover_plugins(self, search_path: Optional[Path] = None) -> Dict[str, Path]:
        """Discover available plugins in a directory."""
        plugins: Dict[str, Path] = {}
        search_dir = search_path or self.plugins_dir
        
        if not search_dir.exists():
            return plugins
        
        for item in search_dir.iterdir():
            if item.is_dir():
                plugin_yaml = item / "plugin.yaml"
                plugin_json = item / "plugin.json"
                pyproject_toml = item / "pyproject.toml"
                
                if plugin_yaml.exists() or plugin_json.exists() or pyproject_toml.exists():
                    plugins[item.name] = item
        
        return plugins
    
    def load_module_from_path(
        self, 
        module_name: str, 
        module_path: Path,
        isolated: bool = False
    ) -> Any:
        """Load a Python module from a file path."""
        if isolated:
            return self._load_isolated(module_name, module_path)
        return self._load_normal(module_name, module_path)
    
    def _load_normal(self, module_name: str, module_path: Path) -> Any:
        """Load module in normal mode."""
        full_name = f"{PLUGIN_MODULE_PREFIX_NORMAL}{module_name}"
        
        if full_name in self._loaded_modules:
            return self._loaded_modules[full_name]
        
        spec = importlib.util.spec_from_file_location(full_name, module_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load module from {module_path}")
        
        module = importlib.util.module_from_spec(spec)
        sys.modules[full_name] = module
        spec.loader.exec_module(module)
        self._loaded_modules[full_name] = module
        
        return module
    
    def _load_isolated(self, module_name: str, module_path: Path) -> Any:
        """Load module in isolated environment."""
        unique_name = self._generate_unique_name(module_name, module_path)
        
        plugin_dir = str(module_path.parent)
        path_added = None
        
        if plugin_dir not in sys.path:
            sys.path.insert(0, plugin_dir)
            path_added = plugin_dir
        
        spec = importlib.util.spec_from_file_location(unique_name, module_path)
        if spec is None or spec.loader is None:
            if path_added and path_added in sys.path:
                sys.path.remove(path_added)
            raise ImportError(f"Cannot load module from {module_path}")
        
        module = importlib.util.module_from_spec(spec)
        sys.modules[unique_name] = module
        spec.loader.exec_module(module)
        
        self._loaded_modules[unique_name] = module
        self._isolated_modules[unique_name] = IsolatedModule(
            name=unique_name,
            path=module_path,
            sys_path_added=path_added
        )
        
        return module
    
    def _generate_unique_name(self, base_name: str, path: Path) -> str:
        """Generate unique module name based on path hash."""
        path_hash = hashlib.md5(str(path.absolute()).encode()).hexdigest()[:8]
        return f"{PLUGIN_MODULE_PREFIX}{base_name}_{path_hash}"
    
    def unload_module(self, module_name: str) -> bool:
        """Unload a previously loaded module."""
        full_name = module_name
        if not module_name.startswith(PLUGIN_MODULE_PREFIX) and not module_name.startswith(PLUGIN_MODULE_PREFIX_NORMAL):
            full_name = f"{PLUGIN_MODULE_PREFIX_NORMAL}{module_name}"
        
        if full_name in self._loaded_modules:
            del self._loaded_modules[full_name]
            
            if full_name in sys.modules:
                del sys.modules[full_name]
            
            if full_name in self._isolated_modules:
                isolated = self._isolated_modules[full_name]
                if isolated.sys_path_added and isolated.sys_path_added in sys.path:
                    sys.path.remove(isolated.sys_path_added)
                del self._isolated_modules[full_name]
            
            return True
        return False
    
    def install_plugin_files(self, source: Path, plugin_name: str) -> Path:
        """Copy plugin files to plugins directory."""
        dest = self.plugins_dir / plugin_name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(source, dest)
        return dest
    
    def remove_plugin_files(self, plugin_name: str) -> bool:
        """Remove plugin files from plugins directory."""
        dest = self.plugins_dir / plugin_name
        if dest.exists():
            shutil.rmtree(dest)
            return True
        return False
    
    def get_plugin_path(self, plugin_name: str) -> Optional[Path]:
        """Get the installation path of a plugin."""
        path = self.plugins_dir / plugin_name
        return path if path.exists() else None
    
    def load_entry_point(
        self, 
        plugin_path: Path, 
        entry_point: str,
        isolated: bool = True
    ) -> Any:
        """Load and return the entry point object from a plugin."""
        module_path, _, attr_name = entry_point.partition(":")
        
        if not module_path:
            raise ValueError(f"Invalid entry point format: {entry_point}")
        
        if module_path.endswith(".py"):
            py_file = plugin_path / module_path
        else:
            py_file = plugin_path / f"{module_path.replace('.', '/')}.py"
        
        if not py_file.exists():
            init_file = plugin_path / module_path.replace('.', '/') / "__init__.py"
            if init_file.exists():
                py_file = init_file
            else:
                raise FileNotFoundError(f"Cannot find module: {module_path}")
        
        module = self.load_module_from_path(
            plugin_path.name,
            py_file,
            isolated=isolated
        )
        
        if attr_name:
            return getattr(module, attr_name)
        return module
    
    def cleanup(self) -> None:
        """Cleanup all loaded modules."""
        for module_name in list(self._loaded_modules.keys()):
            self.unload_module(module_name)
    
    def get_loaded_modules(self) -> Set[str]:
        """Get names of all loaded modules."""
        return set(self._loaded_modules.keys())
    
    def is_module_loaded(self, module_name: str) -> bool:
        """Check if a module is loaded."""
        full_name = module_name
        if not module_name.startswith(PLUGIN_MODULE_PREFIX) and not module_name.startswith(PLUGIN_MODULE_PREFIX_NORMAL):
            full_name = f"{PLUGIN_MODULE_PREFIX_NORMAL}{module_name}"
        return full_name in self._loaded_modules
