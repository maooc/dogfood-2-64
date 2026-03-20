"""Configuration management."""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional


class Config:
    """Configuration manager for plugman."""
    
    DEFAULT_CONFIG = {
        "plugin_dir": "~/.plugman/plugins",
        "data_dir": "~/.plugman/data",
        "log_level": "INFO",
        "auto_enable": True,
        "check_updates": True,
        "registry_url": "",
    }
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self._get_default_config_path()
        self._config: Dict[str, Any] = {}
        self.load()
    
    def _get_default_config_path(self) -> str:
        """Get the default configuration file path."""
        home = Path.home()
        config_dir = home / ".plugman"
        config_dir.mkdir(parents=True, exist_ok=True)
        return str(config_dir / "config.json")
    
    def load(self) -> None:
        """Load configuration from file."""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self._config = json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Failed to load config: {e}")
                self._config = self.DEFAULT_CONFIG.copy()
        else:
            self._config = self.DEFAULT_CONFIG.copy()
            self.save()
    
    def save(self) -> None:
        """Save configuration to file."""
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self._config, f, indent=2, ensure_ascii=False)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value."""
        return self._config.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """Set a configuration value."""
        self._config[key] = value
        self.save()
    
    def get_plugin_dir(self) -> Path:
        """Get the plugin directory path."""
        path = Path(self.get("plugin_dir", "~/.plugman/plugins")).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    def get_data_dir(self) -> Path:
        """Get the data directory path."""
        path = Path(self.get("data_dir", "~/.plugman/data")).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        return path
