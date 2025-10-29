import shutil

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QFrame,
                               QHBoxLayout, QPushButton, QLineEdit, QTextEdit,
                               QComboBox, QGroupBox, QMessageBox, QFileDialog,
                               QProgressBar, QSizePolicy, QGridLayout)
from PySide6.QtCore import Qt, Slot, QThread, QTimer
from PySide6.QtGui import QImage, QPixmap
import os
import cv2
import numpy as np
import json
from datetime import datetime

from workers.video_worker import VideoWorker
from workers.training_worker import TrainingWorker
from utils.config import DATA_DIR


class TrainingTab(QWidget):
    def __init__(self, parent=None, app_controller=None):
        super().__init__(parent)
        self.app_controller = app_controller
        self.current_mode = "NONE"
        self.video_thread = None
        self.video_worker = None
        self.training_thread = None
        self.recording_count = 0
        self.current_sample = 1
        self.total_samples = 100
        self.available_cameras = []

        # Store gesture representation images
        self.gesture_images = []  # List to store multiple images
        self.current_image_index = 0

        # Data collection state
        self.is_collecting_data = False
        self.collected_samples = 0
        self.data_collection_timer = None

        # Camera dimensions - now more flexible
        self.camera_width = 640
        self.camera_height = 480

        self.setup_ui()
        self.detect_cameras()

    def setup_ui(self):
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # --- HEADER SECTION ---
        # Header
        header_label = QLabel("Gesture Data Collection & Training")
        header_label.setStyleSheet("color: #0057A8; font-size: 28px; font-weight: bold;")
        main_layout.addWidget(header_label)

        # Description
        desc_label = QLabel(
            "Define new gestures, collect data from your camera feed, and train a new sign language recognition model.")
        desc_label.setStyleSheet("color: #666666; font-size: 14px; margin-bottom: 10px;")
        desc_label.setWordWrap(True)
        main_layout.addWidget(desc_label)

        # ---------------- MAIN CONTENT SECTION ----------------
        content_widget = QWidget()
        content_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        content_layout = QHBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(15)

        # ---------------- LEFT PANEL - GESTURE INFORMATION SECTION ----------------
        left_panel = QWidget()
        left_panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)

        # Gesture Name Section
        name_group = QGroupBox("Gesture Name *")
        name_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        name_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #0057A8;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
            }
        """)
        name_layout = QVBoxLayout(name_group)
        name_layout.setContentsMargins(8, 12, 8, 8)

        self.gesture_name_input = QLineEdit()
        self.gesture_name_input.setPlaceholderText("Enter gesture name (required)...")
        self.gesture_name_input.setStyleSheet("""
            QLineEdit {
                padding: 8px;
                border: 1px solid #E0E0E0;
                border-radius: 4px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border-color: #0057A8;
            }
        """)
        name_layout.addWidget(self.gesture_name_input)
        left_layout.addWidget(name_group)

        # Instruction Section
        instruction_group = QGroupBox("Gesture Description *")
        instruction_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        instruction_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #0057A8;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
            }
        """)
        instruction_layout = QVBoxLayout(instruction_group)
        instruction_layout.setContentsMargins(8, 12, 8, 8)

        self.instruction_input = QTextEdit()
        self.instruction_input.setPlaceholderText("Enter detailed description of the gesture (required)...")
        self.instruction_input.setMinimumHeight(120)
        self.instruction_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self.instruction_input.setStyleSheet("""
            QTextEdit {
                border: 1px solid #E0E0E0;
                border-radius: 4px;
                padding: 6px;
                font-size: 13px;
            }
            QTextEdit:focus {
                border-color: #0057A8;
            }
        """)
        instruction_layout.addWidget(self.instruction_input)
        left_layout.addWidget(instruction_group)

        # Gesture Representation Image Section
        picture_group = QGroupBox("Gesture Representation Images")
        picture_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        picture_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #0057A8;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
            }
        """)
        picture_layout = QVBoxLayout(picture_group)
        picture_layout.setContentsMargins(8, 12, 8, 8)
        picture_layout.setSpacing(8)

        # Image preview area with aspect ratio preservation
        self.picture_preview = QLabel()
        self.picture_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture_preview.setMinimumHeight(150)
        self.picture_preview.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.picture_preview.setStyleSheet("""
            QLabel {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                                           stop: 0 #F8F9FA, stop: 1 #E9ECEF);
                border: 1px dashed #B0BEC5;
                border-radius: 4px;
                color: #78909C;
                font-size: 12px;
            }
        """)
        self.picture_preview.setText("No gesture images\n\nUpload or take photos")
        self.picture_preview.setWordWrap(True)
        picture_layout.addWidget(self.picture_preview)

        # Image status and navigation
        image_status_layout = QHBoxLayout()

        # Image counter
        self.image_counter_label = QLabel("No images")
        self.image_counter_label.setStyleSheet("color: #666666; font-size: 11px; font-style: italic;")
        self.image_counter_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        image_status_layout.addWidget(self.image_counter_label)

        # Navigation buttons
        nav_buttons_layout = QHBoxLayout()
        nav_buttons_layout.setSpacing(2)

        self.prev_button = QPushButton("◀")
        self.prev_button.setFixedSize(25, 25)
        self.prev_button.setStyleSheet("""
            QPushButton {
                background-color: #607D8B;
                color: white;
                border: none;
                border-radius: 3px;
                font-weight: bold;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #455A64;
            }
            QPushButton:pressed {
                background-color: #37474F;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        self.prev_button.clicked.connect(self.show_previous_image)
        self.prev_button.setEnabled(False)
        nav_buttons_layout.addWidget(self.prev_button)

        self.next_button = QPushButton("▶")
        self.next_button.setFixedSize(25, 25)
        self.next_button.setStyleSheet("""
            QPushButton {
                background-color: #607D8B;
                color: white;
                border: none;
                border-radius: 3px;
                font-weight: bold;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #455A64;
            }
            QPushButton:pressed {
                background-color: #37474F;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        self.next_button.clicked.connect(self.show_next_image)
        self.next_button.setEnabled(False)
        nav_buttons_layout.addWidget(self.next_button)

        image_status_layout.addLayout(nav_buttons_layout)
        picture_layout.addLayout(image_status_layout)

        # All image buttons in one row - responsive layout
        image_buttons_layout = QHBoxLayout()
        image_buttons_layout.setSpacing(6)

        self.upload_button = QPushButton("📁 Upload")
        self.upload_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.upload_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 8px 10px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:pressed {
                background-color: #0D47A1;
            }
        """)
        self.upload_button.clicked.connect(self.upload_picture)
        image_buttons_layout.addWidget(self.upload_button)

        self.take_button = QPushButton("📷 Take Photo")
        self.take_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.take_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 10px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #2E7D32;
            }
        """)
        self.take_button.clicked.connect(self.take_picture)
        image_buttons_layout.addWidget(self.take_button)

        self.clear_image_button = QPushButton("🗑️ Clear All")
        self.clear_image_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.clear_image_button.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                padding: 8px 10px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
            QPushButton:pressed {
                background-color: #B71C1C;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        self.clear_image_button.clicked.connect(self.clear_all_images)
        self.clear_image_button.setEnabled(False)
        image_buttons_layout.addWidget(self.clear_image_button)

        picture_layout.addLayout(image_buttons_layout)
        left_layout.addWidget(picture_group)

        content_layout.addWidget(left_panel, 1)  # Left panel stretch factor 1

        # ---------------- RIGHT PANEL - DATA COLLECTION & TRAINING SECTION ----------------
        right_panel = QWidget()
        right_panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)

        # ---------------- CAMERA FEED SECTION ----------------
        camera_feed_group = QGroupBox("Camera Feed")
        camera_feed_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        camera_feed_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #0057A8;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
            }
        """)
        camera_feed_layout = QVBoxLayout(camera_feed_group)
        camera_feed_layout.setContentsMargins(8, 12, 8, 8)
        camera_feed_layout.setSpacing(8)

        # Camera feed display - responsive with aspect ratio
        self.camera_label = QLabel("Camera Feed - For Data Collection\n\nClick 'Start Camera' to begin")
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camera_label.setMinimumSize(320, 240)  # Smaller minimum for better responsiveness
        self.camera_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.camera_label.setStyleSheet("""
            QLabel {
                background-color: #000000;
                color: white;
                font-size: 14px;
                border: 1px solid #CCCCCC;
                border-radius: 6px;
                qproperty-alignment: AlignCenter;
            }
        """)
        camera_feed_layout.addWidget(self.camera_label)

        # ---------------- CAMERA CONTROLS (BELOW CAMERA FEED) ----------------
        camera_controls_layout = QHBoxLayout()
        camera_controls_layout.setSpacing(8)

        # Camera selection
        self.camera_combo = QComboBox()
        self.camera_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.camera_combo.setStyleSheet("""
            QComboBox {
                padding: 8px;
                border: 2px solid #E0E0E0;
                border-radius: 6px;
                font-size: 13px;
                min-height: 18px;
            }
            QComboBox:focus {
                border-color: #0057A8;
            }
            QComboBox::drop-down {
                border: none;
            }
        """)
        camera_controls_layout.addWidget(self.camera_combo)

        # Start Camera button
        self.start_button = QPushButton("Start Camera")
        self.start_button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.start_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 13px;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:pressed {
                background-color: #1E7E34;
            }
        """)
        self.start_button.clicked.connect(self.toggle_camera)
        camera_controls_layout.addWidget(self.start_button)

        camera_feed_layout.addLayout(camera_controls_layout)
        right_layout.addWidget(camera_feed_group)

        # ---------------- DATA COLLECTION INFO ----------------
        collection_info_group = QGroupBox("Data Collection Status")
        collection_info_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        collection_info_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #0057A8;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
            }
        """)
        collection_info_layout = QVBoxLayout(collection_info_group)
        collection_info_layout.setContentsMargins(8, 12, 8, 8)

        # Collection progress
        self.collection_progress_label = QLabel(f"Collected: {self.collected_samples}/{self.total_samples} samples")
        self.collection_progress_label.setStyleSheet("""
            QLabel {
                color: #333333;
                font-size: 13px;
                font-weight: bold;
                padding: 5px;
                background-color: #F5F5F5;
                border-radius: 4px;
                text-align: center;
            }
        """)
        self.collection_progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        collection_info_layout.addWidget(self.collection_progress_label)

        # Collection rate info
        self.collection_rate_label = QLabel("Collection rate: ~10 samples/second")
        self.collection_rate_label.setStyleSheet("color: #666666; font-size: 11px; font-style: italic;")
        self.collection_rate_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        collection_info_layout.addWidget(self.collection_rate_label)

        right_layout.addWidget(collection_info_group)

        # ---------------- ACTION BUTTONS ----------------
        action_buttons_layout = QGridLayout()
        action_buttons_layout.setHorizontalSpacing(8)
        action_buttons_layout.setVerticalSpacing(8)

        # Data collection control button
        self.start_collection_button = QPushButton("Start Collection")
        self.start_collection_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.start_collection_button.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                border: none;
                padding: 10px 12px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #7B1FA2;
            }
            QPushButton:pressed {
                background-color: #6A1B9A;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        self.start_collection_button.clicked.connect(self.toggle_data_collection)
        action_buttons_layout.addWidget(self.start_collection_button, 0, 0)

        # Reset collection button
        self.reset_collection_button = QPushButton("Reset")
        self.reset_collection_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.reset_collection_button.setStyleSheet("""
            QPushButton {
                background-color: #607D8B;
                color: white;
                border: none;
                padding: 10px 12px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #455A64;
            }
            QPushButton:pressed {
                background-color: #37474F;
            }
        """)
        self.reset_collection_button.clicked.connect(self.reset_data_collection)
        action_buttons_layout.addWidget(self.reset_collection_button, 0, 1)

        # Train model button
        self.train_button = QPushButton("Train Model")
        self.train_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.train_button.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border: none;
                padding: 10px 12px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
            QPushButton:pressed {
                background-color: #EF6C00;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        self.train_button.clicked.connect(self.start_training)
        action_buttons_layout.addWidget(self.train_button, 1, 0, 1, 2)  # Span both columns

        right_layout.addLayout(action_buttons_layout)

        # ---------------- PROGRESS BAR ----------------
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                text-align: center;
                font-weight: bold;
                height: 20px;
                font-size: 11px;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 4px;
            }
        """)
        right_layout.addWidget(self.progress_bar)

        # ---------------- STATUS LABEL ----------------
        self.status_label = QLabel("Ready to start gesture data collection and training")
        self.status_label.setStyleSheet("""
            QLabel {
                color: #333333; 
                font-size: 12px; 
                padding: 8px;
                background-color: #F8F9FA;
                border: 1px solid #E0E0E0;
                border-radius: 4px;
            }
        """)
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        self.status_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.status_label.setMinimumHeight(45)
        right_layout.addWidget(self.status_label)

        content_layout.addWidget(right_panel, 1)  # Right panel now equal stretch

        # Add content widget directly to main layout
        main_layout.addWidget(content_widget, 1)  # Use stretch factor to fill available space

    # ==================== NEW IMAGE MANAGEMENT METHODS ====================

    def take_picture(self):
        """Take a gesture representation picture using the camera without stopping it."""
        if self.video_thread and self.video_thread.isRunning():
            # Capture current frame as gesture representation image
            if hasattr(self, 'current_frame') and self.current_frame is not None:
                self.add_captured_image(self.current_frame)
                self.status_label.setText(f"Photo captured! Total images: {len(self.gesture_images)}")
            else:
                QMessageBox.warning(self, "No Frame", "No camera frame available to capture.")
        else:
            QMessageBox.warning(self, "Camera Not Active", "Please start the camera first.")

    def add_captured_image(self, frame):
        """Add a captured image to the collection."""
        try:
            # Store the image data
            image_data = frame.copy()
            self.gesture_images.append(image_data)
            self.current_image_index = len(self.gesture_images) - 1

            # Update the preview
            self.update_image_preview()

            # Enable navigation and clear buttons
            self.update_navigation_buttons()
            self.clear_image_button.setEnabled(True)

        except Exception as e:
            print(f"Error capturing image: {e}")
            self.status_label.setText("Error capturing image")

    def upload_picture(self):
        """Open file dialog to select gesture representation images."""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Gesture Representation Images",
            "",
            "Image Files (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        if file_paths:
            for file_path in file_paths:
                self.add_uploaded_image(file_path)

    def add_uploaded_image(self, image_path):
        """Add an uploaded image to the collection."""
        try:
            # Read and store the image
            image_data = cv2.imread(image_path)
            if image_data is not None:
                self.gesture_images.append(image_data)
                self.current_image_index = len(self.gesture_images) - 1

                # Update the preview
                self.update_image_preview()

                # Enable navigation and clear buttons
                self.update_navigation_buttons()
                self.clear_image_button.setEnabled(True)

                self.status_label.setText(f"Image uploaded! Total images: {len(self.gesture_images)}")
            else:
                QMessageBox.warning(self, "Invalid Image", f"Could not load image: {os.path.basename(image_path)}")

        except Exception as e:
            print(f"Error uploading image: {e}")
            QMessageBox.warning(self, "Error", f"Error uploading image: {e}")

    def update_image_preview(self):
        """Update the image preview with the current image."""
        if not self.gesture_images:
            self.picture_preview.setText("No gesture images\n\nUpload or take photos")
            self.image_counter_label.setText("No images")
            return

        try:
            current_image = self.gesture_images[self.current_image_index]

            # Calculate appropriate size based on preview container
            available_width = max(200, self.picture_preview.width() - 20)
            available_height = max(150, self.picture_preview.height() - 20)

            # Resize frame to appropriate dimensions while maintaining aspect ratio
            rgb_image = cv2.cvtColor(current_image, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w

            # Convert to QImage and display
            qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(qt_image)

            scaled_pixmap = pixmap.scaled(
                available_width,
                available_height,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.picture_preview.setPixmap(scaled_pixmap)
            self.picture_preview.setText("")

            # Update counter
            self.image_counter_label.setText(f"Image {self.current_image_index + 1} of {len(self.gesture_images)}")

        except Exception as e:
            print(f"Error updating image preview: {e}")
            self.picture_preview.setText("Error displaying image")

    def update_navigation_buttons(self):
        """Update the state of navigation buttons."""
        has_images = len(self.gesture_images) > 0
        self.prev_button.setEnabled(has_images and self.current_image_index > 0)
        self.next_button.setEnabled(has_images and self.current_image_index < len(self.gesture_images) - 1)

    def show_previous_image(self):
        """Show the previous image in the collection."""
        if self.current_image_index > 0:
            self.current_image_index -= 1
            self.update_image_preview()
            self.update_navigation_buttons()

    def show_next_image(self):
        """Show the next image in the collection."""
        if self.current_image_index < len(self.gesture_images) - 1:
            self.current_image_index += 1
            self.update_image_preview()
            self.update_navigation_buttons()

    def clear_all_images(self):
        """Clear all gesture representation images."""
        self.gesture_images = []
        self.current_image_index = 0
        self.picture_preview.clear()
        self.picture_preview.setText("No gesture images\n\nUpload or take photos")
        self.image_counter_label.setText("No images")
        self.clear_image_button.setEnabled(False)
        self.update_navigation_buttons()
        self.status_label.setText("All gesture images cleared")

    # ==================== MODIFIED EXISTING METHODS ====================

    def resizeEvent(self, event):
        """Handle window resize events to maintain proper layout and aspect ratios."""
        super().resizeEvent(event)

        # Update camera feed when window is resized
        if hasattr(self, 'current_frame') and self.current_frame is not None:
            self.update_camera_feed(self.current_frame)

        # Update gesture image preview when window is resized
        if self.gesture_images:
            self.update_image_preview()

    def save_gesture_metadata(self, gesture_name, description):
        """Save gesture metadata including representation images."""
        try:
            # Create metadata dictionary
            metadata = {
                'gesture_name': gesture_name,
                'description': description,
                'created_at': datetime.now().isoformat(),
                'total_samples_collected': self.collected_samples,
                'target_samples': self.total_samples,
                'total_images': len(self.gesture_images),
                'image_filenames': []
            }

            # Save all images if available
            if self.gesture_images:
                for i, image_data in enumerate(self.gesture_images):
                    image_filename = f"{gesture_name.replace(' ', '_')}_representation_{i + 1:02d}.jpg"
                    image_path = os.path.join(DATA_DIR, image_filename)
                    cv2.imwrite(image_path, image_data)
                    metadata['image_filenames'].append(image_filename)

            # Save metadata JSON file
            metadata_filename = f"{gesture_name.replace(' ', '_')}_metadata.json"
            metadata_path = os.path.join(DATA_DIR, metadata_filename)
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=4)

            print(f"✅ Gesture metadata saved successfully: {metadata_filename}")
            print(f"✅ Saved {len(self.gesture_images)} representation images")

        except Exception as e:
            print(f"❌ Error saving gesture metadata: {e}")

    # ==================== REST OF THE EXISTING METHODS ====================

    def detect_cameras(self):
        """Detect available cameras."""
        self.available_cameras = []
        for i in range(5):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                self.available_cameras.append(i)
                cap.release()

        if not self.available_cameras:
            self.available_cameras = [0]

        self.update_camera_combo()

    def update_camera_combo(self):
        """Update camera combo box with available cameras."""
        self.camera_combo.clear()
        for cam_index in self.available_cameras:
            self.camera_combo.addItem(f"📷 Camera {cam_index}", cam_index)

    def refresh_cameras(self):
        """Refresh the list of available cameras."""
        self.detect_cameras()
        QMessageBox.information(self, "Cameras Refreshed",
                                f"Found {len(self.available_cameras)} camera(s)")

    def toggle_data_collection(self):
        """Start or stop continuous data collection."""
        if self.is_collecting_data:
            self.stop_data_collection()
        else:
            self.start_data_collection()

    def start_data_collection(self):
        """Start continuous data collection from camera."""
        if not self.video_thread or not self.video_thread.isRunning():
            QMessageBox.warning(self, "Camera Not Active", "Please start the camera first.")
            return

        gesture_name = self.gesture_name_input.text().strip()
        if not gesture_name:
            QMessageBox.warning(self, "Missing Information", "Please enter a gesture name first.")
            return

        self.is_collecting_data = True
        self.start_collection_button.setText("Stop Collection")
        self.start_collection_button.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                padding: 10px 12px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
            QPushButton:pressed {
                background-color: #B71C1C;
            }
        """)

        self.status_label.setText("🔄 Data collection in progress...")
        self.update_collection_progress()

        # Start timer for continuous data collection
        self.data_collection_timer = QTimer()
        self.data_collection_timer.timeout.connect(self.capture_data_sample)
        self.data_collection_timer.start(100)  # Capture every 100ms (10 samples per second)

    def stop_data_collection(self):
        """Stop continuous data collection."""
        self.is_collecting_data = False
        if self.data_collection_timer:
            self.data_collection_timer.stop()
            self.data_collection_timer = None

        self.start_collection_button.setText("Start Collection")
        self.start_collection_button.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                border: none;
                padding: 10px 12px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #7B1FA2;
            }
            QPushButton:pressed {
                background-color: #6A1B9A;
            }
        """)

        self.status_label.setText(f"✅ Data collection stopped. Collected {self.collected_samples} samples.")
        self.update_collection_progress()

    def reset_data_collection(self):
        """Reset data collection counters."""
        self.collected_samples = 0
        self.update_collection_progress()
        self.status_label.setText("Data collection reset. Ready to start new collection.")

    def update_collection_progress(self):
        """Update the collection progress display."""
        self.collection_progress_label.setText(f"Collected: {self.collected_samples}/{self.total_samples} samples")

    def capture_data_sample(self):
        """Capture a single data sample from the current camera frame."""
        if (hasattr(self, 'current_frame') and self.current_frame is not None and
                self.collected_samples < self.total_samples):

            try:
                # Process the frame to extract features (hand landmarks, etc.)
                processed_data = self.process_frame_for_training(self.current_frame)

                if processed_data is not None:
                    # Save the processed data
                    self.save_training_sample(processed_data)
                    self.collected_samples += 1
                    self.update_collection_progress()

                    # Update status periodically
                    if self.collected_samples % 10 == 0:
                        self.status_label.setText(
                            f"🔄 Collected {self.collected_samples}/{self.total_samples} samples...")

                    # Stop if we've reached the target
                    if self.collected_samples >= self.total_samples:
                        self.stop_data_collection()
                        self.status_label.setText(
                            f"✅ Data collection complete! Collected {self.collected_samples} samples.")

            except Exception as e:
                print(f"Error capturing data sample: {e}")

    def process_frame_for_training(self, frame):
        """Process frame to extract training features (hand landmarks, etc.)."""
        # This is where you would add your feature extraction logic
        # For now, we'll return a simple representation
        # In practice, you would extract hand landmarks using MediaPipe

        # Convert to RGB for processing
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Placeholder: Return flattened image data as features
        # In real implementation, extract hand landmarks instead
        flattened_features = rgb_frame.flatten().astype(np.float32)

        return flattened_features

    def save_training_sample(self, sample_data):
        """Save a single training sample to file."""
        try:
            gesture_name = self.gesture_name_input.text().strip()
            if not gesture_name:
                return

            # Create samples directory if it doesn't exist
            samples_dir = os.path.join(DATA_DIR, "samples")
            os.makedirs(samples_dir, exist_ok=True)

            # Save sample with timestamp and index
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{gesture_name.replace(' ', '_')}_sample_{self.collected_samples:03d}_{timestamp}.npy"
            filepath = os.path.join(samples_dir, filename)

            np.save(filepath, sample_data)

        except Exception as e:
            print(f"Error saving training sample: {e}")

    def toggle_camera(self):
        """Start or stop camera preview for data collection."""
        if self.video_thread and self.video_thread.isRunning():
            # Stop data collection first if active
            if self.is_collecting_data:
                self.stop_data_collection()

            self.stop_video_stream()
            self.start_button.setText("Start Camera")
            self.status_label.setText("Camera stopped")
            self.camera_label.setText("Camera Feed - For Data Collection\n\nClick 'Start Camera' to begin")
            self.camera_label.setPixmap(QPixmap())
        else:
            cam_index = self.camera_combo.currentData()
            self.start_camera_preview(cam_index)
            self.start_button.setText("Stop Camera")
            self.status_label.setText("Camera started - Ready for data collection")

    def start_camera_preview(self, cam_index):
        """Start camera preview for data collection."""
        self.stop_video_stream()
        self.current_mode = 'PREVIEW'

        # Create video worker and thread with flexible dimensions
        self.video_worker = VideoWorker('PREVIEW', None, None, cam_index,
                                        self.camera_width, self.camera_height)
        self.video_thread = QThread()
        self.video_worker.moveToThread(self.video_thread)

        # Connect signals
        self.video_worker.frame_ready.connect(self.update_camera_feed)
        self.video_worker.finished.connect(self.video_thread.quit)
        self.video_worker.finished.connect(self.on_camera_stopped)

        self.video_thread.started.connect(self.video_worker.run)
        self.video_thread.start()

    def on_camera_stopped(self):
        """Handle camera stopping."""
        self.start_button.setText("Start Camera")
        self.status_label.setText("Camera stopped")

    def stop_video_stream(self):
        """Stop the video stream."""
        if self.video_worker:
            self.video_worker.stop()
            self.video_worker = None
        if self.video_thread and self.video_thread.isRunning():
            self.video_thread.quit()
            self.video_thread.wait(1000)
            self.video_thread = None

    @Slot(np.ndarray)
    def update_camera_feed(self, frame):
        """Update the camera feed with the latest frame while maintaining aspect ratio."""
        try:
            self.current_frame = frame.copy()
            rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w

            qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(qt_image)

            # Get the available space in the camera label
            label_size = self.camera_label.size()

            # Calculate scaled size while maintaining aspect ratio
            scaled_pixmap = pixmap.scaled(
                label_size.width() - 10,  # Account for padding
                label_size.height() - 10,  # Account for padding
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )

            self.camera_label.setPixmap(scaled_pixmap)
            self.camera_label.setText("")

        except Exception as e:
            print(f"Error updating camera feed: {e}")
            self.camera_label.setText("Camera Feed\n\nUnable to display video")

    def start_training(self):
        """Start the training process with collected data."""
        gesture_name = self.gesture_name_input.text().strip()
        instruction = self.instruction_input.toPlainText().strip()

        # Validate required fields
        if not gesture_name:
            QMessageBox.warning(self, "Missing Information", "Please enter a gesture name.")
            return

        if not instruction:
            QMessageBox.warning(self, "Missing Information", "Please enter gesture description.")
            return

        # Check if we have collected data samples
        samples_dir = os.path.join(DATA_DIR, "samples")
        if not os.path.exists(samples_dir) or len(os.listdir(samples_dir)) == 0:
            QMessageBox.warning(self, "No Training Data",
                                "Please collect some training data samples first.")
            return

        # Save gesture metadata (including representation image if available)
        self.save_gesture_metadata(gesture_name, instruction)

        # Start training process
        self.train_button.setEnabled(False)
        self.train_button.setText("Training...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("Training in progress...")

        # Simulate training progress
        self.simulate_training_progress()

        # Start actual training thread
        self.training_thread = TrainingWorker()
        self.training_thread.log_message.connect(self.update_training_status)
        self.training_thread.finished.connect(self.on_training_finished)
        self.training_thread.start()

    def simulate_training_progress(self):
        """Simulate training progress for demonstration."""
        # This is a placeholder method - implement actual training progress simulation
        pass

    def update_training_status(self, message):
        """Update training status messages."""
        self.status_label.setText(message)

    def on_training_finished(self):
        """Handle training completion."""
        self.train_button.setEnabled(True)
        self.train_button.setText("Train Model")
        self.progress_bar.setVisible(False)
        self.status_label.setText("Training completed successfully!")