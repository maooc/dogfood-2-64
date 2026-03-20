"""Tests for plugman plugin loader."""

import pytest
import sys
from pathlib import Path
import tempfile
import shutil

from plugman.core.loader import (
    PluginLoader, 
    IsolatedModule,
    PLUGIN_MODULE_PREFIX,
    PLUGIN_MODULE_PREFIX_NORMAL
)


class TestPluginLoader:
    """Tests for PluginLoader class."""
    
    def test_discover_plugins_empty(self):
        """Test discovering plugins in empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = PluginLoader(plugins_dir=Path(tmpdir))
            plugins = loader.discover_plugins()
            
            assert len(plugins) == 0
    
    def test_discover_plugins_with_yaml(self):
        """Test discovering plugins with plugin.yaml."""
        with tempfile.TemporaryDirectory() as tmpdir:
            plugin_dir = Path(tmpdir) / "test-plugin"
            plugin_dir.mkdir()
            
            plugin_yaml = plugin_dir / "plugin.yaml"
            plugin_yaml.write_text("name: test-plugin\nversion: '1.0.0'")
            
            loader = PluginLoader(plugins_dir=Path(tmpdir))
            plugins = loader.discover_plugins()
            
            assert "test-plugin" in plugins
            assert plugins["test-plugin"] == plugin_dir
    
    def test_discover_plugins_with_json(self):
        """Test discovering plugins with plugin.json."""
        with tempfile.TemporaryDirectory() as tmpdir:
            plugin_dir = Path(tmpdir) / "json-plugin"
            plugin_dir.mkdir()
            
            plugin_json = plugin_dir / "plugin.json"
            plugin_json.write_text('{"name": "json-plugin", "version": "1.0.0"}')
            
            loader = PluginLoader(plugins_dir=Path(tmpdir))
            plugins = loader.discover_plugins()
            
            assert "json-plugin" in plugins
    
    def test_install_plugin_files(self):
        """Test installing plugin files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            source_dir = Path(tmpdir) / "source"
            source_dir.mkdir()
            (source_dir / "plugin.yaml").write_text("name: test")
            (source_dir / "main.py").write_text("print('hello')")
            
            plugins_dir = Path(tmpdir) / "plugins"
            loader = PluginLoader(plugins_dir=plugins_dir)
            
            dest = loader.install_plugin_files(source_dir, "test-plugin")
            
            assert dest.exists()
            assert (dest / "plugin.yaml").exists()
            assert (dest / "main.py").exists()
    
    def test_remove_plugin_files(self):
        """Test removing plugin files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            plugin_dir = Path(tmpdir) / "test-plugin"
            plugin_dir.mkdir()
            (plugin_dir / "plugin.yaml").write_text("name: test")
            
            loader = PluginLoader(plugins_dir=Path(tmpdir))
            result = loader.remove_plugin_files("test-plugin")
            
            assert result
            assert not plugin_dir.exists()
    
    def test_load_module_from_path(self):
        """Test loading a Python module from path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            module_path = Path(tmpdir) / "test_module.py"
            module_path.write_text("VALUE = 42")
            
            loader = PluginLoader()
            module = loader.load_module_from_path("test_module", module_path, isolated=False)
            
            assert hasattr(module, "VALUE")
            assert module.VALUE == 42
    
    def test_load_module_isolated(self):
        """Test loading a module in isolated mode."""
        with tempfile.TemporaryDirectory() as tmpdir:
            module_path = Path(tmpdir) / "isolated_module.py"
            module_path.write_text("ISOLATED_VALUE = 'isolated'")
            
            loader = PluginLoader()
            module = loader.load_module_from_path("isolated_module", module_path, isolated=True)
            
            assert hasattr(module, "ISOLATED_VALUE")
            assert module.ISOLATED_VALUE == "isolated"
    
    def test_unload_module(self):
        """Test unloading a module."""
        with tempfile.TemporaryDirectory() as tmpdir:
            module_path = Path(tmpdir) / "unload_test.py"
            module_path.write_text("UNLOAD_TEST = True")
            
            loader = PluginLoader()
            loader.load_module_from_path("unload_test", module_path, isolated=False)
            
            result = loader.unload_module("unload_test")
            
            assert result
            assert len(loader._loaded_modules) == 0
    
    def test_unload_isolated_module(self):
        """Test unloading an isolated module."""
        with tempfile.TemporaryDirectory() as tmpdir:
            module_path = Path(tmpdir) / "isolated_unload.py"
            module_path.write_text("ISOLATED_UNLOAD = True")
            
            loader = PluginLoader()
            module = loader.load_module_from_path("isolated_unload", module_path, isolated=True)
            
            module_name = [k for k in loader._loaded_modules.keys()][0]
            assert module_name.startswith(PLUGIN_MODULE_PREFIX)
            
            result = loader.unload_module(module_name)
            
            assert result
            assert module_name not in loader._loaded_modules
            assert module_name not in sys.modules


class TestIsolationCleanup:
    """Tests for isolation cleanup functionality."""
    
    def test_isolation_does_not_pollute_sys_modules(self):
        """Test that isolated loading doesn't pollute sys.modules with standard names."""
        with tempfile.TemporaryDirectory() as tmpdir:
            module_path = Path(tmpdir) / "pollution_test.py"
            module_path.write_text("POLLUTION_TEST = True")
            
            original_modules = set(sys.modules.keys())
            
            loader = PluginLoader()
            loader.load_module_from_path("pollution_test", module_path, isolated=True)
            
            current_modules = set(sys.modules.keys())
            new_modules = current_modules - original_modules
            
            for mod in new_modules:
                assert mod.startswith(PLUGIN_MODULE_PREFIX), f"Module {mod} pollutes sys.modules"
            
            loader.cleanup()
    
    def test_cleanup_removes_all_loaded_modules(self):
        """Test that cleanup removes all loaded modules."""
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = PluginLoader()
            
            for i in range(3):
                module_path = Path(tmpdir) / f"cleanup_test_{i}.py"
                module_path.write_text(f"VALUE_{i} = {i}")
                loader.load_module_from_path(f"cleanup_test_{i}", module_path, isolated=True)
            
            assert len(loader._loaded_modules) == 3
            
            loader.cleanup()
            
            assert len(loader._loaded_modules) == 0
            assert len(loader._isolated_modules) == 0
    
    def test_unload_removes_sys_path_addition(self):
        """Test that unloading removes added sys.path entries."""
        with tempfile.TemporaryDirectory() as tmpdir:
            plugin_dir = Path(tmpdir) / "plugins"
            plugin_dir.mkdir()
            module_path = plugin_dir / "sys_path_test.py"
            module_path.write_text("SYS_PATH_TEST = True")
            
            original_sys_path = sys.path.copy()
            
            loader = PluginLoader()
            loader.load_module_from_path("sys_path_test", module_path, isolated=True)
            
            assert str(plugin_dir) in sys.path
            
            loader.cleanup()
            
            assert str(plugin_dir) not in sys.path
    
    def test_multiple_load_unload_cycles(self):
        """Test multiple load/unload cycles don't accumulate garbage."""
        with tempfile.TemporaryDirectory() as tmpdir:
            module_path = Path(tmpdir) / "cycle_test.py"
            module_path.write_text("CYCLE_TEST = True")
            
            loader = PluginLoader()
            
            for _ in range(5):
                module = loader.load_module_from_path("cycle_test", module_path, isolated=True)
                assert hasattr(module, "CYCLE_TEST")
                loader.cleanup()
            
            assert len(loader._loaded_modules) == 0
            assert len(loader._isolated_modules) == 0
    
    def test_isolated_module_tracking(self):
        """Test that isolated modules are properly tracked."""
        with tempfile.TemporaryDirectory() as tmpdir:
            module_path = Path(tmpdir) / "tracked_module.py"
            module_path.write_text("TRACKED = True")
            
            loader = PluginLoader()
            loader.load_module_from_path("tracked_module", module_path, isolated=True)
            
            assert len(loader._isolated_modules) == 1
            
            module_name = list(loader._isolated_modules.keys())[0]
            isolated_info = loader._isolated_modules[module_name]
            
            assert isinstance(isolated_info, IsolatedModule)
            assert isolated_info.name == module_name
            assert isolated_info.path == module_path
    
    def test_get_loaded_modules(self):
        """Test getting list of loaded modules."""
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = PluginLoader()
            
            for i in range(3):
                module_path = Path(tmpdir) / f"get_loaded_{i}.py"
                module_path.write_text(f"VALUE_{i} = {i}")
                loader.load_module_from_path(f"get_loaded_{i}", module_path, isolated=False)
            
            loaded = loader.get_loaded_modules()
            
            assert len(loaded) == 3
    
    def test_is_module_loaded(self):
        """Test checking if a module is loaded."""
        with tempfile.TemporaryDirectory() as tmpdir:
            module_path = Path(tmpdir) / "is_loaded_test.py"
            module_path.write_text("IS_LOADED = True")
            
            loader = PluginLoader()
            
            assert not loader.is_module_loaded("is_loaded_test")
            
            loader.load_module_from_path("is_loaded_test", module_path, isolated=False)
            
            assert loader.is_module_loaded("is_loaded_test")
    
    def test_normal_load_uses_correct_prefix(self):
        """Test that normal loading uses correct module prefix."""
        with tempfile.TemporaryDirectory() as tmpdir:
            module_path = Path(tmpdir) / "prefix_test.py"
            module_path.write_text("PREFIX_TEST = True")
            
            loader = PluginLoader()
            loader.load_module_from_path("prefix_test", module_path, isolated=False)
            
            expected_name = f"{PLUGIN_MODULE_PREFIX_NORMAL}prefix_test"
            assert expected_name in loader._loaded_modules
            assert expected_name in sys.modules


class TestIsolatedModule:
    """Tests for IsolatedModule dataclass."""
    
    def test_isolated_module_create(self):
        """Test creating IsolatedModule."""
        mod = IsolatedModule(
            name="test_module",
            path=Path("/tmp/test.py"),
            sys_path_added="/tmp"
        )
        
        assert mod.name == "test_module"
        assert mod.path == Path("/tmp/test.py")
        assert mod.sys_path_added == "/tmp"
    
    def test_isolated_module_no_sys_path(self):
        """Test IsolatedModule without sys_path_added."""
        mod = IsolatedModule(
            name="test_module",
            path=Path("/tmp/test.py")
        )
        
        assert mod.sys_path_added is None
