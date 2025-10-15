import sys
import importlib.util
import inspect
from pathlib import Path
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QListWidget, QStackedWidget,
                             QLabel, QMessageBox, QSplitter)
from PyQt6.QtCore import Qt
from abc import ABC, abstractmethod


# Plugin Base Class
class PluginInterface(ABC):
    """Base class that all plugins must inherit from"""

    @abstractmethod
    def get_name(self) -> str:
        """Return the plugin name"""
        pass

    @abstractmethod
    def get_widget(self) -> QWidget:
        """Return the main widget for this plugin"""
        pass

    def on_activate(self):
        """Called when plugin is activated/selected"""
        pass

    def on_deactivate(self):
        """Called when plugin is deactivated"""
        pass


# Plugin Manager
class PluginManager:
    """Manages loading and accessing plugins"""

    def __init__(self, plugin_dir: str = "plugins"):
        self.plugin_dir = Path(plugin_dir)
        self.plugins = []

    def discover_plugins(self):
        """Discover and load all plugins from the plugin directory"""
        if not self.plugin_dir.exists():
            self.plugin_dir.mkdir(parents=True, exist_ok=True)
            print(f"Created plugin directory: {self.plugin_dir}")
            return

        for file in self.plugin_dir.glob("*.py"):
            if file.name.startswith("_"):
                continue

            try:
                # Load the module
                spec = importlib.util.spec_from_file_location(file.stem, file)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                # Find all classes that inherit from PluginInterface
                for name, obj in inspect.getmembers(module, inspect.isclass):
                    if issubclass(obj, PluginInterface) and obj is not PluginInterface:
                        plugin_instance = obj()
                        self.plugins.append(plugin_instance)
                        print(f"Loaded plugin: {plugin_instance.get_name()}")

            except Exception as e:
                print(f"Error loading plugin {file.name}: {e}")

    def get_plugins(self):
        """Return list of all loaded plugins"""
        return self.plugins


# Main Application Window
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.plugin_manager = PluginManager()
        self.current_plugin = None
        self.init_ui()
        self.load_plugins()

    def init_ui(self):
        self.setWindowTitle("Modular Plugin System")
        self.setGeometry(100, 100, 900, 600)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QHBoxLayout(central_widget)

        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left panel - Plugin list
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)

        left_layout.addWidget(QLabel("<b>Available Plugins</b>"))

        self.plugin_list = QListWidget()
        self.plugin_list.currentRowChanged.connect(self.on_plugin_selected)
        left_layout.addWidget(self.plugin_list)

        reload_btn = QPushButton("Reload Plugins")
        reload_btn.clicked.connect(self.load_plugins)
        left_layout.addWidget(reload_btn)

        # Right panel - Plugin content
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        self.plugin_stack = QStackedWidget()
        right_layout.addWidget(self.plugin_stack)

        # Add default welcome widget
        welcome_widget = QWidget()
        welcome_layout = QVBoxLayout(welcome_widget)
        welcome_label = QLabel("Welcome to the Modular Plugin System\n\n"
                               "Select a plugin from the list or create new ones in the 'plugins' folder.")
        welcome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome_label.setStyleSheet("font-size: 14px; color: #666;")
        welcome_layout.addWidget(welcome_label)
        self.plugin_stack.addWidget(welcome_widget)

        # Add panels to splitter
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)

        main_layout.addWidget(splitter)

    def load_plugins(self):
        """Load or reload all plugins"""
        # Clear existing
        self.plugin_list.clear()
        while self.plugin_stack.count() > 1:
            widget = self.plugin_stack.widget(1)
            self.plugin_stack.removeWidget(widget)

        # Discover and load plugins
        self.plugin_manager.plugins = []
        self.plugin_manager.discover_plugins()

        plugins = self.plugin_manager.get_plugins()

        if not plugins:
            QMessageBox.information(self, "No Plugins",
                                    "No plugins found. Place plugin files in the 'plugins' folder.")
            return

        # Add plugins to UI
        for plugin in plugins:
            self.plugin_list.addItem(plugin.get_name())
            self.plugin_stack.addWidget(plugin.get_widget())

        # Select first plugin
        if plugins:
            self.plugin_list.setCurrentRow(0)

    def on_plugin_selected(self, index):
        """Handle plugin selection"""
        if self.current_plugin:
            self.current_plugin.on_deactivate()

        if index >= 0:
            self.plugin_stack.setCurrentIndex(index + 1)  # +1 for welcome widget
            plugins = self.plugin_manager.get_plugins()
            if index < len(plugins):
                self.current_plugin = plugins[index]
                self.current_plugin.on_activate()
        else:
            self.plugin_stack.setCurrentIndex(0)
            self.current_plugin = None


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
