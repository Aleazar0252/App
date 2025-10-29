# tabs/learner_home_tab.py
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt


class LearnerHomeTab(QWidget):
    def __init__(self, parent=None, app_controller=None):
        super().__init__(parent)
        self.app_controller = app_controller
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)

        # Welcome header
        welcome_frame = QFrame()
        welcome_frame.setStyleSheet("background-color: #E6F2FF; border-radius: 15px; padding: 20px;")
        welcome_layout = QVBoxLayout(welcome_frame)

        welcome_label = QLabel("Welcome to TertiaLearn - Learner Mode")
        welcome_label.setStyleSheet("color: #0057A8; font-size: 28px; font-weight: bold;")
        welcome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome_layout.addWidget(welcome_label)

        subtitle_label = QLabel("Learn Sign Language with Interactive Tools")
        subtitle_label.setStyleSheet("color: #666666; font-size: 18px;")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome_layout.addWidget(subtitle_label)

        layout.addWidget(welcome_frame)
        layout.addSpacing(30)

        # Features available to learners
        features_label = QLabel(
            "Available Features:\n\n"
            "• Sign Language Detection - Real-time hand gesture recognition\n"
            "• Hand Gestures Library - Learn various sign language gestures\n"
            "• Settings - Customize your learning experience\n\n"
            "Note: Model training features are available only to administrators."
        )
        features_label.setStyleSheet("color: #333333; font-size: 16px; line-height: 1.5;")
        features_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(features_label)

        layout.addStretch()