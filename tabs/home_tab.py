from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QFrame, QHBoxLayout,
    QScrollArea, QSizePolicy, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor, QPalette


class HomeTab(QWidget):
    def __init__(self, parent=None, app_controller=None):
        super().__init__(parent)
        self.app_controller = app_controller
        self.setup_ui()

    def setup_ui(self):
        # ===== Scrollable container =====
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setStyleSheet("QScrollArea { border: none; background: #F9FAFB; }")

        # Main content widget inside scroll area
        content = QWidget()
        scroll_area.setWidget(content)

        main_layout = QVBoxLayout(content)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(25)

        # ===== PAGE BACKGROUND =====
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(QPalette.Window, QColor("#F9FAFB"))
        self.setPalette(palette)

        # ===== HEADER =====
        header_label = QLabel("🏠 Welcome to TertiaLearn")
        header_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_label.setFont(QFont("Segoe UI", 26, QFont.Bold))
        header_label.setStyleSheet("""
            QLabel {
                background-color: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #E3F2FD, stop:1 #BBDEFB
                );
                color: #0057A8;
                border-radius: 15px;
                padding: 20px;
            }
        """)
        main_layout.addWidget(header_label)

        # ===== STATUS TITLE =====
        status_title = QLabel("📊 System Status")
        status_title.setFont(QFont("Segoe UI Semibold", 18))
        status_title.setStyleSheet("color: #0057A8; padding-left: 5px;")
        main_layout.addWidget(status_title)

        # ===== STATUS CARDS =====
        status_layout = QHBoxLayout()
        status_layout.setSpacing(20)

        status_cards = [
            ("✅", "System Ready", "#C8F7DC", "#00C9A7"),  # light mint
            ("📷", "Camera Active", "#D6EFFF", "#0077C8"),  # light sky blue
            ("🧠", "AI Loaded", "#E3E8FF", "#0057A8"),      # light indigo
            ("⚡", "Optimal", "#D6F4FF", "#0097E6")          # bright cyan
        ]

        for icon, text, bg_color, accent_color in status_cards:
            card = self.create_status_card(icon, text, bg_color, accent_color)
            status_layout.addWidget(card)

        main_layout.addLayout(status_layout)

        # ===== INFORMATION SECTION =====
        info_title = QLabel("ℹ️ Overview")
        info_title.setFont(QFont("Segoe UI Semibold", 18))
        info_title.setStyleSheet("color: #0057A8; padding-top: 20px;")
        main_layout.addWidget(info_title)

        info_card = QFrame()
        info_card.setStyleSheet("""
            QFrame {
                background: #FFFFFF;
                border-radius: 15px;
                padding: 20px;
            }
        """)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setXOffset(0)
        shadow.setYOffset(4)
        shadow.setColor(QColor(0, 0, 0, 40))
        info_card.setGraphicsEffect(shadow)

        info_layout = QVBoxLayout(info_card)
        info_text = QLabel(
            "Welcome to your dashboard! Here, you can monitor the system’s current status, "
            "check AI performance, and ensure all modules are running smoothly. "
            "Use the sidebar to navigate through other sections."
        )
        info_text.setWordWrap(True)
        info_text.setStyleSheet("color: #333; font-size: 14px; font-family: 'Segoe UI';")
        info_layout.addWidget(info_text)

        main_layout.addWidget(info_card)

        # ===== FINAL LAYOUT =====
        outer_layout = QVBoxLayout(self)
        outer_layout.addWidget(scroll_area)

    # ---------------------------
    # Create card widget
    # ---------------------------
    def create_status_card(self, icon, text, bg_color, accent_color):
        card = QFrame()
        card.setFixedHeight(100)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {bg_color};
                border-radius: 15px;
                transition: background-color 0.3s ease;
            }}
            QFrame:hover {{
                background-color: #FFFFFF;
            }}
        """)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(25)
        shadow.setXOffset(0)
        shadow.setYOffset(5)
        shadow.setColor(QColor(0, 0, 0, 40))
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon_label = QLabel(icon)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setStyleSheet(f"font-size: 30px; color: {accent_color};")

        text_label = QLabel(text)
        text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text_label.setStyleSheet("""
            color: #222;
            font-family: 'Segoe UI Semibold';
            font-size: 14px;
        """)

        layout.addWidget(icon_label)
        layout.addWidget(text_label)
        return card
