import sys
import os
import time
import threading
import numpy as np
import cv2
import mediapipe as mp
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QSplitter, QSizePolicy,
    QTextEdit, QGroupBox, QFrame, QGridLayout
)
from PySide6.QtCore import Qt, QThread, Signal, Slot, QTimer, QSize
from PySide6.QtGui import QImage, QPixmap, QColor, QFont, QIcon


# --- 1. HandDetector (Worker Thread for Camera and CV Logic) ---

class HandDetector(QThread):
    """
    Worker thread to handle camera capture, Mediapipe processing,
    and sign classification to prevent blocking the main UI thread.
    """
    frame_ready = Signal(np.ndarray, str)
    prediction_update = Signal(str)

    def __init__(self, camera_index=0):
        super().__init__()
        self.camera_index = camera_index
        self._running = True
        self.mp_hands = mp.solutions.hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.5
        )
        # Placeholder for simple classification labels
        self.labels = {
            '0': 'Open Hand',
            '1': 'Fist',
            '2': 'Peace Sign/V',
            '3': 'Three Fingers',
            '4': 'Four Fingers',
            '5': 'Thumb Out'
        }
        self.last_prediction = ""
        self.prediction_cooldown = 0.5  # Cooldown to avoid history spamming

    def stop(self):
        """Stops the thread gracefully."""
        self._running = False
        self.wait()

    def classify_sign(self, hand_landmarks):
        """
        Placeholder function to demonstrate classification based on simple
        finger positions. In a real app, this would use a trained ML model
        (e.g., TensorFlow Lite model).

        This logic is adapted from standard finger-counting heuristics.
        """
        if not hand_landmarks:
            return "No Hand Detected"

        landmarks = hand_landmarks.landmark

        # Check if the palm is facing the camera (simple heuristic: wrist vs palm center)
        # This is a complex check, we'll simplify to just finger detection for the demo.

        fingers = []

        # Thumb: Tip (4) is further from MCP (3) than a threshold
        # Simple check: Is tip (4) past the ICP (3) horizontally (or based on orientation)?
        # Let's check if the thumb tip is significantly past the index MCP (5)
        is_thumb_up = landmarks[4].x < landmarks[3].x if landmarks[5].y < landmarks[9].y else landmarks[4].x > \
                                                                                              landmarks[3].x

        # Four other fingers (Index, Middle, Ring, Pinky)
        # Check if the tip landmark (8, 12, 16, 20) is above the middle landmark (6, 10, 14, 18)
        # Y-axis check assumes portrait hand orientation (tip < middle)
        finger_tips = [8, 12, 16, 20]
        finger_mids = [6, 10, 14, 18]

        # Check for open state: tip is above/below the PIPS joint
        # Note: Y-axis is typically inverted (0 at top), so lower Y value is "higher" on screen.
        for tip_idx, mid_idx in zip(finger_tips, finger_mids):
            # Check if tip is significantly higher (smaller Y value) than the PIP joint
            if landmarks[tip_idx].y < landmarks[mid_idx].y - 0.05:  # Using a threshold
                fingers.append(1)
            else:
                fingers.append(0)

        # Total open fingers including a special check for the thumb
        total_open = sum(fingers)

        # Basic gesture classification
        if landmarks[17].y > landmarks[0].y:  # Hand is likely upright
            if total_open == 0 and not is_thumb_up:
                return self.labels.get('1', 'Fist')
            elif total_open == 4 and is_thumb_up:
                return self.labels.get('0', 'Open Hand')
            elif total_open == 1 and fingers[0] == 1:
                return 'Index Finger'
            elif total_open == 2 and fingers[0] == 1 and fingers[1] == 1:
                return self.labels.get('2', 'Peace Sign/V')
            elif total_open == 3:
                return self.labels.get('3', 'Three Fingers')
            elif total_open == 4:
                return self.labels.get('4', 'Four Fingers')
            elif total_open == 0 and is_thumb_up:
                return self.labels.get('5', 'Thumb Out')

        # If none of the above, return the number of fingers open (0-5)
        return f"Sign {total_open + (1 if is_thumb_up else 0)}"

    def run(self):
        """Main thread loop for video capture and processing."""
        cap = cv2.VideoCapture(self.camera_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        if not cap.isOpened():
            print(f"Error: Could not open camera {self.camera_index}")
            self._running = False
            return

        last_prediction_time = time.time()

        while self._running:
            ret, frame = cap.read()
            if not ret:
                print("Error: Could not read frame.")
                break

            # Flip the frame horizontally for a typical mirror view
            frame = cv2.flip(frame, 1)

            # Convert the BGR image to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Process the image with Mediapipe Hands
            results = self.mp_hands.process(rgb_frame)

            current_prediction = "No Hand Detected"

            # Draw hand landmarks and get prediction
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    # Draw landmarks on the frame (uses BGR for cv2 drawing)
                    mp.solutions.drawing_utils.draw_landmarks(
                        frame, hand_landmarks, mp.solutions.hands.HAND_CONNECTIONS,
                        mp.solutions.drawing_utils.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=4),
                        mp.solutions.drawing_utils.DrawingSpec(color=(0, 0, 255), thickness=2, circle_radius=2)
                    )

                    # Get prediction using the placeholder function
                    current_prediction = self.classify_sign(hand_landmarks)

                    # Add prediction text overlay (optional, but good for real-time visual feedback)
                    cv2.putText(frame, current_prediction, (10, 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2, cv2.LINE_AA)

            # Emit the frame (still BGR, will be converted to RGB in the UI slot)
            self.frame_ready.emit(frame, current_prediction)

            # Update prediction in the UI only when it changes and outside the cooldown
            current_time = time.time()
            if current_prediction != self.last_prediction and (
                    current_time - last_prediction_time > self.prediction_cooldown):
                self.prediction_update.emit(current_prediction)
                self.last_prediction = current_prediction
                last_prediction_time = current_time

            # Throttle the loop (important for low-end CPUs)
            time.sleep(0.01)

        cap.release()
        self.mp_hands.close()


# --- 2. SignDetectorApp (Main PySide6 Application) ---

class SignDetectorApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sign Language Detector")
        self.setMinimumSize(800, 600)
        self.setStyleSheet(self._get_main_style())

        self.video_thread = None
        self.video_worker = None
        self.translation_history = []
        self.is_sidebar_visible = True
        self.last_predicted_sign = ""
        self.last_history_sign = ""
        self.history_cooldown = 2.0  # Only log a new sign every 2 seconds

        self.setup_ui()

    # --- UI Styling ---
    def _get_main_style(self):
        return """
            QMainWindow {
                background-color: #f7f7f7;
            }
            QGroupBox {
                font-weight: bold;
                color: #2c3e50;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QComboBox {
                padding: 8px;
                border: 1px solid #bdc3c7;
                border-radius: 6px;
                font-size: 14px;
                min-width: 150px;
            }
            QTextEdit {
                border: 1px solid #ecf0f1;
                border-radius: 6px;
                padding: 10px;
                background-color: white;
            }
            QFrame#CameraFrame {
                border: 3px solid #3498db;
                border-radius: 12px;
                background-color: black;
            }
            QLabel#PredictionLabel {
                background-color: #2c3e50;
                color: white;
                padding: 15px;
                border-radius: 8px;
                font-weight: bold;
                font-size: 20px;
                min-height: 50px;
            }
        """

    # --- UI Setup ---
    def setup_ui(self):
        central_widget = QWidget()
        main_layout = QHBoxLayout(central_widget)
        self.setCentralWidget(central_widget)

        # 1. Main View (Camera)
        self.main_view = self._create_camera_view()

        # 2. Sidebar (Settings & History)
        self.sidebar = self._create_sidebar()

        # 3. Splitter for responsive layout
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.main_view)
        self.splitter.addWidget(self.sidebar)

        # Initial sizing (65% for camera, 35% for sidebar)
        self.splitter.setSizes([700, 300])
        self.splitter.setStretchFactor(0, 3)  # Camera view stretches 3x more
        self.splitter.setStretchFactor(1, 1)

        main_layout.addWidget(self.splitter)

    def _create_camera_view(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(15, 15, 15, 15)

        # Camera Frame (Fixed 4:3 ratio based on width for video)
        self.camera_frame = QFrame()
        self.camera_frame.setObjectName("CameraFrame")
        self.camera_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        camera_layout = QGridLayout(self.camera_frame)
        camera_layout.setContentsMargins(0, 0, 0, 0)

        self.camera_label = QLabel("Click 'Start Detection' to begin")
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camera_label.setStyleSheet("color: white; font-size: 16px;")

        # Add the label to the center of the frame
        camera_layout.addWidget(self.camera_label, 0, 0)

        layout.addWidget(self.camera_frame, 1)  # Stretch factor of 1

        # Control Row
        control_row = QHBoxLayout()

        self.start_button = QPushButton("▶️ Start Detection")
        self.start_button.clicked.connect(self.toggle_detection)

        self.toggle_sidebar_button = QPushButton("☰ Hide Sidebar")
        self.toggle_sidebar_button.clicked.connect(self.toggle_sidebar)

        control_row.addWidget(self.start_button, 1)
        control_row.addWidget(self.toggle_sidebar_button)

        layout.addLayout(control_row)

        return widget

    def _create_sidebar(self):
        sidebar = QWidget()
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(15, 15, 15, 15)
        sidebar.setMinimumWidth(250)
        sidebar.setMaximumWidth(400)

        # Prediction Output
        self.prediction_label = QLabel("Ready")
        self.prediction_label.setObjectName("PredictionLabel")
        self.prediction_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.prediction_label.setWordWrap(True)
        sidebar_layout.addWidget(self.prediction_label)

        # Settings Group
        settings_group = QGroupBox("Detection Settings")
        settings_layout = QVBoxLayout(settings_group)

        self.camera_combo = QComboBox()
        self.camera_combo.addItem("Camera 0", 0)
        self.camera_combo.addItem("Camera 1", 1)
        self.camera_combo.addItem("Camera 2", 2)
        settings_layout.addWidget(QLabel("Select Camera:"))
        settings_layout.addWidget(self.camera_combo)

        sidebar_layout.addWidget(settings_group)

        # History Group
        history_group = QGroupBox("Translation History")
        history_layout = QVBoxLayout(history_group)

        self.history_text = QTextEdit()
        self.history_text.setReadOnly(True)
        self.history_text.setText("History will appear here...")
        history_layout.addWidget(self.history_text)

        sidebar_layout.addWidget(history_group, 1)  # Stretch history to fill space

        return sidebar

    # --- Core Functionality Slots ---

    @Slot()
    def toggle_sidebar(self):
        """Toggles the visibility of the sidebar."""
        self.is_sidebar_visible = not self.is_sidebar_visible
        self.sidebar.setVisible(self.is_sidebar_visible)

        if self.is_sidebar_visible:
            self.toggle_sidebar_button.setText("☰ Hide Sidebar")
            # Restore previous stretch factors
            self.splitter.setSizes([700, 300])
        else:
            self.toggle_sidebar_button.setText("☰ Show Sidebar")
            # Maximize camera view
            self.splitter.setSizes([1000, 0])

    @Slot()
    def toggle_detection(self):
        """Starts or stops the video detection process."""
        if self.video_worker is None:
            self.start_detection()
        else:
            self.stop_detection()

    def start_detection(self):
        """Initializes and starts the worker thread."""
        cam_index = self.camera_combo.currentData()

        # 1. Initialize Worker and Thread
        self.video_worker = HandDetector(camera_index=cam_index)
        self.video_thread = QThread()
        self.video_worker.moveToThread(self.video_thread)

        # 2. Connect Signals
        self.video_worker.frame_ready.connect(self.update_camera_feed)
        self.video_worker.prediction_update.connect(self.update_prediction)

        # 3. Start
        self.video_thread.started.connect(self.video_worker.run)
        self.video_worker.finished.connect(self.video_thread.quit)
        self.video_thread.start()

        # 4. Update UI
        self.start_button.setText("⏹ Stop Detection")
        self.start_button.setStyleSheet("background-color: #e74c3c;")
        self.camera_combo.setEnabled(False)
        self.prediction_label.setText("Detection Active...")
        self.last_predicted_sign = ""
        self.last_history_sign = ""

    def stop_detection(self):
        """Stops the worker thread and cleans up."""
        if self.video_worker:
            self.video_worker.stop()
            self.video_thread.quit()
            self.video_thread.wait(2000)  # Wait up to 2 seconds for clean exit

            # Clean up references
            self.video_worker.deleteLater()
            self.video_thread.deleteLater()
            self.video_worker = None
            self.video_thread = None

        # Update UI
        self.start_button.setText("▶️ Start Detection")
        self.start_button.setStyleSheet("background-color: #3498db;")
        self.camera_combo.setEnabled(True)
        self.camera_label.setPixmap(QPixmap())  # Clear camera feed
        self.camera_label.setText("Detection Stopped")
        self.prediction_label.setText("Ready")

    @Slot(np.ndarray, str)
    def update_camera_feed(self, frame, current_prediction):
        """Updates the camera label with the processed frame."""
        if self.video_worker is None:
            return

        # Convert the BGR NumPy array to an RGB QImage
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)

        # Scale pixmap to fit the label size while maintaining aspect ratio
        label_size = self.camera_label.size()
        scaled_pixmap = pixmap.scaled(
            label_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

        self.camera_label.setPixmap(scaled_pixmap)
        self.camera_label.setText("")  # Clear the text once the video starts

    @Slot(str)
    def update_prediction(self, prediction):
        """Updates the main prediction label and history."""
        self.last_predicted_sign = prediction
        self.prediction_label.setText(prediction)

        if prediction != "No Hand Detected" and prediction != self.last_history_sign:
            current_time = time.time()
            if not hasattr(self, '_last_log_time'):
                self._last_log_time = 0

            # Log to history only after a cooldown period and if the sign is new
            if current_time - self._last_log_time > self.history_cooldown:
                timestamp = time.strftime("%H:%M:%S")
                history_entry = f"[{timestamp}] {prediction}"
                self.translation_history.append(history_entry)

                # Keep history size manageable
                if len(self.translation_history) > 50:
                    self.translation_history.pop(0)

                self.history_text.setText("\n".join(self.translation_history))

                # Scroll to bottom
                self.history_text.verticalScrollBar().setValue(
                    self.history_text.verticalScrollBar().maximum()
                )

                self._last_log_time = current_time
                self.last_history_sign = prediction

    def closeEvent(self, event):
        """Ensures the worker thread is stopped before closing."""
        self.stop_detection()
        super().closeEvent(event)


# --- 3. Main Execution ---

if __name__ == "__main__":
    # Ensure Mediapipe is initialized for use in the worker
    mp_drawing = mp.solutions.drawing_utils
    mp_hands = mp.solutions.hands

    app = QApplication(sys.argv)
    window = SignDetectorApp()
    window.show()
    sys.exit(app.exec())
