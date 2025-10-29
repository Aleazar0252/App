from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QGridLayout, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QPixmap, QFont


class LearnerHomeTab(QWidget):
    # --- NEW BRAND COLORS (Aligned with logo's deep blue and cyan) ---
    BRAND_PRIMARY_BLUE = "#0C2B5B"
    BRAND_SECONDARY_BLUE = "#1C4D8F"  # Slightly lighter for contrast
    BRAND_ACCENT_CYAN = "#00C9A7"
    TEXT_COLOR_DARK = "#2C3E50"
    TEXT_COLOR_LIGHT = "#666666"

    def __init__(self, parent=None, app_controller=None):
        super().__init__(parent)
        self.app_controller = app_controller
        self.setup_ui()

    def setup_ui(self):
        """Setup the learner-specific home screen."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Create scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background: #FFFFFF;
            }
            QScrollBar:vertical {
                background: #F1F3F4;
                width: 10px;
                margin: 0px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #C1C6C8;
                border-radius: 5px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: #A8ACAE;
            }
        """)

        # Main content widget
        content_widget = QWidget()
        # small global rule to remove borders/outlines from labels inside this content area
        content_widget.setStyleSheet("QLabel { outline: none; border: none; }")

        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(40, 30, 40, 40)
        content_layout.setSpacing(35)

        # Header Section
        header_section = self.create_header_section()
        content_layout.addWidget(header_section)

        # Quick Actions Section
        quick_actions_section = self.create_quick_actions_section()
        content_layout.addWidget(quick_actions_section)

        # Learning Progress Section
        progress_section = self.create_progress_section()
        content_layout.addWidget(progress_section)

        # Recent Activity Section
        activity_section = self.create_activity_section()
        content_layout.addWidget(activity_section)

        content_layout.addStretch()

        scroll_area.setWidget(content_widget)
        main_layout.addWidget(scroll_area)

    def create_header_section(self):
        """Create the welcome header section."""
        header_frame = QFrame()
        # Use a gradient from the deep primary blue to the accent cyan
        header_frame.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {self.BRAND_PRIMARY_BLUE}, stop:1 {self.BRAND_ACCENT_CYAN});
                border-radius: 20px;
                border: none;
            }}
            QLabel {{ outline: none; border: none; }}
        """)

        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(40, 30, 40, 30)
        header_layout.setSpacing(30)

        # Text content
        text_layout = QVBoxLayout()
        text_layout.setSpacing(15)

        welcome_label = QLabel("Welcome Back!")
        welcome_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 32px;
                font-weight: 700;
            }
        """)

        subtitle_label = QLabel("Continue your sign language journey")
        subtitle_label.setStyleSheet("""
            QLabel {
                color: rgba(255,255,255,0.9);
                font-size: 18px;
            }
        """)

        # Stats
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(25)

        stats_data = [
            ("12", "Lessons"),
            ("38", "Signs"),
            ("92%", "Accuracy")
        ]

        for value, label in stats_data:
            # Use stretchable widgets within the horizontal layout
            stat_widget = self.create_stat_widget(value, label)
            stat_widget.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Fixed)
            stats_layout.addWidget(stat_widget)

        text_layout.addWidget(welcome_label)
        text_layout.addWidget(subtitle_label)
        text_layout.addLayout(stats_layout)

        # Illustration
        illustration = QLabel("👋")
        illustration.setStyleSheet("""
            QLabel {
                font-size: 80px;
                background: rgba(255,255,255,0.15);
                border-radius: 50px;
                padding: 20px;
            }
        """)
        illustration.setFixedSize(120, 120)
        illustration.setAlignment(Qt.AlignmentFlag.AlignCenter)

        header_layout.addLayout(text_layout, 1)  # Text takes most space
        header_layout.addWidget(illustration)

        return header_frame

    def create_stat_widget(self, value, label):
        """Create a statistic widget."""
        stat_frame = QFrame()
        stat_frame.setStyleSheet("""
            QFrame {
                background: rgba(255,255,255,0.2);
                border-radius: 12px;
                border: none;
            }
            QLabel { outline: none; border: none; }
        """)
        stat_frame.setMinimumHeight(70)

        stat_layout = QVBoxLayout(stat_frame)
        stat_layout.setSpacing(5)
        stat_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        value_label = QLabel(value)
        value_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 20px;
                font-weight: 700;
            }
        """)

        label_label = QLabel(label)
        label_label.setStyleSheet("""
            QLabel {
                color: rgba(255,255,255,0.9);
                font-size: 12px;
            }
        """)

        stat_layout.addWidget(value_label)
        stat_layout.addWidget(label_label)

        return stat_frame

    def create_quick_actions_section(self):
        """Create the quick actions grid."""
        section_frame = QFrame()
        section_frame.setStyleSheet("background: transparent; border: none;")

        section_layout = QVBoxLayout(section_frame)
        section_layout.setContentsMargins(0, 0, 0, 0)
        section_layout.setSpacing(20)

        # Section title
        title_label = QLabel("Quick Start")
        title_label.setStyleSheet(f"""
            QLabel {{
                color: {self.BRAND_PRIMARY_BLUE};
                font-size: 28px;
                font-weight: 700;
            }}
        """)

        # Actions grid
        grid_widget = QWidget()
        grid_layout = QGridLayout(grid_widget)
        grid_layout.setSpacing(20)
        grid_layout.setContentsMargins(0, 0, 0, 0)

        actions = [
            {
                "icon": "👐",
                "name": "Practice Signs",
                "description": "Learn basic hand gestures",
                "color": self.BRAND_PRIMARY_BLUE,
                "action": lambda: self.navigate_to_page("Hand Gestures")
            },
            {
                "icon": "📷",
                "name": "Live Detection",
                "description": "Real-time sign translation",
                "color": self.BRAND_ACCENT_CYAN,
                "action": lambda: self.navigate_to_page("Sign Language Detection")
            },
            {
                "icon": "📚",
                "name": "Learn Basics",
                "description": "Start with fundamentals",
                "color": self.BRAND_SECONDARY_BLUE,
                "action": lambda: self.show_coming_soon("Learn Basics")
            },
            {
                "icon": "🏆",
                "name": "My Progress",
                "description": "View learning statistics",
                "color": self.BRAND_ACCENT_CYAN,
                "action": lambda: self.show_coming_soon("Progress Review")
            }
        ]

        for i, action in enumerate(actions):
            row = i // 2
            col = i % 2
            action_widget = self.create_action_widget(
                action["icon"],
                action["name"],
                action["description"],
                action["color"],
                action["action"]
            )
            action_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            grid_layout.addWidget(action_widget, row, col)

        section_layout.addWidget(title_label)
        section_layout.addWidget(grid_widget)

        return section_frame

    def create_action_widget(self, icon, name, description, color, action_callback):
        """Create a quick action widget."""
        action_frame = QFrame()
        action_frame.setFocusPolicy(Qt.NoFocus)  # Prevent focus outlines

        action_frame.setStyleSheet(f"""
            QFrame {{
                background: white;
                border-radius: 16px;
                border: 1px solid #E0E0E0;
                outline: none;
            }}
            QFrame:hover {{
                background: #F8FBFF;
                border: 2px solid {color};
            }}
            QLabel {{ outline: none; border: none; }}
        """)
        action_frame.setCursor(Qt.CursorShape.PointingHandCursor)
        action_frame.setMinimumHeight(120)

        action_layout = QHBoxLayout(action_frame)
        action_layout.setContentsMargins(25, 20, 25, 20)
        action_layout.setSpacing(20)

        # Icon
        icon_label = QLabel(icon)
        icon_label.setStyleSheet(f"""
            QLabel {{
                background: {color}15;
                color: {color};
                font-size: 32px;
                border-radius: 20px;
                padding: 15px;
            }}
        """)
        icon_label.setFixedSize(70, 70)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Text content
        text_layout = QVBoxLayout()
        text_layout.setSpacing(8)

        name_label = QLabel(name)
        name_label.setStyleSheet(f"""
            QLabel {{
                color: {self.TEXT_COLOR_DARK};
                font-size: 16px;
                font-weight: 600;
            }}
        """)

        desc_label = QLabel(description)
        desc_label.setStyleSheet(f"""
            QLabel {{
                color: {self.TEXT_COLOR_LIGHT};
                font-size: 13px;
            }}
        """)
        desc_label.setWordWrap(True)

        text_layout.addWidget(name_label)
        text_layout.addWidget(desc_label)
        text_layout.addStretch()

        action_layout.addWidget(icon_label)
        action_layout.addLayout(text_layout, 1)

        # --- FINAL FIX: Clear focus after mouse press ---
        def handle_click(event):
            try:
                action_callback()
            finally:
                # always clear focus to avoid outlines
                action_frame.clearFocus()
            # call the base handler so any internal behavior isn't suppressed
            QWidget.mousePressEvent(action_frame, event)

        action_frame.mousePressEvent = handle_click

        return action_frame

    def create_progress_section(self):
        """Create learning progress section."""
        section_frame = QFrame()
        section_frame.setStyleSheet("background: transparent; border: none;")

        section_layout = QVBoxLayout(section_frame)
        section_layout.setContentsMargins(0, 0, 0, 0)
        section_layout.setSpacing(20)

        title_label = QLabel("Learning Progress")
        title_label.setStyleSheet(f"""
            QLabel {{
                color: {self.BRAND_PRIMARY_BLUE};
                font-size: 28px;
                font-weight: 700;
            }}
        """)

        progress_widget = QWidget()
        progress_layout = QHBoxLayout(progress_widget)
        progress_layout.setSpacing(20)
        progress_layout.setContentsMargins(0, 0, 0, 0)

        progress_items = [
            {
                "title": "Basic Signs",
                "progress": 85,
                "color": self.BRAND_PRIMARY_BLUE,
                "icon": "👋"
            },
            {
                "title": "Alphabet",
                "progress": 65,
                "color": self.BRAND_SECONDARY_BLUE,
                "icon": "🔤"
            },
            {
                "title": "Greetings",
                "progress": 90,
                "color": self.BRAND_ACCENT_CYAN,
                "icon": "💬"
            }
        ]

        for item in progress_items:
            progress_card = self.create_progress_card(
                item["title"],
                item["progress"],
                item["color"],
                item["icon"]
            )
            progress_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            progress_layout.addWidget(progress_card)

        progress_layout.addStretch()

        section_layout.addWidget(title_label)
        section_layout.addWidget(progress_widget)

        return section_frame

    def create_progress_card(self, title, progress, color, icon):
        """Create a progress card."""
        card_frame = QFrame()
        card_frame.setFocusPolicy(Qt.NoFocus)
        card_frame.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 16px;
                border: 1px solid #E0E0E0;
                outline: none;
            }
            QLabel { outline: none; border: none; }
        """)
        card_frame.setMinimumWidth(180)
        card_frame.setFixedHeight(140)

        card_layout = QVBoxLayout(card_frame)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(15)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(12)

        icon_label = QLabel(icon)
        icon_label.setStyleSheet("""
            QLabel {
                font-size: 24px;
            }
        """)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"""
            QLabel {{
                color: {self.TEXT_COLOR_DARK};
                font-size: 15px;
                font-weight: 600;
            }}
        """)

        header_layout.addWidget(icon_label)
        header_layout.addWidget(title_label)
        header_layout.addStretch()

        progress_bg = QFrame()
        progress_bg.setStyleSheet("""
            QFrame {
                background: #ECF0F1;
                border-radius: 8px;
                border: none;
            }
        """)
        progress_bg.setFixedHeight(12)

        progress_bar_layout = QHBoxLayout(progress_bg)
        progress_bar_layout.setContentsMargins(0, 0, 0, 0)
        progress_bar_layout.setSpacing(0)

        progress_fill = QFrame()
        progress_fill.setStyleSheet(f"""
            QFrame {{
                background: {color};
                border-radius: 8px;
                border: none;
            }}
        """)
        # Use stretch to represent percentage visually
        fill_stretch = int(progress)
        empty_stretch = 100 - fill_stretch
        progress_bar_layout.addWidget(progress_fill, fill_stretch)
        progress_bar_layout.addStretch(empty_stretch)

        progress_text = QLabel(f"{progress}% complete")
        progress_text.setStyleSheet(f"""
            QLabel {{
                color: {self.TEXT_COLOR_LIGHT};
                font-size: 12px;
            }}
        """)

        card_layout.addLayout(header_layout)
        card_layout.addWidget(progress_bg)
        card_layout.addWidget(progress_text)

        return card_frame

    def create_activity_section(self):
        """Create recent activity section."""
        section_frame = QFrame()
        section_frame.setStyleSheet("background: transparent; border: none;")

        section_layout = QVBoxLayout(section_frame)
        section_layout.setContentsMargins(0, 0, 0, 0)
        section_layout.setSpacing(10)

        header_layout = QHBoxLayout()

        title_label = QLabel("Recent Activity")
        title_label.setStyleSheet(f"""
            QLabel {{
                color: {self.BRAND_PRIMARY_BLUE};
                font-size: 28px;
                font-weight: 700;
            }}
        """)

        header_layout.addWidget(title_label)
        header_layout.addStretch()

        section_layout.addLayout(header_layout)

        activities = [
            {"icon": "✅", "action": "Completed", "details": "Basic Greetings lesson", "time": "2h ago"},
            {"icon": "👋", "action": "Practiced", "details": "15 signs with 95% accuracy", "time": "Yesterday"},
            {"icon": "🏆", "action": "Achievement", "details": "Fast Learner badge earned", "time": "2 days ago"},
            {"icon": "⭐", "action": "Learned", "details": "5 new advanced gestures", "time": "3 days ago"}
        ]

        for activity in activities:
            activity_item = self.create_activity_item(
                activity["icon"],
                activity["action"],
                activity["details"],
                activity["time"]
            )
            section_layout.addWidget(activity_item)

        return section_frame

    def create_activity_item(self, icon, action, details, time):
        """Create an activity list item."""
        item_frame = QFrame()
        item_frame.setFocusPolicy(Qt.NoFocus)
        item_frame.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 12px;
                border: 1px solid #EAEAEA;
                outline: none;
            }
            QFrame:hover {
                background: #F0F5FF;
                border: 1px solid #CCDDEE;
            }
            QLabel { outline: none; border: none; }
        """)
        item_frame.setMinimumHeight(70)

        item_layout = QHBoxLayout(item_frame)
        item_layout.setContentsMargins(20, 15, 20, 15)
        item_layout.setSpacing(15)

        # Icon
        icon_label = QLabel(icon)
        icon_label.setStyleSheet("""
            QLabel {
                font-size: 20px;
                background: #F8F9FA;
                border-radius: 10px;
                padding: 8px;
            }
        """)
        icon_label.setFixedSize(36, 36)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Content
        content_layout = QVBoxLayout()
        content_layout.setSpacing(4)

        action_label = QLabel(f"{action}: {details}")
        action_label.setStyleSheet(f"""
            QLabel {{
                color: {self.TEXT_COLOR_DARK};
                font-size: 14px;
            }}
        """)

        time_label = QLabel(time)
        time_label.setStyleSheet("""
            QLabel {
                color: #888888;
                font-size: 12px;
            }
        """)

        content_layout.addWidget(action_label)
        content_layout.addWidget(time_label)

        item_layout.addWidget(icon_label)
        item_layout.addLayout(content_layout, 1)

        def handle_click(event):
            item_frame.clearFocus()
            QWidget.mousePressEvent(item_frame, event)

        item_frame.mousePressEvent = handle_click

        return item_frame

    def navigate_to_page(self, page_name):
        """Navigate to different pages."""
        if self.app_controller and hasattr(self.app_controller, 'on_nav_clicked'):
            self.app_controller.on_nav_clicked(page_name)

    def show_coming_soon(self, feature_name):
        """Show coming soon message."""
        print(f"Coming soon: {feature_name}")
