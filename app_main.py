# app_main.py
import sys
import os
import joblib
import cv2
import subprocess
from datetime import time
from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QStatusBar, QFrame,
    QStackedWidget, QProgressBar, QApplication, QSizePolicy,
    QLineEdit, QMessageBox
)
from PySide6.QtCore import Qt, QTimer, QThread, Signal, QSize
from PySide6.QtGui import QIcon, QPixmap, QFont, QFontDatabase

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


def get_platform_specific_paths():
    """Get platform-specific file paths."""
    platform = sys.platform

    if platform == "darwin":
        # macOS paths
        config_dir = Path.home() / "Library" / "Application Support" / "TertiaLearn"
        cache_dir = Path.home() / "Library" / "Caches" / "TertiaLearn"
    elif platform == "win32":
        # Windows paths
        appdata = os.getenv('APPDATA')
        config_dir = Path(appdata) / "TertiaLearn"
        cache_dir = Path(appdata) / "TertiaLearn" / "Cache"
    else:
        # Linux paths
        config_dir = Path.home() / ".config" / "TertiaLearn"
        cache_dir = Path.home() / ".cache" / "TertiaLearn"

    # Create directories if they don't exist
    config_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    return {
        'config_dir': config_dir,
        'cache_dir': cache_dir,
        'model_path': config_dir / "trained_model.pkl"
    }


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
            time.sleep(1)  # Increased from 0.5 to 1 second
        except ImportError:
            print("TensorFlow not available, skipping TensorFlow initialization")
            time.sleep(0.5)  # Still wait even if TensorFlow fails
        except Exception as e:
            print(f"TensorFlow initialization warning: {e}")
            time.sleep(0.5)

        steps = [
            (25, "Loading models..."),
            (45, "Detecting cameras..."),
            (65, "Initializing hand detection..."),
            (80, "Setting up UI components..."),
            (95, "Finalizing setup..."),
            (100, "Initialization complete!")
        ]

        for progress, status in steps:
            time.sleep(0.8)  # Increased from 0.3 to 0.8 seconds for smoother progression
            self.progress_update.emit(progress, status)

        # Use OpenCV to detect available cameras
        available_cameras = self.detect_cameras_with_opencv()
        self.finished.emit(available_cameras)

    def detect_cameras_with_opencv(self):
        """Detect all valid and available cameras across platforms using OpenCV."""
        import cv2
        import sys

        cameras = []
        current_platform = sys.platform

        print(f"🔍 Scanning for available cameras on {current_platform}...")
        print(f"OpenCV version: {cv2.__version__}")

        # Simple camera detection without log level manipulation
        max_indices = 3  # Reduced for all platforms

        for i in range(max_indices):
            cap = None
            try:
                # Try to open camera
                cap = cv2.VideoCapture(i)

                if cap.isOpened():
                    # Try to read a frame
                    ret, frame = cap.read()
                    if ret and frame is not None and frame.size > 0:
                        cameras.append(i)
                        print(f"✅ Camera {i} detected and working")
                    else:
                        print(f"⚠️ Camera {i} opened but cannot read frames")

                    # Release camera
                    cap.release()
                else:
                    print(f"❌ Camera {i} not accessible")

            except Exception as e:
                # Only show non-common errors
                error_str = str(e)
                if "out device of bound" not in error_str and "failed to properly initialize" not in error_str:
                    print(f"⚠️ Error testing camera {i}: {e}")

                # Ensure camera is released
                if cap is not None:
                    try:
                        cap.release()
                    except:
                        pass

        # Final fallback
        if not cameras:
            print("❌ No cameras detected")
            cameras = [0]
            print("⚠️ Using camera 0 as fallback")

        print(f"📷 Final available cameras: {cameras}")
        return cameras


# 🔑 REVISED LOGIN FORM CLASS: 40/60 split, Form Left, Logo Right 🔑
class LoginForm(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.app_controller = parent
        self.setWindowTitle("Login - TertiaLearn")

        self.setStyleSheet("background-color: white;")

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- LEFT PANEL: Login Form (40% width, stretch factor 4) ---
        form_panel = QFrame()
        form_panel.setStyleSheet("background-color: white;")

        login_layout = QVBoxLayout(form_panel)
        login_layout.setContentsMargins(50, 0, 50, 0)
        login_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Create a container for the form content to center it properly
        form_container = QFrame()
        form_container.setStyleSheet("background-color: transparent;")
        form_container_layout = QVBoxLayout(form_container)
        form_container_layout.setContentsMargins(0, 0, 0, 0)
        form_container_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Logo above the form
        logo_label = QLabel()
        try:
            logo_pixmap = QPixmap("img/logo-app.png").scaled(
                80, 80,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            logo_label.setPixmap(logo_pixmap)
        except:
            logo_label.setText("TL")
            logo_label.setStyleSheet("color: #0057A8; font-size: 40px; font-weight: bold;")
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_label.setStyleSheet("margin-bottom: 20px;")
        form_container_layout.addWidget(logo_label)

        # Form Title
        form_title_label = QLabel("Welcome Back")
        form_title_label.setFont(QFont("Segoe UI", 24, QFont.Bold))
        form_title_label.setStyleSheet("color: #333333; margin-bottom: 5px;")
        form_title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form_container_layout.addWidget(form_title_label)

        form_subtitle_label = QLabel("Sign in to your account.")
        form_subtitle_label.setFont(QFont("Segoe UI", 11))
        form_subtitle_label.setStyleSheet("color: #666666; margin-bottom: 40px;")
        form_subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form_container_layout.addWidget(form_subtitle_label)

        # Input Fields with Icons
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        self.username_input.setMinimumHeight(50)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMinimumHeight(50)

        input_style = """
            QLineEdit {
                border: 1px solid #CCCCCC;
                border-radius: 8px;
                padding: 10px 10px 10px 45px;
                font-size: 14px;
                background-color: #F8F9FA;
            }
            QLineEdit:focus {
                border: 2px solid #00C9A7;
                background-color: white;
            }
        """
        self.username_input.setStyleSheet(input_style)
        self.password_input.setStyleSheet(input_style)

        # Add icons to input fields
        self.setup_input_icons()

        form_container_layout.addWidget(self.username_input)
        form_container_layout.addSpacing(15)
        form_container_layout.addWidget(self.password_input)
        form_container_layout.addSpacing(30)

        # Login Button (Admin) - Updated to match learner button style
        login_btn = QPushButton("Login")
        login_btn.setMinimumHeight(50)
        login_btn.setStyleSheet("""
            QPushButton {
                background-color: #0057A8;
                color: white;
                border-radius: 10px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #003D7A;
            }
            QPushButton:pressed {
                background-color: #002D59;
            }
        """)
        login_btn.clicked.connect(self.check_admin_login)
        form_container_layout.addWidget(login_btn)

        # Forgot password link - MOVED BELOW LOGIN BUTTON
        forgot_password_layout = QHBoxLayout()
        forgot_password_layout.setContentsMargins(0, 10, 0, 0)
        forgot_password_layout.addStretch()

        forgot_password_label = QLabel("Forgot password? <b>Contact developer</b>")
        forgot_password_label.setStyleSheet("""
            QLabel {
                color: #666666;
                font-size: 12px;
                text-decoration: none;
            }
        """)
        forgot_password_label.setCursor(Qt.CursorShape.PointingHandCursor)
        forgot_password_label.mousePressEvent = self.show_developer_contact

        forgot_password_layout.addWidget(forgot_password_label)
        forgot_password_layout.addStretch()
        form_container_layout.addLayout(forgot_password_layout)
        form_container_layout.addSpacing(10)

        # Learner Button - Updated to match login button exactly
        learner_btn = QPushButton("Continue as Learner")
        learner_btn.setMinimumHeight(50)
        learner_btn.setStyleSheet("""
            QPushButton {
                background-color: #00C9A7;
                color: white;
                border-radius: 10px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #00A382;
            }
            QPushButton:pressed {
                background-color: #008A6B;
            }
        """)
        learner_btn.clicked.connect(self.check_learner_login)
        form_container_layout.addWidget(learner_btn)

        login_layout.addWidget(form_container)
        main_layout.addWidget(form_panel, 4)

        # --- RIGHT PANEL: Background Image Only ---
        self.branding_panel = QLabel()  # Use QLabel instead of QFrame for better image support
        self.setup_background_image()

        main_layout.addWidget(self.branding_panel, 6)

    def show_developer_contact(self, event):
        """Show developer contact information when forgot password is clicked"""
        contact_info = """
        <h3>Forgot Password?</h3>
        <p>Please contact the developer for assistance:</p>
        <p><b>Email:</b> developer@tertialearn.com</p>
        <p><b>Support:</b> support@tertialearn.com</p>
        <p><b>Phone:</b> +1 (555) 123-4567</p>
        <br>
        <p><i>Default admin credentials:</i><br>
        <b>Username:</b> admin<br>
        <b>Password:</b> admin</p>
        """

        msg = QMessageBox(self)
        msg.setWindowTitle("Contact Developer")
        msg.setTextFormat(Qt.TextFormat.RichText)
        msg.setText(contact_info)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()

    def setup_input_icons(self):
        """Setup icons for username and password fields with proper positioning"""
        try:
            # Create icon labels
            username_icon = QLabel(self.username_input)
            password_icon = QLabel(self.password_input)

            # Set icon sizes
            icon_size = QSize(20, 20)

            # Try to load actual icons, fallback to text symbols
            user_icon_path = "icons/user.png"
            password_icon_path = "icons/lock.png"

            if os.path.exists(user_icon_path):
                user_pixmap = QPixmap(user_icon_path).scaled(icon_size, Qt.AspectRatioMode.KeepAspectRatio,
                                                             Qt.TransformationMode.SmoothTransformation)
                username_icon.setPixmap(user_pixmap)
            else:
                username_icon.setText("👤")
                username_icon.setStyleSheet("color: #666666; font-size: 14px;")

            if os.path.exists(password_icon_path):
                password_pixmap = QPixmap(password_icon_path).scaled(icon_size, Qt.AspectRatioMode.KeepAspectRatio,
                                                                     Qt.TransformationMode.SmoothTransformation)
                password_icon.setPixmap(password_pixmap)
            else:
                password_icon.setText("🔒")
                password_icon.setStyleSheet("color: #666666; font-size: 14px;")

            # Position icons
            username_icon.move(15, 15)
            password_icon.move(15, 15)

            # Set fixed size for icons
            username_icon.setFixedSize(icon_size)
            password_icon.setFixedSize(icon_size)

            # Ensure icons stay on top
            username_icon.raise_()
            password_icon.raise_()

        except Exception as e:
            print(f"⚠️ Could not setup input icons: {e}")

    def setup_background_image(self):
        """Setup background image with proper aspect ratio preservation (no horizontal stretching)"""
        bg_image_path = "img/login-bg-2.jpg"

        # Debug: Check if file exists and is readable
        print(f"🖼️ Looking for background image at: {bg_image_path}")
        print(f"📁 Current working directory: {os.getcwd()}")
        print(f"📁 Absolute path: {os.path.abspath(bg_image_path)}")

        if os.path.exists(bg_image_path):
            print("✅ Background image file exists!")
            try:
                # Load the pixmap
                pixmap = QPixmap(bg_image_path)
                if pixmap.isNull():
                    print("❌ QPixmap failed to load the image")
                    self.use_fallback_gradient()
                    return

                print(f"✅ Image loaded successfully: {pixmap.width()}x{pixmap.height()}")

                # Set the pixmap to the QLabel WITHOUT scaling contents
                self.branding_panel.setPixmap(pixmap)
                self.branding_panel.setScaledContents(False)  # CRITICAL: Disable scaling to prevent stretching
                self.branding_panel.setAlignment(Qt.AlignmentFlag.AlignCenter)

                # Set size policy to allow natural size
                self.branding_panel.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)

                # Set a minimum size to ensure visibility while preserving aspect ratio
                self.branding_panel.setMinimumSize(400, 300)

                # Connect resize event to handle image scaling properly
                self.branding_panel.resizeEvent = self.handle_background_resize

            except Exception as e:
                print(f"❌ Error loading image: {e}")
                self.use_fallback_gradient()
        else:
            print("❌ Background image file not found!")
            self.use_fallback_gradient()

    def handle_background_resize(self, event):
        """Handle resize events to scale image while maintaining aspect ratio"""
        try:
            if hasattr(self.branding_panel, 'pixmap') and self.branding_panel.pixmap():
                pixmap = self.branding_panel.pixmap()
                if not pixmap.isNull():
                    # Scale the pixmap to fit the height while maintaining aspect ratio
                    scaled_pixmap = pixmap.scaledToHeight(
                        self.branding_panel.height(),
                        Qt.TransformationMode.SmoothTransformation
                    )
                    self.branding_panel.setPixmap(scaled_pixmap)
        except Exception as e:
            print(f"⚠️ Error handling background resize: {e}")

        # Call the original resize event
        QLabel.resizeEvent(self.branding_panel, event)

    def use_fallback_gradient(self):
        """Use gradient fallback when image fails to load"""
        print("🔄 Using gradient fallback background")
        self.branding_panel.setStyleSheet("""
            QLabel {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0057A8, stop:1 #00C9A7);
                border: none;
            }
        """)
        # Add some text to indicate this is the background area
        self.branding_panel.setText("TertiaLearn\nBackground Image")
        self.branding_panel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.branding_panel.setStyleSheet(self.branding_panel.styleSheet() + """
            QLabel {
                color: white;
                font-size: 24px;
                font-weight: bold;
                font-family: 'Segoe UI';
            }
        """)

    def check_admin_login(self):
        username = self.username_input.text()
        password = self.password_input.text()

        if username == "admin" and password == "admin":
            self.app_controller.on_login_success()
        else:
            QMessageBox.warning(self, "Login Failed", "Invalid Admin credentials. Try 'admin'/'admin'.")

    def check_learner_login(self):
        self.app_controller.on_learner_login_success()


class TertiaLearnApp(QMainWindow):
    """Main application window for TertiaLearn Sign Language Translator."""

    BRAND_PRIMARY_BLUE = "#0057A8"
    BRAND_ACCENT_BLUE = "#00C9A7"
    BRAND_DARK_TEXT = "#333333"
    BRAND_LIGHT_GRAY = "#F0F2F5"

    def __init__(self):
        super().__init__()

        # Set a global white background and dark text for ALL QWidgets
        self.setStyleSheet("""
                    QWidget {
                        color: #333333; 
                        background-color: #FFFFFF; 
                    }
                    QLineEdit, QTextEdit, QComboBox {
                        background-color: #F8F9FA;
                        color: #333333;
                        border: 1px solid #CCCCCC;
                        padding: 5px;
                    }
                """)

        # Platform detection
        self.is_macos = sys.platform == "darwin"
        self.is_windows = sys.platform == "win32"
        self.is_linux = sys.platform.startswith("linux")

        # Initialize with platform-specific settings
        self.setup_platform_specific_behavior()

        # --- App State ---
        self.model = None
        self.video_thread = None
        self.training_thread = None
        self.current_mode = "NONE"
        self.current_page = "Home"
        self.active_button = None
        self.available_cameras = []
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

    def setup_platform_specific_behavior(self):
        """Configure platform-specific UI behavior."""
        if self.is_macos:
            if hasattr(self, 'menuBar'):
                self.menuBar().setNativeMenuBar(True)

        self.setup_window_icon()

    def setup_window_icon(self):
        """Set window icon with platform-specific approach."""
        icon_paths = [
            "img/app_icon.icns",
            "img/app_icon.ico",
            "img/app_icon.png",
        ]

        for icon_path in icon_paths:
            if os.path.exists(icon_path):
                try:
                    self.setWindowIcon(QIcon(icon_path))
                    break
                except Exception as e:
                    print(f"❌ Could not load icon {icon_path}: {e}")
        else:
            pass

    def center_window(self):
        """Center the window on the screen with platform-specific adjustments."""
        screen_geometry = QApplication.primaryScreen().availableGeometry()
        window_geometry = self.frameGeometry()
        center_point = screen_geometry.center()
        window_geometry.moveCenter(center_point)

        if self.is_macos:
            self.move(window_geometry.topLeft())
        else:
            self.move(window_geometry.topLeft())

    def load_model(self):
        """Load trained model if it exists."""
        if MODEL_PATH == "mock_model.joblib":
            self.model = None
            return

        platform_paths = get_platform_specific_paths()
        platform_model_path = platform_paths['model_path']

        if os.path.exists(platform_model_path):
            try:
                self.model = joblib.load(platform_model_path)
                return
            except Exception as e:
                pass

        if os.path.exists(MODEL_PATH):
            try:
                self.model = joblib.load(MODEL_PATH)
            except Exception as e:
                self.model = None
        else:
            self.model = None

    def show_loading_screen(self):
        """Show a modern, visually appealing loading screen with centered layout."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Background: White background for logo visibility
        bg_label = QLabel(central_widget)
        bg_label.setStyleSheet("""
            QLabel {
                background: #FFFFFF; /* Pure white background */
            }
        """)
        bg_label.setGeometry(0, 0, self.width(), self.height())

        # Main container that centers everything
        main_container = QWidget()
        main_container.setStyleSheet("background: transparent;")
        main_layout = QVBoxLayout(main_container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Top spacer to push content to vertical center
        main_layout.addStretch()

        # Centered content container
        center_container = QFrame()
        center_container.setStyleSheet("""
            QFrame {
                background: transparent;
                border: none;
            }
        """)
        center_container.setFixedWidth(600)
        center_layout = QVBoxLayout(center_container)
        center_layout.setSpacing(35)
        center_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center_layout.setContentsMargins(40, 40, 40, 40)

        # Logo section - perfectly centered
        logo_section = QWidget()
        logo_section.setStyleSheet("background: transparent;")
        logo_section.setFixedWidth(400)
        logo_layout = QVBoxLayout(logo_section)
        logo_layout.setSpacing(25)
        logo_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_layout.setContentsMargins(0, 0, 0, 0)

        # App logo - centered with better error handling
        logo_label = QLabel()
        logo_path = "img/logo-app.png"
        if os.path.exists(logo_path):
            try:
                logo_pixmap = QPixmap(logo_path)
                if not logo_pixmap.isNull():
                    logo_pixmap = logo_pixmap.scaled(
                        140, 140,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    )
                    logo_label.setPixmap(logo_pixmap)
                    print("✅ Loading screen logo loaded successfully")
                else:
                    raise Exception("Pixmap is null")
            except Exception as e:
                print(f"❌ Could not load logo: {e}")
                logo_label.setText("TL")
                logo_label.setStyleSheet("""
                    QLabel {
                        color: #0057A8;
                        font-size: 60px;
                        font-weight: bold;
                        background: transparent;
                    }
                """)
        else:
            logo_label.setText("TL")
            logo_label.setStyleSheet("""
                QLabel {
                    color: #0057A8;
                    font-size: 60px;
                    font-weight: bold;
                    background: transparent;
                }
            """)
            print(f"⚠️ Logo not found at: {logo_path}")

        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_label.setFixedSize(140, 140)
        logo_layout.addWidget(logo_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # App name - perfectly centered with blue color
        title_label = QLabel("TertiaLearn")
        title_label.setStyleSheet("""
            QLabel {
                color: #0057A8;
                font-size: 64px;
                font-weight: 800;
                font-family: system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
                background: transparent;
                letter-spacing: 1.5px;
                margin: 0px;
                padding: 0px;
            }
        """)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setFixedWidth(400)
        logo_layout.addWidget(title_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Subtitle - perfectly centered with gray color
        subtitle_label = QLabel("Sign Language Translator")
        subtitle_label.setStyleSheet("""
            QLabel {
                color: #666666;
                font-size: 20px;
                font-weight: 400;
                font-family: system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
                background: transparent;
                letter-spacing: 0.8px;
                margin: 0px;
                padding: 0px;
            }
        """)
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_label.setFixedWidth(400)
        logo_layout.addWidget(subtitle_label, alignment=Qt.AlignmentFlag.AlignCenter)

        center_layout.addWidget(logo_section, alignment=Qt.AlignmentFlag.AlignCenter)

        # Progress section - centered with blue theme
        progress_section = QWidget()
        progress_section.setStyleSheet("background: transparent;")
        progress_section.setFixedWidth(500)
        progress_layout = QVBoxLayout(progress_section)
        progress_layout.setSpacing(25)
        progress_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        progress_layout.setContentsMargins(0, 0, 0, 0)

        # Custom progress bar container with left-aligned fill
        progress_container = QWidget()
        progress_container.setFixedSize(500, 24)
        progress_container.setStyleSheet("""
            QWidget {
                background: #F8F9FA;
                border: 2px solid #E0E0E0;
                border-radius: 12px;
            }
        """)

        progress_container_layout = QHBoxLayout(progress_container)
        progress_container_layout.setContentsMargins(2, 2, 2, 2)
        progress_container_layout.setSpacing(0)
        progress_container_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)  # ← CRITICAL: Align left

        # Progress fill with perfect rounded corners - starts from left
        self.progress_fill = QLabel()
        self.progress_fill.setStyleSheet("""
            QLabel {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0057A8, stop:0.5 #0087C1, stop:1 #00C9A7);
                border-radius: 10px;
            }
        """)
        self.progress_fill.setFixedHeight(20)
        self.progress_fill.setFixedWidth(0)  # Start at 0 width - will expand from left

        progress_container_layout.addWidget(self.progress_fill)
        progress_layout.addWidget(progress_container, alignment=Qt.AlignmentFlag.AlignCenter)

        # Progress percentage label
        self.percentage_label = QLabel("0%")
        self.percentage_label.setStyleSheet("""
            QLabel {
                color: #0057A8;
                font-size: 16px;
                font-weight: 600;
                font-family: system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
                background: transparent;
                margin: 0px;
                padding: 0px;
            }
        """)
        self.percentage_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.percentage_label.setFixedWidth(500)
        progress_layout.addWidget(self.percentage_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Status text
        self.status_label = QLabel("Initializing application...")
        self.status_label.setStyleSheet("""
            QLabel {
                color: #666666;
                font-size: 14px;
                font-weight: 400;
                font-family: system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
                background: transparent;
                padding: 10px 20px;
                border-radius: 18px;
                background: rgba(0, 87, 168, 0.1);
                margin: 0px;
            }
        """)
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setFixedWidth(450)
        progress_layout.addWidget(self.status_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Loading dots
        dots_container = QWidget()
        dots_container.setStyleSheet("background: transparent;")
        dots_container.setFixedSize(100, 40)
        dots_layout = QHBoxLayout(dots_container)
        dots_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dots_layout.setContentsMargins(0, 0, 0, 0)

        self.dots_label = QLabel("●")
        self.dots_label.setStyleSheet("""
            QLabel {
                color: #0057A8;
                font-size: 28px;
                background: transparent;
                margin: 0px;
                padding: 0px;
            }
        """)
        self.dots_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.dots_label.setFixedSize(100, 40)
        dots_layout.addWidget(self.dots_label, alignment=Qt.AlignmentFlag.AlignCenter)

        progress_layout.addWidget(dots_container, alignment=Qt.AlignmentFlag.AlignCenter)
        center_layout.addWidget(progress_section, alignment=Qt.AlignmentFlag.AlignCenter)

        # Version info
        version_label = QLabel("v1.0.0")
        version_label.setStyleSheet("""
            QLabel {
                color: #999999;
                font-size: 12px;
                font-family: system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
                background: transparent;
                margin: 0px;
                padding: 0px;
            }
        """)
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version_label.setFixedWidth(600)
        center_layout.addWidget(version_label, alignment=Qt.AlignmentFlag.AlignCenter)

        center_container.setLayout(center_layout)
        main_layout.addWidget(center_container, alignment=Qt.AlignmentFlag.AlignCenter)

        # Bottom spacer to push content to vertical center
        main_layout.addStretch()
        layout.addWidget(main_container)

        # Store reference to the loading screen for cleanup
        self.loading_screen_widget = central_widget

        # Start loading dots animation
        self.loading_dots_counter = 0
        self.dots_animation_timer = QTimer()
        self.dots_animation_timer.timeout.connect(self.animate_loading_dots)
        self.dots_animation_timer.start(500)

        self.loading_label = self.status_label

    def on_progress_update(self, value, status):
        """Update progress smoothly with percentage."""
        # Debug output to see what's happening
        print(f"🔄 Progress update: {value}% - {status}")

        # Update percentage label
        if hasattr(self, 'percentage_label') and self.percentage_label:
            self.percentage_label.setText(f"{value}%")

        # Update progress fill width (496 is container width minus margins)
        if hasattr(self, 'progress_fill') and self.progress_fill:
            progress_width = int((value / 100) * 496)
            print(f"📏 Setting progress width to: {progress_width}px")
            self.progress_fill.setFixedWidth(max(0, min(496, progress_width)))

            # Force immediate visual update
            self.progress_fill.update()
            self.progress_fill.repaint()

        # Update status text
        if hasattr(self, 'status_label') and self.status_label:
            self.status_label.setText(status)
            self.status_label.update()

        # Update progress fill color based on progress
        if hasattr(self, 'progress_fill') and self.progress_fill:
            if value < 30:
                gradient = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0057A8, stop:1 #0087C1)"
            elif value < 70:
                gradient = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0087C1, stop:1 #00B4D8)"
            else:
                gradient = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00B4D8, stop:1 #00C9A7)"

            self.progress_fill.setStyleSheet(f"""
                QLabel {{
                    background: {gradient};
                    border-radius: 10px;
                }}
            """)

        # Force the application to process events immediately
        QApplication.processEvents()

    def animate_loading_dots(self):
        """Animate the loading dots for visual feedback."""
        try:
            # Check if we still have a valid loading screen
            if (hasattr(self, 'dots_label') and
                    hasattr(self, 'loading_screen_widget') and
                    self.loading_screen_widget and
                    self.loading_screen_widget.isVisible()):

                dots = ["●", "●●", "●●●", "●●", "●"]
                self.loading_dots_counter = (self.loading_dots_counter + 1) % len(dots)
                self.dots_label.setText(dots[self.loading_dots_counter])

                # Force UI update
                self.dots_label.update()
                QApplication.processEvents()
            else:
                # Stop the timer if the loading screen is gone
                self.cleanup_loading_animation()
        except RuntimeError:
            # C++ object already deleted - stop the timer
            self.cleanup_loading_animation()

    def cleanup_loading_animation(self):
        """Clean up animation timers when loading screen is destroyed."""
        if hasattr(self, 'dots_animation_timer') and self.dots_animation_timer:
            self.dots_animation_timer.stop()
            self.dots_animation_timer = None
        if hasattr(self, 'loading_screen_widget'):
            self.loading_screen_widget = None

    def show_login_screen(self):
        """Show the login screen after initialization."""
        # Ensure animation is cleaned up
        self.cleanup_loading_animation()

        try:
            login_screen = LoginForm(self)
            self.setCentralWidget(login_screen)
            self.center_window()
        except Exception as e:
            print(f"❌ Error showing login screen: {e}")
            # Fallback to direct login
            self.on_login_success()

    def on_initialization_done(self, available_cameras):
        """Transition to login screen after loading."""
        print("✅ Initialization complete, transitioning to login...")

        # Clean up animation first
        self.cleanup_loading_animation()

        self.available_cameras = available_cameras

        # Ensure progress shows 100% before transition
        if hasattr(self, 'progress_fill') and self.progress_fill:
            self.progress_fill.setFixedWidth(496)  # Full width
            self.progress_fill.setStyleSheet("""
                QLabel {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 #00B4D8, stop:1 #00C9A7);
                    border-radius: 10px;
                }
            """)
            self.progress_fill.update()

        if hasattr(self, 'percentage_label') and self.percentage_label:
            self.percentage_label.setText("100%")
            self.percentage_label.update()

        camera_text = f"Found {len(available_cameras)} camera(s) on {sys.platform}"
        if hasattr(self, 'status_label') and self.status_label:
            self.status_label.setText(camera_text)
            self.status_label.update()

        # Force final UI update
        QApplication.processEvents()

        # Wait a bit longer before showing login screen
        QTimer.singleShot(1500, self.show_login_screen)


    def initialize_app(self):
        """Start background initialization."""
        self.init_timer.stop()
        self.init_worker = InitWorker()
        self.init_worker.progress_update.connect(self.on_progress_update)
        self.init_worker.finished.connect(self.on_initialization_done)
        self.init_worker.start()

    def on_login_success(self):
        """Handle successful admin login - transition to admin application."""
        self.is_learner_mode = False

        try:
            self.setup_main_ui()
            self.setCentralWidget(self.main_content_widget)

            self.showNormal()
            QTimer.singleShot(100, self.force_maximize_and_focus)
            QTimer.singleShot(500, self.update_initial_status_bar)

        except Exception as e:
            import traceback
            traceback.print_exc()

    def force_maximize_and_focus(self):
        """Force the window to maximize and get focus with platform-specific approach."""
        if self.is_macos:
            self.showNormal()
            QTimer.singleShot(50, lambda: self.showMaximized())
        else:
            self.showMaximized()

        self.activateWindow()
        self.raise_()

        if not self.is_macos:
            self.setWindowState(self.windowState() | Qt.WindowActive)

    def on_learner_login_success(self):
        """Handle successful learner login - transition to learner application."""
        self.is_learner_mode = True
        self.setup_learner_ui()

        if self.is_macos:
            self.showNormal()
            QTimer.singleShot(50, lambda: self.showMaximized())
        else:
            self.showMaximized()

        self.setCentralWidget(self.main_content_widget)
        QTimer.singleShot(300, self.update_initial_status_bar)

    def update_initial_status_bar(self):
        """Update status bar after the window is fully shown and maximized."""
        mode = "Learner" if self.is_learner_mode else "Admin"
        platform_info = f"({sys.platform.capitalize()})"
        initial_message = f"Ready - TertiaLearn Sign Language Translator {mode} Mode {platform_info}"

        self.statusBar().showMessage(initial_message)
        self.statusBar().repaint()
        QApplication.processEvents()

    def update_current_page_status(self):
        """Update status bar with current page information."""
        mode = "Learner" if self.is_learner_mode else "Admin"
        message = f"Switched to {self.current_page} - {mode} Mode"

        self.statusBar().showMessage(message)
        self.statusBar().repaint()
        QApplication.processEvents()

    def toggle_sidebar(self):
        """Hides or shows the sidebar frame and updates the internal state."""
        if hasattr(self, 'sidebar_frame') and self.sidebar_frame:
            if self.is_sidebar_hidden:
                self.sidebar_frame.show()
                self.is_sidebar_hidden = False
            else:
                self.sidebar_frame.hide()
                self.is_sidebar_hidden = True

        if hasattr(self, 'main_content_widget') and self.main_content_widget:
            self.main_content_widget.updateGeometry()

    def create_sidebar(self, nav_items, icon_map):
        """Create sidebar with platform-specific styling."""
        sidebar_frame = QFrame()

        if self.is_macos:
            sidebar_style = """
                QFrame { 
                    background-color: #0057A8; 
                    border: none;
                    border-right: 1px solid #003D7A;
                }
            """
            button_style = """
                QPushButton {
                    background-color: #0057A8;
                    color: white;
                    border-radius: 8px;
                    padding: 12px 18px;
                    font-weight: bold;
                    text-align: left;
                    font-size: 13px;
                    outline: none;
                    border: none;
                }
                QPushButton:hover {
                    background-color: #003D7A;
                }
                QPushButton:checked {
                    background-color: #003D7A;
                }
            """
            button_height = 44
        else:
            sidebar_style = """
                QFrame { 
                    background-color: #0057A8; 
                    border: none;
                    border-right: 2px solid #003D7A;
                }
            """
            button_style = """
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
                QPushButton:checked {
                    background-color: #003D7A;
                }
            """
            button_height = 50

        sidebar_frame.setStyleSheet(sidebar_style)
        sidebar_frame.setMinimumWidth(250)
        sidebar_frame.setMaximumWidth(300)

        sidebar_layout = QVBoxLayout(sidebar_frame)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # Logo area with platform-specific sizing
        logo_frame = QFrame()
        if self.is_macos:
            logo_frame.setFixedHeight(120)
        else:
            logo_frame.setFixedHeight(140)

        logo_layout = QHBoxLayout(logo_frame)
        logo_layout.setContentsMargins(25, 25, 10, 25)

        mode_text = " (Learner Mode)" if self.is_learner_mode else " (Admin Mode)"
        logo_label = QLabel(f"TertiaLearn\nSign Language\nTranslator{mode_text}")

        logo_style = """
            QLabel {
                color: white;
                font-size: 18px;
                font-weight: bold;
                line-height: 1.3;
            }
        """
        logo_label.setStyleSheet(logo_style)
        logo_layout.addWidget(logo_label, 1)
        sidebar_layout.addWidget(logo_frame)

        # Navigation Buttons
        nav_frame = QFrame()
        nav_layout = QVBoxLayout(nav_frame)
        nav_layout.setContentsMargins(20, 25, 20, 25)
        nav_layout.setSpacing(8 if self.is_macos else 10)

        self.nav_buttons = {}

        for name, is_active in nav_items:
            button = QPushButton(name)
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setObjectName(name.replace(" ", ""))

            button.setMinimumHeight(button_height)

            icon_path = icon_map.get(name)
            if icon_path and os.path.exists(icon_path):
                button.setIcon(QIcon(icon_path))
                button.setIconSize(QSize(24, 24))
                button.setStyleSheet("QPushButton { text-align: left; padding-left: 10px; }")

            button.setStyleSheet(button_style)

            if is_active:
                self.active_button = button
                button.setChecked(True)
                active_style = button_style.replace("#0057A8", "#003D7A")
                button.setStyleSheet(active_style)

            button.clicked.connect(lambda checked=False, page=name: self.on_nav_clicked(page))
            nav_layout.addWidget(button)
            self.nav_buttons[name] = button

        nav_layout.addStretch()

        # Logout Button
        logout_btn = QPushButton("Logout")
        logout_btn.setMinimumHeight(button_height)

        logout_icon = "icons/logout.png"
        if os.path.exists(logout_icon):
            logout_btn.setIcon(QIcon(logout_icon))
            logout_btn.setIconSize(QSize(22, 22))
            logout_btn.setStyleSheet("QPushButton { text-align: left; padding-left: 10px; }")

        logout_style = """
            QPushButton {
                background-color: #004080;
                color: white;
                border-radius: %s;
                padding: %s;
                font-weight: bold;
                font-size: %s;
                outline: none;
            }
            QPushButton:hover { 
                background-color: #002D59; 
            }
        """ % (
            "8px" if self.is_macos else "15px",
            "12px 18px" if self.is_macos else "15px 20px",
            "13px" if self.is_macos else "12px"
        )

        logout_btn.setStyleSheet(logout_style)
        logout_btn.clicked.connect(self.close)
        nav_layout.addWidget(logout_btn)

        sidebar_layout.addWidget(nav_frame)
        return sidebar_frame

    def setup_main_ui(self):
        """Build main app layout for ADMIN with all tabs."""
        try:
            central_widget = QWidget()
            self.main_content_widget = central_widget

            self.main_layout = QHBoxLayout(central_widget)
            self.main_layout.setContentsMargins(0, 0, 0, 0)
            self.main_layout.setSpacing(0)

            admin_nav_items = [
                ("Home", True),
                ("Sign Language Detection", False),
                ("Hand Gestures", False),
                ("Training", False),
                ("Settings", False),
            ]

            admin_icon_map = {
                "Home": "icons/home.png",
                "Sign Language Detection": "icons/detection.png",
                "Hand Gestures": "icons/hand.png",
                "Training": "icons/training.png",
                "Settings": "icons/settings.png",
            }

            self.sidebar_frame = self.create_sidebar(admin_nav_items, admin_icon_map)
            self.main_layout.addWidget(self.sidebar_frame)

            self.content_area = QStackedWidget()
            self.content_area.setStyleSheet("background-color: white;")

            try:
                from tabs.home_tab import HomeTab
                from tabs.detection_tab import DetectionTab
                from tabs.gestures_tab import GesturesTab
                from tabs.training_tab import TrainingTab
                from tabs.settings_tab import SettingsTab

                self.tab_instances = {
                    "Home": HomeTab(parent=self.content_area, app_controller=self),
                }

                try:
                    detection_tab = DetectionTab(
                        parent=self.content_area,
                        app_controller=self,
                        available_cameras=self.available_cameras
                    )
                except TypeError:
                    detection_tab = DetectionTab(parent=self.content_area, app_controller=self)
                    if hasattr(detection_tab, 'available_cameras'):
                        detection_tab.available_cameras = self.available_cameras

                self.tab_instances["Sign Language Detection"] = detection_tab

                try:
                    training_tab = TrainingTab(
                        parent=self.content_area,
                        app_controller=self,
                        available_cameras=self.available_cameras
                    )
                except TypeError:
                    training_tab = TrainingTab(parent=self.content_area, app_controller=self)

                self.tab_instances["Hand Gestures"] = GesturesTab(parent=self.content_area, app_controller=self)
                self.tab_instances["Training"] = training_tab
                self.tab_instances["Settings"] = SettingsTab(parent=self.content_area, app_controller=self)

            except ImportError as e:
                from tabs.home_tab import HomeTab
                self.tab_instances = {
                    "Home": HomeTab(parent=self.content_area, app_controller=self),
                    "Sign Language Detection": HomeTab(parent=self.content_area, app_controller=self),
                    "Hand Gestures": HomeTab(parent=self.content_area, app_controller=self),
                    "Training": HomeTab(parent=self.content_area, app_controller=self),
                    "Settings": HomeTab(parent=self.content_area, app_controller=self),
                }

            for name, tab in self.tab_instances.items():
                tab.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
                self.content_area.addWidget(tab)

            self.main_layout.addWidget(self.content_area, 1)

            status_bar = self.statusBar()

            if self.is_macos:
                status_bar_style = "color: #666; background-color: #F8F9FA; font-size: 13px; padding: 4px;"
            else:
                status_bar_style = "color: #666; background-color: #F8F9FA; font-size: 12px;"

            status_bar.setStyleSheet(status_bar_style)

            mode = "Learner" if self.is_learner_mode else "Admin"
            status_bar.showMessage(f"Loading {mode} interface...")

            self.setWindowTitle("TertiaLearn - Sign Language Translator (Admin Mode)")

        except Exception as e:
            import traceback
            traceback.print_exc()

    def setup_learner_ui(self):
        """Build main app layout for LEARNER with limited tabs (NO Training)."""
        central_widget = QWidget()
        self.main_content_widget = central_widget

        self.main_layout = QHBoxLayout(central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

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

        self.sidebar_frame = self.create_sidebar(learner_nav_items, learner_icon_map)
        self.main_layout.addWidget(self.sidebar_frame)

        self.content_area = QStackedWidget()
        self.content_area.setStyleSheet("background-color: white;")

        try:
            from tabs.learner_home_tab import LearnerHomeTab
            from tabs.detection_tab import DetectionTab
            from tabs.gestures_tab import GesturesTab
            from tabs.settings_tab import SettingsTab

            self.tab_instances = {
                "Home": LearnerHomeTab(parent=self.content_area, app_controller=self),
            }

            try:
                detection_tab = DetectionTab(
                    parent=self.content_area,
                    app_controller=self,
                    available_cameras=self.available_cameras
                )
            except TypeError:
                detection_tab = DetectionTab(parent=self.content_area, app_controller=self)

            self.tab_instances["Sign Language Detection"] = detection_tab
            self.tab_instances["Hand Gestures"] = GesturesTab(parent=self.content_area, app_controller=self)
            self.tab_instances["Settings"] = SettingsTab(parent=self.content_area, app_controller=self)

        except (ImportError, TypeError):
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

        status_bar = self.statusBar()

        if self.is_macos:
            status_bar_style = "color: #666; background-color: #F8F9FA; font-size: 13px; padding: 4px;"
        else:
            status_bar_style = "color: #666; background-color: #F8F9FA; font-size: 12px;"

        status_bar.setStyleSheet(status_bar_style)

        mode = "Learner" if self.is_learner_mode else "Admin"
        status_bar.showMessage(f"Loading {mode} interface...")

        self.setWindowTitle("TertiaLearn - Sign Language Translator (Learner Mode)")

    def on_nav_clicked(self, name):
        if self.active_button:
            self.active_button.setChecked(False)
            if self.is_macos:
                inactive_style = """
                    QPushButton {
                        background-color: #0057A8;
                        color: white;
                        border-radius: 8px;
                        padding: 12px 18px;
                        font-weight: bold;
                        text-align: left;
                        font-size: 13px;
                        outline: none;
                        border: none;
                    }
                    QPushButton:hover {
                        background-color: #003D7A;
                    }
                """
            else:
                inactive_style = """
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
                    QPushButton:hover { 
                        background-color: #003D7A; 
                    }
                """
            self.active_button.setStyleSheet(inactive_style)

        self.active_button = self.nav_buttons[name]
        self.active_button.setChecked(True)

        if self.is_macos:
            active_style = """
                QPushButton {
                    background-color: #003D7A;
                    color: white;
                    border-radius: 8px;
                    padding: 12px 18px;
                    font-weight: bold;
                    text-align: left;
                    font-size: 13px;
                    outline: none;
                    border: none;
                }
            """
        else:
            active_style = """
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
            """
        self.active_button.setStyleSheet(active_style)

        self.content_area.setCurrentWidget(self.tab_instances[name])
        self.current_page = name
        self.update_current_page_status()

    def closeEvent(self, event):
        """Ensure clean exit."""
        if hasattr(self, 'video_thread') and self.video_thread:
            self.video_thread = None
        if hasattr(self, 'training_thread') and self.training_thread:
            self.training_thread = None
        event.accept()


if __name__ == "__main__":
    # Ensure 'img' directory exists for logo and icon loading
    Path("img").mkdir(exist_ok=True)

    # Set application attributes before creating QApplication
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    # Set font family to avoid warnings
    app = QApplication(sys.argv)

    # Fix font family to avoid "System-ui" warning
    font = app.font()
    current_family = font.family()

    # Try to use a safe font family that exists
    safe_fonts = ["Arial", "Helvetica", "Segoe UI", "San Francisco", "Roboto"]
    available_families = QFontDatabase.families()

    for safe_font in safe_fonts:
        if safe_font in available_families:
            font.setFamily(safe_font)
            break

    app.setFont(font)

    window = TertiaLearnApp()
    sys.exit(app.exec())