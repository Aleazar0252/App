# app_main.py
import sys
import os
import joblib
import cv2
import subprocess
from datetime import time

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QStatusBar, QFrame,
    QStackedWidget, QProgressBar, QApplication, QSizePolicy
)
from PySide6.QtCore import Qt, QTimer, QThread, Signal, QSize
from PySide6.QtGui import QIcon, QPixmap

try:
    from utils.config import MODEL_PATH
    from tabs.home_tab import HomeTab
    from tabs.detection_tab import DetectionTab
    from tabs.training_tab import TrainingTab
    from tabs.gestures_tab import GesturesTab
    from tabs.basics_tab import BasicsTab
    from tabs.oral_tab import OralTab
    from tabs.settings_tab import SettingsTab
    from tabs.learner_home_tab import LearnerHomeTab
except ImportError:
    MODEL_PATH = "trained_model.pkl"


    class MockTab(QWidget):
        def __init__(self, parent=None, app_controller=None):
            super().__init__(parent)
            layout = QVBoxLayout(self)
            label = QLabel(self.__class__.__name__)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(label)


    HomeTab = DetectionTab = TrainingTab = GesturesTab = BasicsTab = OralTab = SettingsTab = LearnerHomeTab = MockTab


class InitWorker(QThread):
    progress_update = Signal(int, str)
    finished = Signal(list)

    def run(self):
        """Perform initialization in background (non-blocking)."""
        import time

        self.progress_update.emit(10, "Initializing TensorFlow...")
        try:
            import tensorflow as tf
            _ = tf.constant(1) + tf.constant(1)
            time.sleep(0.5)
        except ImportError:
            print("TensorFlow not available, skipping TensorFlow initialization")
        except Exception as e:
            print(f"TensorFlow initialization warning: {e}")

        steps = [
            (25, "Loading models..."),
            (45, "Detecting cameras..."),
            (65, "Initializing hand detection..."),
            (80, "Setting up UI components..."),
            (95, "Finalizing setup..."),
            (100, "Initialization complete!")
        ]

        for progress, status in steps:
            time.sleep(0.3)
            self.progress_update.emit(progress, status)

        # Use OpenCV to detect available cameras
        available_cameras = self.detect_cameras_with_opencv()
        self.finished.emit(available_cameras)

    def detect_cameras_with_opencv(self):
        """Detect available cameras using OpenCV to ensure they're actually accessible."""
        cameras = []
        max_cameras_to_check = 5

        print("🔍 Detecting cameras with OpenCV...")

        for i in range(max_cameras_to_check):
            try:
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    # Try to read a frame to confirm the camera is working
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        cameras.append(i)
                        print(f"✅ Camera {i} detected and accessible")
                    else:
                        print(f"⚠️ Camera {i} opened but cannot read frames")
                    cap.release()
                else:
                    print(f"❌ Camera {i} not accessible")
            except Exception as e:
                print(f"❌ Error checking camera {i}: {e}")

        # If no cameras found, try default camera
        if not cameras:
            print("🔄 No cameras found, trying default camera (index 0)...")
            try:
                cap = cv2.VideoCapture(0)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret:
                        cameras = [0]
                        print("✅ Default camera (0) is accessible")
                    cap.release()
            except Exception as e:
                print(f"❌ Default camera also failed: {e}")

        if not cameras:
            cameras = [0]  # Fallback to camera 0 even if not detected
            print("⚠️ No cameras detected, using camera 0 as fallback")

        print(f"📷 Final camera list: {cameras}")
        return cameras


class TertiaLearnApp(QMainWindow):
    """Main application window for TertiaLearn Sign Language Translator."""

    def __init__(self):
        super().__init__()

        # --- App State ---
        self.model = None
        self.video_thread = None
        self.training_thread = None
        self.current_mode = "NONE"
        self.current_page = "Home"
        self.active_button = None
        self.available_cameras = []  # Will be populated during initialization
        self.selected_camera = 0
        self.is_sidebar_hidden = False
        self.is_learner_mode = False
        self.sidebar_frame = None

        self.setWindowTitle("TertiaLearn - Sign Language Translator")
        self.resize(1000, 600)
        self.center_window()

        self.load_model()
        self.show_loading_screen()

        self.init_timer = QTimer()
        self.init_timer.timeout.connect(self.initialize_app)
        self.init_timer.start(200)

    def center_window(self):
        """Center the window on the screen."""
        screen_geometry = QApplication.primaryScreen().availableGeometry()
        window_geometry = self.frameGeometry()
        center_point = screen_geometry.center()
        window_geometry.moveCenter(center_point)
        self.move(window_geometry.topLeft())

    def load_model(self):
        """Load trained model if it exists."""
        if MODEL_PATH == "mock_model.joblib":
            print("⚠️ Using mock model path. Model will not be loaded.")
            self.model = None
            return

        if os.path.exists(MODEL_PATH):
            try:
                self.model = joblib.load(MODEL_PATH)
                print("✅ Model loaded successfully.")
            except Exception as e:
                print(f"⚠️ Error loading model: {e}")
                self.model = None
        else:
            print("Model file not found.")
            self.model = None

    def show_loading_screen(self):
        """Show a minimalist loading screen with background image."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Create background label
        bg_label = QLabel(central_widget)
        bg_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Load and set background image
        bg_path = "img/bg-loading.png"
        if os.path.exists(bg_path):
            bg_pixmap = QPixmap(bg_path)
            # Scale the image to fit the window while maintaining aspect ratio
            bg_pixmap = bg_pixmap.scaled(self.width(), self.height(),
                                         Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                         Qt.TransformationMode.SmoothTransformation)
            bg_label.setPixmap(bg_pixmap)
        else:
            # Fallback to gradient if image not found
            bg_label.setStyleSheet("""
                QLabel {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #0057A8, stop:1 #002A5C);
                }
            """)
            print(f"⚠️ Background image not found: {bg_path} - using gradient fallback")

        bg_label.setGeometry(0, 0, self.width(), self.height())

        # Semi-transparent overlay for better text readability
        overlay = QWidget(central_widget)
        overlay.setStyleSheet("""
            QWidget {
                background-color: rgba(0, 40, 80, 0.4);
            }
        """)
        overlay.setGeometry(0, 0, self.width(), self.height())

        # Center content
        layout.addStretch()

        center_frame = QFrame()
        center_frame.setStyleSheet("background: transparent;")
        center_layout = QVBoxLayout(center_frame)
        center_layout.setSpacing(30)
        center_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # App name
        title_label = QLabel("TertiaLearn")
        title_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 48px;
                font-weight: bold;
                font-family: Helvetica;
                background: transparent;
                text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.5);
            }
        """)
        center_layout.addWidget(title_label)

        # Subtitle
        subtitle_label = QLabel("Sign Language Translator")
        subtitle_label.setStyleSheet("""
            QLabel {
                color: rgba(255,255,255,0.9);
                font-size: 18px;
                font-family: Helvetica;
                background: transparent;
                text-shadow: 1px 1px 2px rgba(0, 0, 0, 0.5);
            }
        """)
        center_layout.addWidget(subtitle_label)

        center_layout.addSpacing(20)

        # Loading dots
        loading_dots = QLabel("● ● ●")
        loading_dots.setStyleSheet("""
            QLabel {
                color: rgba(255,255,255,0.7);
                font-size: 24px;
                font-family: Helvetica;
                background: transparent;
                text-shadow: 1px 1px 2px rgba(0, 0, 0, 0.3);
            }
        """)
        center_layout.addWidget(loading_dots)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid rgba(255,255,255,0.3);
                border-radius: 10px;
                background: rgba(255,255,255,0.1);
                height: 8px;
                min-width: 300px;
                max-width: 300px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FFFFFF, stop:1 #E6F2FF);
                border-radius: 8px;
            }
        """)
        self.progress_bar.setFixedSize(300, 8)
        self.progress_bar.setTextVisible(False)
        center_layout.addWidget(self.progress_bar)

        # Status text
        self.status_label = QLabel("Starting up...")
        self.status_label.setStyleSheet("""
            QLabel {
                color: rgba(255,255,255,0.9);
                font-size: 14px;
                font-family: Helvetica;
                background: transparent;
                text-shadow: 1px 1px 2px rgba(0, 0, 0, 0.3);
            }
        """)
        center_layout.addWidget(self.status_label)

        layout.addWidget(center_frame)
        layout.addStretch()

        # Initialize loading label reference
        self.loading_label = self.status_label

    def initialize_app(self):
        """Start background initialization."""
        self.init_timer.stop()
        self.init_worker = InitWorker()
        self.init_worker.progress_update.connect(self.on_progress_update)
        self.init_worker.finished.connect(self.on_initialization_done)
        self.init_worker.start()

    def on_progress_update(self, value, status):
        """Update progress smoothly."""
        self.progress_bar.setValue(value)
        self.status_label.setText(status)

    def on_initialization_done(self, available_cameras):
        """Transition to login screen after loading."""
        self.available_cameras = available_cameras
        self.progress_bar.setValue(100)
        self.status_label.setText(f"Found {len(available_cameras)} camera(s)")

        QTimer.singleShot(800, self.show_login_screen)

    def show_login_screen(self):
        """Show the login screen after initialization."""
        from login_form import LoginForm
        login_screen = LoginForm(self)
        self.setCentralWidget(login_screen)
        self.center_window()

    def on_login_success(self):
        """Handle successful admin login - transition to admin application."""
        print("DEBUG: on_login_success called")
        self.is_learner_mode = False

        try:
            self.setup_main_ui()
            self.setCentralWidget(self.main_content_widget)

            print("DEBUG: Ensuring window is visible and focused...")

            # First show normal to ensure window is created
            self.showNormal()

            # Then maximize after a short delay
            QTimer.singleShot(100, self.force_maximize_and_focus)

            QTimer.singleShot(500, self.update_initial_status_bar)

        except Exception as e:
            print(f"DEBUG: ERROR in on_login_success: {e}")
            import traceback
            traceback.print_exc()

    def force_maximize_and_focus(self):
        """Force the window to maximize and get focus"""
        print("DEBUG: Force maximizing and focusing window...")

        # Maximize the window
        self.showMaximized()

        # Force window activation and focus
        self.activateWindow()
        self.raise_()

        # Ensure window is brought to front
        self.setWindowState(self.windowState() | Qt.WindowActive)

        print("DEBUG: Window should now be visible and focused")

    def on_learner_login_success(self):
        """Handle successful learner login - transition to learner application."""
        self.is_learner_mode = True
        self.setup_learner_ui()  # Setup learner-specific UI
        self.showMaximized()  # Auto-maximize for learner
        self.setCentralWidget(self.main_content_widget)
        # Update status bar after window is fully shown and rendered
        QTimer.singleShot(300, self.update_initial_status_bar)

    def update_initial_status_bar(self):
        """Update status bar after the window is fully shown and maximized."""
        mode = "Learner" if self.is_learner_mode else "Admin"
        initial_message = f"Ready - TertiaLearn Sign Language Translator ({mode} Mode)"

        # Use statusBar() method instead of status_bar attribute
        self.statusBar().showMessage(initial_message)

        # Force the status bar to update immediately
        self.statusBar().repaint()
        QApplication.processEvents()

        print(f"Status bar updated: {initial_message}")

    def update_current_page_status(self):
        """Update status bar with current page information."""
        mode = "Learner" if self.is_learner_mode else "Admin"
        message = f"Switched to {self.current_page} - {mode} Mode"

        # Use statusBar() method instead of status_bar attribute
        self.statusBar().showMessage(message)

        # Force the status bar to update immediately
        self.statusBar().repaint()
        QApplication.processEvents()

        print(f"Status bar updated: {message}")

    def toggle_sidebar(self):
        """Hides or shows the sidebar frame and updates the internal state."""
        if hasattr(self, 'sidebar_frame') and self.sidebar_frame:
            if self.is_sidebar_hidden:
                # Sidebar is hidden, so show it
                self.sidebar_frame.show()
                self.is_sidebar_hidden = False
            else:
                # Sidebar is visible, so hide it
                self.sidebar_frame.hide()
                self.is_sidebar_hidden = True

        # Manually update the layout to refresh the view
        if hasattr(self, 'main_content_widget') and self.main_content_widget:
            self.main_content_widget.updateGeometry()

    def create_sidebar(self, nav_items, icon_map):
        """Create sidebar with navigation buttons."""
        sidebar_frame = QFrame()
        sidebar_frame.setStyleSheet("QFrame { background-color: #0057A8; border: none; }")
        sidebar_frame.setMinimumWidth(250)
        sidebar_frame.setMaximumWidth(300)
        sidebar_layout = QVBoxLayout(sidebar_frame)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # Logo area
        logo_frame = QFrame()
        logo_frame.setFixedHeight(140)
        logo_layout = QHBoxLayout(logo_frame)
        logo_layout.setContentsMargins(25, 25, 10, 25)

        mode_text = " (Learner Mode)" if self.is_learner_mode else " (Admin Mode)"
        logo_label = QLabel(f"TertiaLearn\nSign Language\nTranslator{mode_text}")
        logo_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 18px;
                font-weight: bold;
                line-height: 1.3;
            }
        """)
        logo_layout.addWidget(logo_label, 1)
        sidebar_layout.addWidget(logo_frame)

        # Navigation Buttons
        nav_frame = QFrame()
        nav_layout = QVBoxLayout(nav_frame)
        nav_layout.setContentsMargins(20, 25, 20, 25)
        nav_layout.setSpacing(10)

        self.nav_buttons = {}

        for name, is_active in nav_items:
            button = QPushButton(name)
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setObjectName(name.replace(" ", ""))

            # Set icon and spacing
            icon_path = icon_map.get(name)
            if os.path.exists(icon_path):
                button.setIcon(QIcon(icon_path))
                button.setIconSize(QSize(24, 24))
                button.setStyleSheet("QPushButton { text-align: left; padding-left: 10px; }")

            button.setStyleSheet("""
                QPushButton {
                    background-color: #0057A8;
                    color: white;
                    border-radius: 15px;
                    padding: 15px 20px;
                    font-weight: bold;
                    text-align: left;
                    font-size: 12px;
                    outline: none;
                }
                QPushButton:hover {
                    background-color: #003D7A;
                }
            """)

            if is_active:
                self.active_button = button
                button.setChecked(True)
                button.setStyleSheet("""
                    QPushButton {
                        background-color: #003D7A;
                        color: white;
                        border-radius: 15px;
                        padding: 15px 20px;
                        font-weight: bold;
                        text-align: left;
                        font-size: 12px;
                        outline: none;
                    }
                """)

            button.clicked.connect(lambda checked=False, page=name: self.on_nav_clicked(page))
            nav_layout.addWidget(button)
            self.nav_buttons[name] = button

        nav_layout.addStretch()

        # Logout Button
        logout_btn = QPushButton("Logout")
        logout_icon = "icons/logout.png"
        if os.path.exists(logout_icon):
            logout_btn.setIcon(QIcon(logout_icon))
            logout_btn.setIconSize(QSize(22, 22))
            logout_btn.setStyleSheet("QPushButton { text-align: left; padding-left: 10px; }")

        logout_btn.setStyleSheet("""
            QPushButton {
                background-color: #004080;
                color: white;
                border-radius: 15px;
                padding: 15px 20px;
                font-weight: bold;
                font-size: 12px;
                outline: none;
            }
            QPushButton:hover { background-color: #002D59; }
        """)
        logout_btn.clicked.connect(self.close)
        nav_layout.addWidget(logout_btn)

        sidebar_layout.addWidget(nav_frame)
        return sidebar_frame

    def setup_main_ui(self):
        """Build main app layout for ADMIN with all tabs."""
        print("DEBUG: setup_main_ui called")
        try:
            central_widget = QWidget()
            self.main_content_widget = central_widget
            print("DEBUG: Main content widget created")

            self.main_layout = QHBoxLayout(central_widget)
            self.main_layout.setContentsMargins(0, 0, 0, 0)
            self.main_layout.setSpacing(0)
            print("DEBUG: Main layout created")

            # Admin navigation items - INCLUDES Training tab
            admin_nav_items = [
                ("Home", True),
                ("Sign Language Detection", False),
                ("Hand Gestures", False),
                ("Training", False),  # This tab is only for admin
                ("Settings", False),
            ]

            admin_icon_map = {
                "Home": "icons/home.png",
                "Sign Language Detection": "icons/detection.png",
                "Hand Gestures": "icons/hand.png",
                "Training": "icons/training.png",  # Admin only
                "Settings": "icons/settings.png",
            }

            # Create sidebar for admin
            print("DEBUG: Creating sidebar...")
            self.sidebar_frame = self.create_sidebar(admin_nav_items, admin_icon_map)
            self.main_layout.addWidget(self.sidebar_frame)
            print("DEBUG: Sidebar created and added")

            # Content Area
            self.content_area = QStackedWidget()
            self.content_area.setStyleSheet("background-color: white;")
            print("DEBUG: Content area created")

            # Admin tab instances - INCLUDES TrainingTab
            print("DEBUG: Importing admin tabs...")
            try:
                from tabs.home_tab import HomeTab
                from tabs.detection_tab import DetectionTab
                from tabs.gestures_tab import GesturesTab
                from tabs.training_tab import TrainingTab  # Admin only
                from tabs.settings_tab import SettingsTab

                # Pass available_cameras to each tab that needs it
                self.tab_instances = {
                    "Home": HomeTab(parent=self.content_area, app_controller=self),
                    "Sign Language Detection": DetectionTab(
                        parent=self.content_area,
                        app_controller=self,
                        available_cameras=self.available_cameras  # Pass cameras here
                    ),
                    "Hand Gestures": GesturesTab(parent=self.content_area, app_controller=self),
                    "Training": TrainingTab(
                        parent=self.content_area,
                        app_controller=self,
                        available_cameras=self.available_cameras  # Pass cameras here
                    ),
                    "Settings": SettingsTab(parent=self.content_area, app_controller=self),
                }
                print("DEBUG: All admin tabs imported successfully")
            except ImportError as e:
                print(f"DEBUG: Admin tab import error: {e}")
                # Fallback to mock tabs
                from tabs.home_tab import HomeTab
                self.tab_instances = {
                    "Home": HomeTab(parent=self.content_area, app_controller=self),
                    "Sign Language Detection": HomeTab(parent=self.content_area, app_controller=self),
                    "Hand Gestures": HomeTab(parent=self.content_area, app_controller=self),
                    "Training": HomeTab(parent=self.content_area, app_controller=self),
                    "Settings": HomeTab(parent=self.content_area, app_controller=self),
                }
                print("DEBUG: Using fallback tabs")
            except TypeError as e:
                print(f"DEBUG: Tab constructor error: {e}")
                # Fallback without passing cameras if constructor doesn't accept the parameter
                from tabs.home_tab import HomeTab
                from tabs.detection_tab import DetectionTab
                from tabs.gestures_tab import GesturesTab
                from tabs.training_tab import TrainingTab
                from tabs.settings_tab import SettingsTab

                self.tab_instances = {
                    "Home": HomeTab(parent=self.content_area, app_controller=self),
                    "Sign Language Detection": DetectionTab(parent=self.content_area, app_controller=self),
                    "Hand Gestures": GesturesTab(parent=self.content_area, app_controller=self),
                    "Training": TrainingTab(parent=self.content_area, app_controller=self),
                    "Settings": SettingsTab(parent=self.content_area, app_controller=self),
                }
                print("DEBUG: Using fallback without camera parameter")

            for name, tab in self.tab_instances.items():
                tab.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
                self.content_area.addWidget(tab)
                print(f"DEBUG: Added tab: {name}")

            self.main_layout.addWidget(self.content_area, 1)
            print("DEBUG: Content area added to main layout")

            # Status Bar - Use the method, not the attribute
            status_bar = self.statusBar()
            status_bar.setStyleSheet("color: #666; background-color: #F8F9FA; font-size: 12px;")
            print("DEBUG: Status bar created and set")

            # Set initial message
            mode = "Learner" if self.is_learner_mode else "Admin"
            status_bar.showMessage(f"Loading {mode} interface...")
            print("DEBUG: Initial status bar message set")

            # Update window title for admin mode
            self.setWindowTitle("TertiaLearn - Sign Language Translator (Admin Mode)")
            print("DEBUG: Window title set")

            print("DEBUG: setup_main_ui completed successfully")

        except Exception as e:
            print(f"DEBUG: ERROR in setup_main_ui: {e}")
            import traceback
            traceback.print_exc()

    def setup_learner_ui(self):
        """Build main app layout for LEARNER with limited tabs (NO Training)."""
        central_widget = QWidget()
        self.main_content_widget = central_widget

        self.main_layout = QHBoxLayout(central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # Learner navigation items - NO Training tab
        learner_nav_items = [
            ("Home", True),
            ("Sign Language Detection", False),
            ("Hand Gestures", False),
            ("Settings", False),
        ]

        learner_icon_map = {
            "Home": "icons/home.png",
            "Sign Language Detection": "icons/detection.png",
            "Hand Gestures": "icons/hand.png",
            "Settings": "icons/settings.png",
        }

        # Create sidebar for learner
        self.sidebar_frame = self.create_sidebar(learner_nav_items, learner_icon_map)
        self.main_layout.addWidget(self.sidebar_frame)

        # Content Area
        self.content_area = QStackedWidget()
        self.content_area.setStyleSheet("background-color: white;")

        # Learner tab instances - NO TrainingTab
        try:
            from tabs.learner_home_tab import LearnerHomeTab
            from tabs.detection_tab import DetectionTab
            from tabs.gestures_tab import GesturesTab
            from tabs.settings_tab import SettingsTab

            self.tab_instances = {
                "Home": LearnerHomeTab(parent=self.content_area, app_controller=self),
                "Sign Language Detection": DetectionTab(
                    parent=self.content_area,
                    app_controller=self,
                    available_cameras=self.available_cameras  # Pass cameras here
                ),
                "Hand Gestures": GesturesTab(parent=self.content_area, app_controller=self),
                "Settings": SettingsTab(parent=self.content_area, app_controller=self),
            }
        except (ImportError, TypeError):
            # Fallback to regular tabs if learner tabs don't exist or constructor error
            from tabs.home_tab import HomeTab
            from tabs.detection_tab import DetectionTab
            from tabs.gestures_tab import GesturesTab
            from tabs.settings_tab import SettingsTab

            self.tab_instances = {
                "Home": HomeTab(parent=self.content_area, app_controller=self),
                "Sign Language Detection": DetectionTab(parent=self.content_area, app_controller=self),
                "Hand Gestures": GesturesTab(parent=self.content_area, app_controller=self),
                "Settings": SettingsTab(parent=self.content_area, app_controller=self),
            }

        for name, tab in self.tab_instances.items():
            tab.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            self.content_area.addWidget(tab)

        self.main_layout.addWidget(self.content_area, 1)

        # Status Bar - Use the method
        status_bar = self.statusBar()
        status_bar.setStyleSheet("color: #666; background-color: #F8F9FA; font-size: 12px;")
        # Set initial message that will be shown immediately
        mode = "Learner" if self.is_learner_mode else "Admin"
        status_bar.showMessage(f"Loading {mode} interface...")

        # Update window title for learner mode
        self.setWindowTitle("TertiaLearn - Sign Language Translator (Learner Mode)")

    def on_nav_clicked(self, name):
        if self.active_button:
            self.active_button.setChecked(False)
            self.active_button.setStyleSheet("""
                QPushButton {
                    background-color: #0057A8;
                    color: white;
                    border-radius: 15px;
                    padding: 15px 18px;
                    font-weight: bold;
                    text-align: left; 
                    font-size: 14px;
                    outline: none;
                }
                QPushButton:hover { background-color: #003D7A; }
            """)

        self.active_button = self.nav_buttons[name]
        self.active_button.setChecked(True)
        self.active_button.setStyleSheet("""
            QPushButton {
                background-color: #003D7A;
                color: white;
                border-radius: 15px;
                padding: 15px 18px;
                font-weight: bold;
                text-align: left;
                font-size: 14px;
                outline: none;
            }
        """)

        self.content_area.setCurrentWidget(self.tab_instances[name])
        self.current_page = name

    def closeEvent(self, event):
        """Ensure clean exit."""
        if hasattr(self, 'video_thread') and self.video_thread:
            self.video_thread = None
        if hasattr(self, 'training_thread') and self.training_thread:
            self.training_thread = None
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TertiaLearnApp()
    sys.exit(app.exec())