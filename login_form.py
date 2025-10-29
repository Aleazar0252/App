import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QLineEdit, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QCursor, QPixmap, QIcon


class LoginForm(QWidget):
    def __init__(self, app_controller):
        super().__init__()
        self.app_controller = app_controller
        self.setup_ui()

        self.setFixedSize(1000, 600)
        self.center_window()

    def load_icon(self, icon_name, size=20):
        """Load PNG icon from icons directory"""
        possible_paths = [
            f"icons/{icon_name}.png",
            f"../icons/{icon_name}.png",
            f"../../icons/{icon_name}.png",
            f"resources/icons/{icon_name}.png",
            f"../resources/icons/{icon_name}.png",
            icon_name + ".png"
        ]

        for path in possible_paths:
            if os.path.exists(path):
                pixmap = QPixmap(path)
                if not pixmap.isNull():
                    scaled_pixmap = pixmap.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    return scaled_pixmap
                break

        print(f"⚠️ Icon not found: {icon_name}.png - using fallback")
        fallback_pixmap = QPixmap(size, size)
        fallback_pixmap.fill(Qt.transparent)
        return fallback_pixmap

    def center_window(self):
        """Center the login window on the screen."""
        from PySide6.QtWidgets import QApplication
        screen_geometry = QApplication.primaryScreen().availableGeometry()
        window_geometry = self.frameGeometry()
        center_point = screen_geometry.center()
        window_geometry.moveCenter(center_point)
        self.move(window_geometry.topLeft())

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left frame (login form)
        left_frame = QFrame()
        left_frame.setStyleSheet("background-color: white;")
        left_frame.setMinimumWidth(400)

        # Right frame (welcome section)
        right_frame = QFrame()

        # ----------------------------------------------------------------------
        # REVERTED: Set the uploaded image ('login.jpg') as the background for the whole panel
        right_frame.setStyleSheet("""
            QFrame {
                background-image: url(img/bg-login.jpg);
                background-position: center center;
                background-repeat: no-repeat;
                background-attachment: fixed;
            }
        """)
        # ----------------------------------------------------------------------

        main_layout.addWidget(left_frame, 3)
        main_layout.addWidget(right_frame, 7)

        self.setup_left_frame(left_frame)

    def setup_left_frame(self, left_frame):
        layout = QVBoxLayout(left_frame)
        layout.setContentsMargins(50, 50, 50, 50)
        layout.addStretch()

        # Login title
        title_font = QFont("Helvetica", 38, QFont.Bold)
        title_label = QLabel("Login")
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #0057A8;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        layout.addSpacing(50)

        # --- Username ---
        username_layout = QVBoxLayout()
        username_label = QLabel("Username")
        username_label.setStyleSheet("color: #0057A8; font-family: Helvetica; font-size: 12px;")
        username_layout.addWidget(username_label)

        username_widget = QWidget()
        username_widget.setStyleSheet("background-color: #E6F2FF; border-radius: 20px;")
        username_field = QHBoxLayout(username_widget)
        username_field.setContentsMargins(0, 0, 0, 0)
        username_field.setSpacing(0)

        user_icon = QLabel()
        user_icon.setPixmap(self.load_icon("user", 20))
        user_icon.setStyleSheet("background-color: transparent; padding: 10px;")
        user_icon.setFixedWidth(50)

        self.username_entry = QLineEdit()
        self.username_entry.setPlaceholderText("Enter username")
        self.username_entry.setStyleSheet("""
            QLineEdit {
                background-color: #E6F2FF;
                border: none;
                padding: 12px;
                font-family: Helvetica;
                font-size: 16px;
                border-radius: 20px;
            }
            QLineEdit:focus { background-color: #E6F2FF; }
        """)
        # Add Enter key event handler for username field
        self.username_entry.returnPressed.connect(self.handle_login)

        username_field.addWidget(user_icon)
        username_field.addWidget(self.username_entry)
        username_layout.addWidget(username_widget)
        layout.addLayout(username_layout)
        layout.addSpacing(20)

        # --- Password ---
        password_layout = QVBoxLayout()
        password_label = QLabel("Password")
        password_label.setStyleSheet("color: #0057A8; font-family: Helvetica; font-size: 14px;")
        password_layout.addWidget(password_label)

        password_widget = QWidget()
        password_widget.setStyleSheet("background-color: #E6F2FF; border-radius: 20px;")
        password_field = QHBoxLayout(password_widget)
        password_field.setContentsMargins(0, 0, 0, 0)
        password_field.setSpacing(0)

        lock_icon = QLabel()
        lock_icon.setPixmap(self.load_icon("lock", 20))
        lock_icon.setStyleSheet("background-color: transparent; padding: 10px;")
        lock_icon.setFixedWidth(50)

        self.password_entry = QLineEdit()
        self.password_entry.setPlaceholderText("Enter password")
        self.password_entry.setEchoMode(QLineEdit.Password)
        self.password_entry.setStyleSheet("""
            QLineEdit {
                background-color: #E6F2FF;
                border: none;
                padding: 12px;
                font-family: Helvetica;
                font-size: 16px;
                border-radius: 20px;
            }
            QLineEdit:focus { background-color: #E6F2FF; }
        """)
        # Add Enter key event handler for password field
        self.password_entry.returnPressed.connect(self.handle_login)

        # Eye toggle
        self.show_password = False
        self.eye_icon = self.load_icon("eye", 18)
        self.eye_hidden_icon = self.load_icon("hidden", 18)
        self.password_toggle_button = QPushButton()
        self.password_toggle_button.setIcon(QIcon(self.eye_hidden_icon))
        self.password_toggle_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.password_toggle_button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                margin: 0;
                outline: none;
            }
        """)
        self.password_toggle_button.setFixedWidth(50)
        self.password_toggle_button.clicked.connect(self.toggle_password_visibility)

        password_field.addWidget(lock_icon)
        password_field.addWidget(self.password_entry)
        password_field.addWidget(self.password_toggle_button)

        password_layout.addWidget(password_widget)
        layout.addLayout(password_layout)
        layout.addSpacing(25)

        # --- Login button ---
        self.login_button = QPushButton("Login")
        self.login_button.setCursor(QCursor(Qt.PointingHandCursor))
        self.login_button.setStyleSheet("""
            QPushButton {
                background-color: #0057A8;
                color: white;
                border: none;
                padding: 15px;
                font-family: Helvetica;
                font-size: 16px;
                font-weight: bold;
                border-radius: 20px;
                outline: none;
            }
            QPushButton:hover { background-color: #003D7A; }
            QPushButton:pressed { background-color: #002A5C; }
        """)
        self.login_button.clicked.connect(self.handle_login)

        # Set login button as default button (for Enter key)
        self.login_button.setDefault(True)
        self.login_button.setAutoDefault(True)

        layout.addWidget(self.login_button)
        layout.addSpacing(10)

        # **********************************************
        # * REMOVED 'Continue as Learner' from here    *
        # **********************************************

        # Forgot account section
        forgot_layout = QHBoxLayout()
        forgot_layout.setAlignment(Qt.AlignCenter)
        forgot_label = QLabel("Forgot account? ")
        forgot_label.setStyleSheet("color: #666666; font-family: Helvetica; font-size: 12px;")
        self.contact_link = QLabel("Contact Developer")
        self.contact_link.setStyleSheet("""
            QLabel {
                color: #0057A8;
                font-family: Helvetica;
                font-size: 12px;
                font-weight: bold;
            }
            QLabel:hover {
                color: #003D7A;
                text-decoration: underline;
            }
        """)
        self.contact_link.setCursor(QCursor(Qt.PointingHandCursor))
        self.contact_link.mousePressEvent = lambda e: self.contact_developer()

        forgot_layout.addWidget(forgot_label)
        forgot_layout.addWidget(self.contact_link)
        layout.addLayout(forgot_layout)
        layout.addSpacing(40)  # Add space before the alternative login option

        # **********************************************
        # * ADDED 'Continue as Learner' to the bottom  *
        # **********************************************
        # --- Continue as Learner ---
        learner_icon_pixmap = self.load_icon("learner", 20)
        learner_button = QPushButton("Continue as Learner")
        learner_button.setCursor(QCursor(Qt.PointingHandCursor))
        learner_button.setIcon(QIcon(learner_icon_pixmap))
        learner_button.setStyleSheet("""
            QPushButton {
                background-color: white; /* Light background */
                color: #0057A8;
                border: 2px solid #0057A8; /* Clear border */
                padding: 12px;
                font-family: Helvetica;
                font-size: 15px;
                font-weight: bold;
                border-radius: 20px;
                outline: none;
            }
            QPushButton:hover { background-color: #F0F0F0; }
            QPushButton:pressed { background-color: #E6E6E6; }
        """)
        learner_button.clicked.connect(self.continue_as_learner)
        layout.addWidget(learner_button)

        layout.addStretch()  # Ensures the whole group stays centered vertically

    def toggle_password_visibility(self):
        self.show_password = not self.show_password
        if self.show_password:
            self.password_entry.setEchoMode(QLineEdit.Normal)
            self.password_toggle_button.setIcon(QIcon(self.eye_icon))
        else:
            self.password_entry.setEchoMode(QLineEdit.Password)
            self.password_toggle_button.setIcon(QIcon(self.eye_hidden_icon))

    def authenticate(self, username, password):
        return username == "admin" and password == "1234"

    def contact_developer(self):
        QMessageBox.information(
            self,
            "Contact Developer",
            "Please contact the development team at:\n"
            "developer@tertialearn.com\n\n"
            "Or visit our website: www.tertialearn.com"
        )

    def handle_login(self):
        username = self.username_entry.text().strip()
        password = self.password_entry.text().strip()

        if not username or not password:
            QMessageBox.critical(self, "Login Failed", "Please enter both username and password")
            return

        if self.authenticate(username, password):
            print("DEBUG: Authentication successful, calling on_login_success")
            self.app_controller.on_login_success()
        else:
            QMessageBox.critical(
                self,
                "Login Failed",
                "Invalid username or password\n\nDemo credentials:\nUsername: admin\nPassword: 1234"
            )

    def continue_as_learner(self):
        """Bypass login and go directly to learner main app"""
        QMessageBox.information(
            self,
            "Learner Mode",
            "You are continuing as a learner.\nSome features may be limited."
        )
        self.app_controller.on_learner_login_success()

    def keyPressEvent(self, event):
        """Handle key press events for the entire login form."""
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            # Check if any field has focus to prevent double triggering
            if (self.username_entry.hasFocus() or
                    self.password_entry.hasFocus() or
                    self.login_button.hasFocus()):
                self.handle_login()
            else:
                # If no specific field has focus, set focus to username and trigger login
                self.username_entry.setFocus()
        else:
            super().keyPressEvent(event)