"""Sample Plugin for Plugman

This is a sample plugin demonstrating how to create plugins for plugman.
"""


class Plugin:
    """Sample plugin class.
    
    The plugin must expose a Plugin class, or provide initialize/setup function.
    """
    
    def __init__(self, context=None):
        """Initialize the plugin.
        
        Args:
            context: PluginContext instance providing plugin utilities
        """
        self.context = context
        self.logger = None
        
        if context:
            self.logger = context.logger
            self.logger.info("Sample plugin initialized")
    
    def load(self):
        """Called when the plugin is loaded/enabled."""
        if self.logger:
            self.logger.info("Sample plugin loaded")
        print("Sample plugin is now active!")
    
    def unload(self):
        """Called when the plugin is unloaded/disabled."""
        if self.logger:
            self.logger.info("Sample plugin unloaded")
        print("Sample plugin is now inactive.")
    
    def get_commands(self):
        """Return command extensions for CLI.
        
        Returns:
            Dict mapping command names to handler functions
        """
        return {
            "sample-hello": self.handle_hello,
            "sample-info": self.handle_info,
        }
    
    def handle_hello(self, args):
        """Handle the sample-hello command."""
        print("Hello from sample plugin!")
        print("This is a custom command provided by the plugin.")
        return 0
    
    def handle_info(self, args):
        """Handle the sample-info command."""
        print("Sample Plugin Information:")
        print("  Name: sample-plugin")
        print("  Version: 1.0.0")
        print("  Description: A sample plugin")
        
        if self.context:
            data_path = self.context.get_data_path()
            print(f"  Data path: {data_path}")
        
        return 0


# Alternative: You can also use a function-based approach

def initialize(context=None):
    """Alternative initialization function.
    
    If no Plugin class is found, plugman will look for initialize() or setup().
    """
    return Plugin(context)
