"""Exceptions for plugman."""


class PlugmanError(Exception):
    """Base exception class for plugman errors."""
    
    def __init__(self, message: str = "An error occurred in plugman"):
        super().__init__(message)
        self.message = message


class PluginNotFoundError(PlugmanError):
    """Raised when a plugin is not found."""
    
    def __init__(self, plugin_name: str, version: str = None):
        if version:
            message = f"Plugin '{plugin_name}=={version}' not found"
        else:
            message = f"Plugin '{plugin_name}' not found"
        super().__init__(message)
        self.plugin_name = plugin_name
        self.version = version


class PluginAlreadyInstalledError(PlugmanError):
    """Raised when a plugin is already installed."""
    
    def __init__(self, plugin_name: str, version: str):
        message = f"Plugin '{plugin_name}=={version}' is already installed"
        super().__init__(message)
        self.plugin_name = plugin_name
        self.version = version


class DependencyResolutionError(PlugmanError):
    """Raised when dependency resolution fails."""
    
    def __init__(self, message: str):
        super().__init__(message)


class PluginLoadError(PlugmanError):
    """Raised when a plugin fails to load."""
    
    def __init__(self, plugin_name: str, reason: str):
        message = f"Failed to load plugin '{plugin_name}': {reason}"
        super().__init__(message)
        self.plugin_name = plugin_name
        self.reason = reason


class PluginValidationError(PlugmanError):
    """Raised when plugin validation fails."""
    
    def __init__(self, plugin_name: str, reason: str):
        message = f"Invalid plugin '{plugin_name}': {reason}"
        super().__init__(message)
        self.plugin_name = plugin_name
        self.reason = reason


class PluginDisabledError(PlugmanError):
    """Raised when trying to use a disabled plugin."""
    
    def __init__(self, plugin_name: str):
        message = f"Plugin '{plugin_name}' is disabled"
        super().__init__(message)
        self.plugin_name = plugin_name
