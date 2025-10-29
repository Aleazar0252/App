from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame, QHBoxLayout, QSpacerItem, QSizePolicy
from PySide6.QtCore import Qt


class HomeTab(QWidget):
    def __init__(self, parent=None, app_controller=None):
        super().__init__(parent)
        self.app_controller = app_controller
        self.setup_ui()
        self.setStyleSheet("background-color: white;")

    def setup_ui(self):
        # Outer layout (centers content)
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)
        outer_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Inner frame (content area)
        content_frame = QFrame()
        content_layout = QVBoxLayout(content_frame)
        content_layout.setContentsMargins(60, 40, 60, 40)
        content_layout.setSpacing(30)
        content_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # --- Title ---
        welcome_label = QLabel("Welcome to TertiaLearn Sign Language Translator")
        welcome_label.setStyleSheet("""
            QLabel {
                color: #0057A8;
                font-size: 32px;
                font-weight: bold;
            }
        """)
        welcome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome_label.setWordWrap(True)
        content_layout.addWidget(welcome_label, 0, Qt.AlignmentFlag.AlignCenter)

        # --- Description ---
        desc_label = QLabel(
            "TertiaLearn is an innovative platform that helps you learn English Sign Language "
            "using advanced machine learning technology. Our system can recognize hand gestures "
            "in real-time and provide interactive learning experiences."
        )
        desc_label.setStyleSheet("color: #666666; font-size: 16px; line-height: 1.6;")
        desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_label.setWordWrap(True)
        content_layout.addWidget(desc_label, 0, Qt.AlignmentFlag.AlignCenter)

        # --- Features grid ---
        features_frame = QFrame()
        features_layout = QHBoxLayout(features_frame)
        features_layout.setSpacing(25)
        features_layout.setContentsMargins(0, 20, 0, 0)
        features_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        features = [
            ("Real-time Detection", "Uses camera to detect hand signs instantly"),
            ("Machine Learning", "Powered by advanced AI algorithms"),
            ("Interactive Learning", "Practice with immediate feedback"),
            ("Comprehensive Lessons", "From basics to advanced gestures")
        ]

        for title, desc in features:
            feature_widget = QFrame()
            feature_widget.setStyleSheet("""
                QFrame {
                    background-color: #F8F9FA;
                    border: 1px solid #E0E0E0;
                    border-radius: 10px;
                }
            """)
            feature_widget.setFixedSize(210, 130)
            feature_layout = QVBoxLayout(feature_widget)
            feature_layout.setContentsMargins(15, 15, 15, 15)
            feature_layout.setSpacing(10)
            feature_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            title_label = QLabel(title)
            title_label.setStyleSheet("color: #0057A8; font-size: 14px; font-weight: bold;")
            title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            desc_label = QLabel(desc)
            desc_label.setStyleSheet("color: #666666; font-size: 12px; line-height: 1.4;")
            desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            desc_label.setWordWrap(True)

            feature_layout.addWidget(title_label)
            feature_layout.addWidget(desc_label)
            features_layout.addWidget(feature_widget)

        content_layout.addWidget(features_frame, 0, Qt.AlignmentFlag.AlignCenter)

        # Add stretch so content stays centered even when resized
        outer_layout.addStretch()
        outer_layout.addWidget(content_frame, 0, Qt.AlignmentFlag.AlignCenter)
        outer_layout.addStretch()
