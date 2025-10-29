from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt


class SettingsTab(QWidget):
    def __init__(self, parent=None, app_controller=None):
        super().__init__(parent)
        self.app_controller = app_controller
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)

        # Header
        header_label = QLabel("Settings")
        header_label.setStyleSheet("color: #0057A8; font-size: 28px; font-weight: bold;")
        layout.addWidget(header_label)

        # Description
        desc_label = QLabel("Learn and practice various hand gestures for sign language.")
        desc_label.setStyleSheet("color: #666666; font-size: 14px;")
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)

        # Placeholder
        placeholder = QLabel("This section is under development")
        placeholder.setStyleSheet("color: #999999; font-size: 16px; font-style: italic;")
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()
        layout.addWidget(placeholder)
        layout.addStretch()