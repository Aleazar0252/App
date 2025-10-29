import sys
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont, Qt
from app_main import TertiaLearnApp

# Add this after your imports in the main file
import platform

if platform.system() == "Darwin":
    # Use system fonts on macOS
    os.environ["QT_FONT_DPI"] = "72"

def setup_platform_specific_settings():
    """Configure platform-specific settings."""
    if sys.platform == "darwin":  # macOS
        # macOS-specific settings
        font_size = 13
        os.environ["QT_MAC_WANTS_LAYER"] = "1"  # Better rendering on macOS
    elif sys.platform == "win32":  # Windows
        # Windows-specific settings
        font_size = 10
    else:  # Linux and other platforms
        font_size = 10

    return font_size


if __name__ == "__main__":
    # Set platform-specific font size
    font_size = setup_platform_specific_settings()

    app = QApplication(sys.argv)

    # Set application-wide font
    app.setFont(QFont("Helvetica", font_size))

    # Platform-specific application properties
    if sys.platform == "darwin":
        # macOS specific settings
        app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    window = TertiaLearnApp()
    window.show()

    sys.exit(app.exec())