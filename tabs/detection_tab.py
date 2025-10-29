from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QFrame, QHBoxLayout, QPushButton,
    QComboBox, QGroupBox, QTextEdit, QMessageBox, QGraphicsDropShadowEffect,
    QProgressBar, QSplitter, QLineEdit, QGridLayout, QListWidget, QListWidgetItem, QSizePolicy
)
from PySide6.QtCore import Qt, Slot, QThread, Signal, QObject, QTimer, QSize, QPoint, QRect
from PySide6.QtGui import QImage, QPixmap, QColor, QPainter, QBrush, QIcon
import cv2
import numpy as np
import mediapipe as mp
import time
import asyncio
import threading
import queue
import tempfile
import os
import speech_recognition as sr
import pyaudio
import traceback

# Try to import audio playback libraries
try:
    from playsound import playsound

    HAS_PLAYSOUND = True
except ImportError:
    HAS_PLAYSOUND = False
    print("playsound not available, trying pygame...")

try:
    import pygame

    HAS_PYGAME = True
    pygame.mixer.init()
except ImportError:
    HAS_PYGAME = False
    print("pygame not available, no audio playback")


class SpeechSignals(QObject):
    """Signals for speech operations"""
    recognition_started = Signal()
    recognition_finished = Signal(str)
    recognition_error = Signal(str)
    tts_started = Signal()
    tts_finished = Signal()
    tts_queue_updated = Signal(int)
    tts_voice_list_ready = Signal(list)
    listening_state_changed = Signal(bool)
    tts_playback_error = Signal(str)


class AsyncTTSWorker(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.text_queue = queue.Queue()
        self.is_running = False
        self.is_paused = False
        self.current_voice = "en-US-AriaNeural"
        self.rate = "+0%"
        self.volume = "+0%"
        self.loop = None
        self.task = None

        self.main_window = parent
        self.compact_window = None
        self.cap = None
        self.timer = None
        self.is_compact_mode = False

    async def get_voices(self):
        """Get available voices from edge_tts"""
        try:
            import edge_tts
            voices = await edge_tts.list_voices()
            return voices
        except Exception as e:
            print(f"Error getting voices: {e}")
            return []

    async def speak_text(self, text):
        """Speak text using edge_tts and play audio"""
        try:
            import edge_tts
            # Create a temporary file
            with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_file:
                temp_path = temp_file.name

            # Generate speech to file
            communicate = edge_tts.Communicate(
                text=text,
                voice=self.current_voice,
                rate=self.rate,
                volume=self.volume
            )

            await communicate.save(temp_path)

            # Play the audio file
            success = self.play_audio(temp_path)

            # Clean up temporary file
            try:
                os.unlink(temp_path)
            except:
                pass

            return success

        except Exception as e:
            print(f"TTS Error: {e}")
            return False

    def play_audio(self, file_path):
        """Play audio file using available library"""
        try:
            if HAS_PLAYSOUND:
                playsound(file_path)
                return True
            elif HAS_PYGAME:
                pygame.mixer.music.load(file_path)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)
                return True
            else:
                print(f"No audio playback available. Audio file saved at: {file_path}")
                return False
        except Exception as e:
            print(f"Audio playback error: {e}")
            return False

    async def run_tts_loop(self):
        """Main TTS loop"""
        self.is_running = True
        print("TTS loop started")

        while self.is_running:
            try:
                if self.is_paused:
                    await asyncio.sleep(0.1)
                    continue

                # Get text from queue
                try:
                    text = self.text_queue.get(timeout=0.5)
                    print(f"Speaking: {text[:50]}...")  # Debug print
                except queue.Empty:
                    await asyncio.sleep(0.1)
                    continue

                # Speak the text
                success = await self.speak_text(text)

                if success:
                    self.text_queue.task_done()
                    print("Speech completed successfully")  # Debug print
                else:
                    # Re-queue the text if failed
                    self.text_queue.put(text)
                    print("Speech failed, re-queuing")  # Debug print

                await asyncio.sleep(0.1)

            except Exception as e:
                print(f"TTS loop error: {e}")
                await asyncio.sleep(0.1)

        print("TTS loop stopped")

    def start(self, loop):
        """Start the TTS worker"""
        self.loop = loop
        self.is_running = True
        self.task = asyncio.run_coroutine_threadsafe(self.run_tts_loop(), loop)
        print("TTS worker started")

    def stop(self):
        """Stop the TTS worker"""
        self.is_running = False
        if self.task:
            self.task.cancel()
        print("TTS worker stopped")

    def add_text(self, text):
        """Add text to the queue"""
        if text.strip():
            self.text_queue.put(text.strip())
            print(f"Added text to queue: {text[:30]}...")  # Debug print

    def clear_queue(self):
        """Clear the text queue"""
        while not self.text_queue.empty():
            try:
                self.text_queue.get_nowait()
                self.text_queue.task_done()
            except queue.Empty:
                break
        print("Queue cleared")

    def get_queue_size(self):
        """Get current queue size"""
        return self.text_queue.qsize()


class CompactModeWindow(QWidget):
    closed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.detection_tab = parent
        self.setup_ui()

    def setup_ui(self):
        # Use a main splitter for better responsiveness
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setChildrenCollapsible(False)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        main_layout.addWidget(self.main_splitter)

        # ---------------- LEFT PANEL (CAMERA FEED) ----------------
        self.left_panel = QWidget()
        self.left_panel.setMinimumWidth(400)
        self.left_panel.setMaximumWidth(700)
        left_layout = QVBoxLayout(self.left_panel)
        left_layout.setContentsMargins(5, 5, 5, 5)
        left_layout.setSpacing(10)

        # Settings label
        settings_label = QLabel("Settings")
        settings_label.setStyleSheet("""
            QLabel {
                color: #0057A8;
                font-weight: bold;
                font-size: 16px;
                padding: 5px 0px;
            }
        """)
        left_layout.addWidget(settings_label)

        # Camera selection and mode selection
        settings_layout = QVBoxLayout()
        settings_layout.setContentsMargins(0, 0, 0, 0)
        settings_layout.setSpacing(10)

        # Selection row with responsive layout
        selection_row_layout = QHBoxLayout()
        selection_row_layout.setContentsMargins(0, 0, 0, 0)
        selection_row_layout.setSpacing(8)

        self.camera_combo = QComboBox()
        self.detect_cameras()
        for cam_index in self.available_cameras:
            self.camera_combo.addItem(f"📷 Camera {cam_index}", cam_index)

        self.camera_combo.setStyleSheet("""
            QComboBox {
                padding: 8px;
                border: 2px solid #E0E0E0;
                border-radius: 6px;
                font-size: 14px;
                min-width: 150px;
            }
            QComboBox:focus {
                border-color: #0057A8;
            }
            QComboBox::drop-down {
                border: none;
            }
        """)

        self.io_mode_combo = QComboBox()
        self.io_mode_combo.addItem("🎥 Detection Only", "detection")
        self.io_mode_combo.addItem("📝 Text Output", "text_output")
        self.io_mode_combo.addItem("🔊 Speech Output", "speech_output")
        self.io_mode_combo.addItem("📝🔊 Text & Speech", "both_output")
        self.io_mode_combo.addItem("🔄 Bi-directional", "bidirectional")

        self.io_mode_combo.setStyleSheet("""
            QComboBox {
                padding: 8px;
                border: 2px solid #E0E0E0;
                border-radius: 6px;
                font-size: 14px;
                min-width: 150px;
            }
            QComboBox:focus {
                border-color: #0057A8;
            }
            QComboBox::drop-down {
                border: none;
            }
        """)

        self.io_mode_combo.currentTextChanged.connect(self.on_io_mode_changed)

        # Add combos to layout with stretch factors
        selection_row_layout.addWidget(self.camera_combo, 1)
        selection_row_layout.addWidget(self.io_mode_combo, 1)
        settings_layout.addLayout(selection_row_layout)

        self.mode_description = QLabel("Real-time hand gesture detection and sign language recognition")
        self.mode_description.setStyleSheet("""
            QLabel {
                color: #666666;
                font-size: 12px;
                padding: 12px;
                background-color: #F8F9FA;
                border-radius: 6px;
                border: 1px solid #E0E0E0;
            }
        """)
        self.mode_description.setWordWrap(True)
        self.mode_description.setMinimumHeight(50)
        settings_layout.addWidget(self.mode_description)

        left_layout.addLayout(settings_layout)

        # Camera feed container - now aligned with translation container
        self.camera_container = QFrame()
        self.camera_container.setStyleSheet("""
            QFrame {
                background-color: black;
                border-radius: 8px;
                border: 2px solid #0057A8;
            }
        """)
        # Use size policy to make it responsive
        self.camera_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.camera_container.setMinimumSize(320, 240)

        camera_container_layout = QGridLayout(self.camera_container)
        camera_container_layout.setContentsMargins(2, 2, 2, 2)
        camera_container_layout.setSpacing(0)

        # Camera label (feed)
        self.camera_label = QLabel("Camera Feed")
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camera_label.setStyleSheet("""
            QLabel {
                background-color: transparent;
                color: white;
                font-size: 16px;
                border: none;
                margin: 0;
                padding: 0;
            }
        """)
        self.camera_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.camera_label.setScaledContents(True)
        camera_container_layout.addWidget(self.camera_label, 0, 0)

        # Compact button overlay
        self.compact_btn = QPushButton()
        self.compact_btn.setIcon(self.load_icon("minimize"))
        self.compact_btn.setToolTip("Compact Mode (Minimize)")
        self.compact_btn.setFixedSize(30, 30)
        self.compact_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(108, 117, 125, 180);
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: bold;
                outline: none;
                padding: 0;
            }
            QPushButton:hover {
                background-color: rgba(90, 98, 104, 200);
            }
        """)
        self.compact_btn.clicked.connect(self.toggle_compact_mode)

        btn_overlay_widget = QWidget()
        btn_overlay_widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        btn_overlay_layout = QHBoxLayout(btn_overlay_widget)
        btn_overlay_layout.setContentsMargins(0, 5, 5, 0)
        btn_overlay_layout.addStretch()
        btn_overlay_layout.addWidget(self.compact_btn)

        camera_container_layout.addWidget(btn_overlay_widget, 0, 0,
                                          Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight)

        left_layout.addWidget(self.camera_container, 1)  # Add stretch factor

        # Control buttons
        controls_layout = QHBoxLayout()
        controls_layout.setContentsMargins(5, 0, 5, 0)
        controls_layout.setSpacing(10)

        self.detect_button = QPushButton("Start Detection")
        self.detect_button.setIcon(self.load_icon("start"))
        self.detect_button.setIconSize(QSize(20, 20))
        self.detect_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 12px 20px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 14px;
                outline: none;
                text-align: left;
                padding-left: 10px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.detect_button.clicked.connect(self.toggle_detection)

        self.expand_btn = QPushButton()
        self.expand_btn.setIcon(self.load_icon("maximize"))
        self.expand_btn.setToolTip("Toggle Sidebar (Maximize View)")
        self.expand_btn.setFixedSize(40, 40)
        self.expand_btn.setStyleSheet("""
            QPushButton {
                background-color: #0057A8;
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: bold;
                font-size: 16px;
                outline: none;
            }
            QPushButton:hover {
                background-color: #004494;
            }
        """)
        self.expand_btn.clicked.connect(self.toggle_expand_view)

        controls_layout.addWidget(self.detect_button)
        controls_layout.addStretch()
        controls_layout.addWidget(self.expand_btn)

        left_layout.addLayout(controls_layout)

        self.main_splitter.addWidget(self.left_panel)

        # ---------------- RIGHT PANEL (TRANSLATION/OUTPUT) ----------------
        self.right_panel = QWidget()
        self.right_panel.setMinimumWidth(350)
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(5, 5, 5, 5)
        right_layout.setSpacing(10)

        # Translation label - aligned with Settings label
        translation_label = QLabel("Translation")
        translation_label.setStyleSheet("""
            QLabel {
                color: #0057A8;
                font-weight: bold;
                font-size: 16px;
                padding: 5px 0px;
            }
        """)
        right_layout.addWidget(translation_label)

        # Translation container - aligned with camera container
        self.translation_container = QFrame()
        self.translation_container.setStyleSheet("""
            QFrame {
                background-color: #F8F9FA;
                border-radius: 8px;
                border: 2px solid #0057A8;
            }
        """)
        self.translation_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.translation_container.setMinimumHeight(240)

        translation_container_layout = QVBoxLayout(self.translation_container)
        translation_container_layout.setContentsMargins(12, 12, 12, 12)
        translation_container_layout.setSpacing(10)

        # Prediction label
        self.prediction_label = QLabel("Ready for detection")
        self.prediction_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.prediction_label.setStyleSheet("""
            QLabel {
                background-color: #0057A8;
                color: white;
                padding: 15px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 16px;
                min-height: 50px;
                border: 1px solid #004494;
            }
        """)
        self.prediction_label.setWordWrap(True)
        translation_container_layout.addWidget(self.prediction_label)

        # History Group
        history_group = QGroupBox("Translation History")
        history_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #0057A8;
                background-color: white;
                border: 1px solid #0057A8;
                border-radius: 6px;
                margin-top: 5px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px 0 8px;
                background-color: white;
                color: #0057A8;
                font-weight: bold;
                font-size: 14px;
            }
        """)
        history_layout = QVBoxLayout(history_group)
        history_layout.setContentsMargins(10, 15, 10, 10)
        history_layout.setSpacing(10)

        self.history_text = QTextEdit("No translations yet...")
        self.history_text.setReadOnly(True)
        self.history_text.setStyleSheet("""
            QTextEdit {
                background-color: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-radius: 4px;
                padding: 8px;
                font-size: 14px;
                min-height: 120px;
            }
        """)
        history_layout.addWidget(self.history_text, 1)

        # Speech input section
        speech_input_layout = QHBoxLayout()
        speech_input_layout.setContentsMargins(0, 10, 0, 0)
        speech_input_layout.setSpacing(8)

        self.speech_input = QLineEdit()
        self.speech_input.setPlaceholderText("Speak or type text here...")
        self.speech_input.setStyleSheet("""
            QLineEdit {
                padding: 8px;
                border: 1px solid #E0E0E0;
                border-radius: 4px;
                font-size: 14px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #0057A8;
            }
        """)

        self.mic_btn = QPushButton()
        self.mic_btn.setIcon(self.load_icon("mic"))
        self.mic_btn.setToolTip("Start/Stop Speech Recognition")
        self.mic_btn.setFixedSize(40, 40)
        self.mic_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 4px;
                font-weight: bold;
                font-size: 16px;
                outline: none;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:pressed {
                background-color: #0D47A1;
            }
        """)
        self.mic_btn.clicked.connect(self.toggle_listening)

        speech_input_layout.addWidget(self.speech_input)
        speech_input_layout.addWidget(self.mic_btn)

        # TTS Buttons Layout
        tts_buttons_layout = QHBoxLayout()
        tts_buttons_layout.setContentsMargins(0, 5, 0, 0)
        tts_buttons_layout.setSpacing(8)

        self.speak_btn = QPushButton(" Speak Text")
        self.speak_btn.setIcon(self.load_icon("volume"))
        self.speak_btn.setToolTip("Convert text to speech")
        self.speak_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
                min-width: 100px;
                outline: none;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        self.speak_btn.clicked.connect(self.speak_current_text)

        self.clear_text_btn = QPushButton(" Clear")
        self.clear_text_btn.setIcon(self.load_icon("clear"))
        self.clear_text_btn.setToolTip("Clear text input")
        self.clear_text_btn.setStyleSheet("""
            QPushButton {
                background-color: #6C757D;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
                min-width: 80px;
                outline: none;
            }
            QPushButton:hover {
                background-color: #5A6268;
            }
        """)
        self.clear_text_btn.clicked.connect(self.clear_text_input)

        self.clear_tts_btn = QPushButton(" Clear Queue")
        self.clear_tts_btn.setIcon(self.load_icon("stop"))
        self.clear_tts_btn.setToolTip("Clear TTS queue")
        self.clear_tts_btn.setStyleSheet("""
            QPushButton {
                background-color: #DC3545;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
                min-width: 100px;
                outline: none;
            }
            QPushButton:hover {
                background-color: #C82333;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        self.clear_tts_btn.clicked.connect(self.clear_tts_queue)

        tts_buttons_layout.addWidget(self.speak_btn)
        tts_buttons_layout.addWidget(self.clear_text_btn)
        tts_buttons_layout.addWidget(self.clear_tts_btn)

        history_layout.addLayout(speech_input_layout)
        history_layout.addLayout(tts_buttons_layout)
        translation_container_layout.addWidget(history_group, 1)

        right_layout.addWidget(self.translation_container, 1)

        self.main_splitter.addWidget(self.right_panel)

        # Set initial splitter sizes (60% left, 40% right)
        self.main_splitter.setSizes([600, 400])

    def update_camera_frame(self, q_img):
        """Update the camera frame in compact mode while maintaining aspect ratio"""
        try:
            if not self.camera_label:
                return

            # Convert QImage to QPixmap
            pixmap = QPixmap.fromImage(q_img)

            # Get the available space in the camera label
            label_size = self.camera_label.size()

            # Scale pixmap to fit within the label while maintaining aspect ratio
            scaled_pixmap = pixmap.scaled(
                label_size.width(),
                label_size.height(),
                Qt.AspectRatioMode.KeepAspectRatio,  # Maintain aspect ratio
                Qt.TransformationMode.SmoothTransformation
            )

            self.camera_label.setPixmap(scaled_pixmap)
            self.camera_label.setText("")  # Clear text when we have an image

        except Exception as e:
            print(f"Error updating compact camera frame: {e}")

    def update_detection_status(self, is_active):
        """Update the detection status indicator"""
        if is_active:
            self.status_indicator.setStyleSheet("""
                QLabel {
                    color: #4CAF50;
                    font-size: 16px;
                    qproperty-alignment: AlignCenter;
                }
            """)
            self.status_indicator.setToolTip("Detection Active")
            self.camera_info.setText("Detection Active")
        else:
            self.status_indicator.setStyleSheet("""
                QLabel {
                    color: #ff6b6b;
                    font-size: 16px;
                    qproperty-alignment: AlignCenter;
                }
            """)
            self.status_indicator.setToolTip("Preview Mode")
            self.camera_info.setText("Preview")

    def resizeEvent(self, event):
        """Handle resize events to maintain aspect ratio"""
        super().resizeEvent(event)
        # If we have a current pixmap, update it to maintain aspect ratio
        if hasattr(self, 'current_pixmap') and self.current_pixmap:
            self.update_camera_frame_from_pixmap(self.current_pixmap)

    def update_camera_frame_from_pixmap(self, pixmap):
        """Update camera frame from existing pixmap (for resize events)"""
        if not self.camera_label:
            return

        label_size = self.camera_label.size()
        scaled_pixmap = pixmap.scaled(
            label_size.width(),
            label_size.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.camera_label.setPixmap(scaled_pixmap)

    def closeEvent(self, event):
        """Handle window close event"""
        self.closed.emit()
        event.accept()


class DetectionTab(QWidget):
    translation_updated = Signal(str)

    def __init__(self, parent=None, app_controller=None):
        super().__init__(parent)
        self.main_window = parent
        self.compact_window = None
        self.cap = None
        self.timer = None
        self.is_compact_mode = False

        self.app_controller = app_controller
        self.current_mode = "NONE"
        self.video_thread = None
        self.video_worker = None
        self.translation_history = []
        self.is_minimized = False
        self.available_cameras = []
        self.is_compact_mode = False

        self.last_prediction = ""
        self.last_prediction_time = 0
        self.prediction_cooldown = 1.0

        self.mp_hands = mp.solutions.hands.Hands(static_image_mode=False,
                                                 max_num_hands=1,
                                                 min_detection_confidence=0.5)

        self.compact_widget = None
        self.compact_camera_label = None

        self.speech_signals = SpeechSignals()
        self.is_listening = False
        self.listening_thread = None
        self.listening_timer = QTimer()
        self.listening_blink_state = False
        self.is_tts_running = False
        self.tts_queue_timer = QTimer()

        self.setup_ui()
        self.translation_updated.connect(self.on_translation_update)
        self.setup_speech_functionality()
        self.connect_speech_signals()

    # ---------------- ICON HELPER ----------------
    def load_icon(self, icon_name, size=24):
        """Load PNG icon from icons directory, with fallbacks."""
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
                    # Scale the pixmap to the desired size
                    return QIcon(pixmap.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation))
                break

        # Fallback to an empty QIcon and print warning
        print(f"⚠️ Warning: Icon '{icon_name}.png' not found in common paths. Using fallback icon or text.")
        return QIcon()

    # ---------------- UI SETUP ----------------
    def setup_ui(self):
        # Use a main splitter for better responsiveness
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setChildrenCollapsible(False)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        main_layout.addWidget(self.main_splitter)

        # ---------------- LEFT PANEL (CAMERA FEED) ----------------
        self.left_panel = QWidget()
        self.left_panel.setMinimumWidth(400)
        self.left_panel.setMaximumWidth(700)
        left_layout = QVBoxLayout(self.left_panel)
        left_layout.setContentsMargins(5, 5, 5, 5)
        left_layout.setSpacing(10)

        # Camera Settings Group
        camera_settings_group = QGroupBox("Settings")
        camera_settings_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #0057A8;
                background-color: white;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px 0 8px;
                background-color: white;
                color: #0057A8;
                font-weight: bold;
                font-size: 14px;
            }
        """)
        camera_settings_layout = QVBoxLayout(camera_settings_group)
        camera_settings_layout.setContentsMargins(12, 15, 12, 12)
        camera_settings_layout.setSpacing(10)

        # Selection row with responsive layout
        selection_row_layout = QHBoxLayout()
        selection_row_layout.setContentsMargins(0, 0, 0, 0)
        selection_row_layout.setSpacing(8)

        self.camera_combo = QComboBox()
        self.detect_cameras()
        for cam_index in self.available_cameras:
            self.camera_combo.addItem(f"📷 Camera {cam_index}", cam_index)

        self.camera_combo.setStyleSheet("""
            QComboBox {
                padding: 8px;
                border: 2px solid #E0E0E0;
                border-radius: 6px;
                font-size: 14px;
                min-width: 150px;
            }
            QComboBox:focus {
                border-color: #0057A8;
            }
            QComboBox::drop-down {
                border: none;
            }
        """)

        self.io_mode_combo = QComboBox()
        self.io_mode_combo.addItem("🎥 Detection Only", "detection")
        self.io_mode_combo.addItem("📝 Text Output", "text_output")
        self.io_mode_combo.addItem("🔊 Speech Output", "speech_output")
        self.io_mode_combo.addItem("📝🔊 Text & Speech", "both_output")
        self.io_mode_combo.addItem("🔄 Bi-directional", "bidirectional")

        self.io_mode_combo.setStyleSheet("""
            QComboBox {
                padding: 8px;
                border: 2px solid #E0E0E0;
                border-radius: 6px;
                font-size: 14px;
                min-width: 150px;
            }
            QComboBox:focus {
                border-color: #0057A8;
            }
            QComboBox::drop-down {
                border: none;
            }
        """)

        self.io_mode_combo.currentTextChanged.connect(self.on_io_mode_changed)

        # Add combos to layout with stretch factors
        selection_row_layout.addWidget(self.camera_combo, 1)
        selection_row_layout.addWidget(self.io_mode_combo, 1)
        camera_settings_layout.addLayout(selection_row_layout)

        self.mode_description = QLabel("Real-time hand gesture detection and sign language recognition")
        self.mode_description.setStyleSheet("""
            QLabel {
                color: #666666;
                font-size: 12px;
                padding: 12px;
                background-color: #F8F9FA;
                border-radius: 6px;
                border: 1px solid #E0E0E0;
            }
        """)
        self.mode_description.setWordWrap(True)
        self.mode_description.setMinimumHeight(50)
        camera_settings_layout.addWidget(self.mode_description)

        left_layout.addWidget(camera_settings_group)

        # Camera feed container with responsive sizing
        self.camera_container = QFrame()
        self.camera_container.setStyleSheet("""
            QFrame {
                background-color: black;
                border-radius: 8px;
                border: 2px solid #0057A8;
            }
        """)
        # Use size policy to make it responsive
        self.camera_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.camera_container.setMinimumSize(320, 240)

        camera_container_layout = QGridLayout(self.camera_container)
        camera_container_layout.setContentsMargins(2, 2, 2, 2)
        camera_container_layout.setSpacing(0)

        # Camera label (feed)
        self.camera_label = QLabel("Camera Feed")
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camera_label.setStyleSheet("""
            QLabel {
                background-color: transparent;
                color: white;
                font-size: 16px;
                border: none;
                margin: 0;
                padding: 0;
            }
        """)
        self.camera_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.camera_label.setScaledContents(True)
        camera_container_layout.addWidget(self.camera_label, 0, 0)

        # Compact button overlay
        self.compact_btn = QPushButton()
        self.compact_btn.setIcon(self.load_icon("minimize"))
        self.compact_btn.setToolTip("Compact Mode (Minimize)")
        self.compact_btn.setFixedSize(30, 30)
        self.compact_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(108, 117, 125, 180);
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: bold;
                outline: none; /* Keep existing outline removal */
                padding: 0;
            }
            QPushButton:hover {
                background-color: rgba(90, 98, 104, 200);
            }
        """)
        self.compact_btn.clicked.connect(self.toggle_compact_mode)

        btn_overlay_widget = QWidget()
        btn_overlay_widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        btn_overlay_layout = QHBoxLayout(btn_overlay_widget)
        btn_overlay_layout.setContentsMargins(0, 5, 5, 0)
        btn_overlay_layout.addStretch()
        btn_overlay_layout.addWidget(self.compact_btn)

        camera_container_layout.addWidget(btn_overlay_widget, 0, 0,
                                          Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight)

        left_layout.addWidget(self.camera_container, 1)  # Add stretch factor

        # Control buttons
        controls_layout = QHBoxLayout()
        controls_layout.setContentsMargins(5, 0, 5, 0)
        controls_layout.setSpacing(10)

        self.detect_button = QPushButton("Start Detection")
        self.detect_button.setIcon(self.load_icon("start"))
        self.detect_button.setIconSize(QSize(20, 20))
        self.detect_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 12px 20px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 14px;
                outline: none; /* Keep existing outline removal */
                text-align: left;
                padding-left: 10px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.detect_button.clicked.connect(self.toggle_detection)

        self.expand_btn = QPushButton()
        self.expand_btn.setIcon(self.load_icon("maximize"))
        self.expand_btn.setToolTip("Toggle Sidebar (Maximize View)")
        self.expand_btn.setFixedSize(40, 40)
        self.expand_btn.setStyleSheet("""
            QPushButton {
                background-color: #0057A8;
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: bold;
                font-size: 16px;
                outline: none; /* Keep existing outline removal */
            }
            QPushButton:hover {
                background-color: #004494;
            }
        """)
        self.expand_btn.clicked.connect(self.toggle_expand_view)

        controls_layout.addWidget(self.detect_button)
        controls_layout.addStretch()
        controls_layout.addWidget(self.expand_btn)

        left_layout.addLayout(controls_layout)

        self.main_splitter.addWidget(self.left_panel)

        # ---------------- RIGHT PANEL (TRANSLATION/OUTPUT) ----------------
        self.right_panel = QWidget()
        self.right_panel.setMinimumWidth(350)
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(5, 5, 5, 5)
        right_layout.setSpacing(10)

        # Prediction label
        self.prediction_label = QLabel("Ready for detection")
        self.prediction_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.prediction_label.setStyleSheet("""
            QLabel {
                background-color: #0057A8;
                color: white;
                padding: 15px;
                border-radius: 8px;
                font-weight: bold;
                font-size: 16px;
                min-height: 50px;
                border: 2px solid #004494;
            }
        """)
        self.prediction_label.setWordWrap(True)
        right_layout.addWidget(self.prediction_label)

        # History Group
        history_group = QGroupBox("Translation History")
        history_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #0057A8;
                background-color: white;
                border: 2px solid #0057A8;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px 0 8px;
                background-color: white;
                color: #0057A8;
                font-weight: bold;
                font-size: 14px;
            }
        """)
        history_layout = QVBoxLayout(history_group)
        history_layout.setContentsMargins(10, 15, 10, 10)
        history_layout.setSpacing(10)

        self.history_text = QTextEdit("No translations yet...")
        self.history_text.setReadOnly(True)
        self.history_text.setStyleSheet("""
            QTextEdit {
                background-color: #F8F9FA;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 10px;
                font-size: 14px;
                min-height: 150px;
            }
        """)
        history_layout.addWidget(self.history_text, 1)

        # Speech input section
        speech_input_layout = QHBoxLayout()
        speech_input_layout.setContentsMargins(0, 10, 0, 0)
        speech_input_layout.setSpacing(8)

        self.speech_input = QLineEdit()
        self.speech_input.setPlaceholderText("Speak or type text here...")
        self.speech_input.setStyleSheet("""
            QLineEdit {
                padding: 8px;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border-color: #0057A8;
            }
        """)

        self.mic_btn = QPushButton()
        self.mic_btn.setIcon(self.load_icon("mic"))
        self.mic_btn.setToolTip("Start/Stop Speech Recognition")
        self.mic_btn.setFixedSize(40, 40)
        self.mic_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: bold;
                font-size: 16px;
                outline: none; /* Keep existing outline removal */
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:pressed {
                background-color: #0D47A1;
            }
        """)
        self.mic_btn.clicked.connect(self.toggle_listening)

        speech_input_layout.addWidget(self.speech_input)
        speech_input_layout.addWidget(self.mic_btn)

        # TTS Buttons Layout
        tts_buttons_layout = QHBoxLayout()
        tts_buttons_layout.setContentsMargins(0, 5, 0, 0)
        tts_buttons_layout.setSpacing(8)

        self.speak_btn = QPushButton(" Speak Text")
        self.speak_btn.setIcon(self.load_icon("volume"))
        self.speak_btn.setToolTip("Convert text to speech")
        self.speak_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 12px;
                min-width: 100px;
                outline: none; /* ADDED: Remove outline */
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        self.speak_btn.clicked.connect(self.speak_current_text)

        self.clear_text_btn = QPushButton(" Clear")
        self.clear_text_btn.setIcon(self.load_icon("clear"))
        self.clear_text_btn.setToolTip("Clear text input")
        self.clear_text_btn.setStyleSheet("""
            QPushButton {
                background-color: #6C757D;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 12px;
                min-width: 80px;
                outline: none; /* ADDED: Remove outline */
            }
            QPushButton:hover {
                background-color: #5A6268;
            }
        """)
        self.clear_text_btn.clicked.connect(self.clear_text_input)

        self.clear_tts_btn = QPushButton(" Clear Queue")
        self.clear_tts_btn.setIcon(self.load_icon("stop"))
        self.clear_tts_btn.setToolTip("Clear TTS queue")
        self.clear_tts_btn.setStyleSheet("""
            QPushButton {
                background-color: #DC3545;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 12px;
                min-width: 100px;
                outline: none; /* ADDED: Remove outline */
            }
            QPushButton:hover {
                background-color: #C82333;
            }
            QPushButton:disabled {
                background-color: #CCCCCC;
            }
        """)
        self.clear_tts_btn.clicked.connect(self.clear_tts_queue)

        tts_buttons_layout.addWidget(self.speak_btn)
        tts_buttons_layout.addWidget(self.clear_text_btn)
        tts_buttons_layout.addWidget(self.clear_tts_btn)

        history_layout.addLayout(speech_input_layout)
        history_layout.addLayout(tts_buttons_layout)
        right_layout.addWidget(history_group, 1)

        self.main_splitter.addWidget(self.right_panel)

        # Set initial splitter sizes (60% left, 40% right)
        self.main_splitter.setSizes([600, 400])

    # ---------------- TEXT-TO-SPEECH BUTTON FUNCTIONS ----------------
    def speak_current_text(self):
        """Convert the current text in the speech input to speech"""
        text = self.speech_input.text().strip()
        if not text:
            QMessageBox.information(self, "No Text", "Please enter some text to speak.")
            return

        self.synthesize_speech(text)
        self.speak_btn.setEnabled(False)
        QTimer.singleShot(2000, lambda: self.speak_btn.setEnabled(True))  # Re-enable after 2 seconds

    def clear_text_input(self):
        """Clear the speech input field"""
        self.speech_input.clear()

    def clear_tts_queue(self):
        """Clear the TTS queue"""
        if hasattr(self, 'tts_worker'):
            self.tts_worker.clear_queue()
            self.prediction_label.setText("TTS queue cleared")
            self.clear_tts_btn.setEnabled(False)
            QTimer.singleShot(2000, lambda: self.clear_tts_btn.setEnabled(True))  # Re-enable after 2 seconds

    # ---------------- SPEECH FUNCTIONALITY ----------------
    def setup_speech_functionality(self):
        try:
            self.recognizer = sr.Recognizer()
            self.recognizer.pause_threshold = 0.8
            self.recognizer.phrase_threshold = 0.3
            self.recognizer.non_speaking_duration = 0.5

            self.setup_async_tts()

            self.listening_timer.timeout.connect(self.update_listening_indicator)
            self.tts_queue_timer.timeout.connect(self.update_tts_queue_display)
            self.tts_queue_timer.start(500)

        except Exception as e:
            print(f"Error setting up speech functionality: {e}")

    def setup_async_tts(self):
        try:
            self.async_loop = asyncio.new_event_loop()
            self.async_thread = threading.Thread(target=self.run_async_loop, daemon=True)
            self.async_thread.start()

            self.tts_worker = AsyncTTSWorker()

            asyncio.run_coroutine_threadsafe(self.load_voices(), self.async_loop)

        except Exception as e:
            print(f"Failed to initialize TTS: {str(e)}")

    def run_async_loop(self):
        asyncio.set_event_loop(self.async_loop)
        self.async_loop.run_forever()

    async def load_voices(self):
        try:
            voices = await self.tts_worker.get_voices()
            english_voices = [v for v in voices if v['Locale'].startswith('en-')]
            self.speech_signals.tts_voice_list_ready.emit(english_voices)
        except Exception as e:
            print(f"Error loading voices: {e}")

    def connect_speech_signals(self):
        self.speech_signals.recognition_started.connect(self.on_recognition_started)
        self.speech_signals.recognition_finished.connect(self.on_recognition_finished)
        self.speech_signals.recognition_error.connect(self.on_recognition_error)
        self.speech_signals.listening_state_changed.connect(self.on_listening_state_changed)
        self.speech_signals.tts_voice_list_ready.connect(self.on_voices_loaded)
        self.speech_signals.tts_playback_error.connect(self.on_playback_error)

    def toggle_listening(self):
        """Toggle speech recognition"""
        if not self.is_listening:
            self.start_listening()
        else:
            self.stop_listening()

    def start_listening(self):
        """Start speech recognition in a separate thread"""
        self.is_listening = True
        # Change icon to indicate listening/recording
        self.mic_btn.setIcon(self.load_icon("mic_active"))
        self.mic_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: bold;
                font-size: 16px;
                outline: none;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
        """)
        self.mic_btn.setToolTip("Stop Listening")

        # Start blinking indicator
        self.listening_timer.start(500)
        self.listening_thread = threading.Thread(target=self.continuous_listen)
        self.listening_thread.daemon = True
        self.listening_thread.start()

    def stop_listening(self):
        """Stop speech recognition"""
        self.is_listening = False
        # Restore default icon
        self.mic_btn.setIcon(self.load_icon("mic"))
        self.mic_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: bold;
                font-size: 16px;
                outline: none;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        self.mic_btn.setToolTip("Start Speech Recognition")
        self.listening_timer.stop()

    def continuous_listen(self):
        self.speech_signals.recognition_started.emit()
        try:
            with sr.Microphone(device_index=0) as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                self.speech_signals.recognition_finished.emit("Ready! Start speaking...")
                while self.is_listening:
                    try:
                        audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
                        text = self.recognizer.recognize_google(audio)
                        if text.strip():
                            self.speech_signals.recognition_finished.emit(text)
                    except sr.WaitTimeoutError:
                        continue
                    except sr.UnknownValueError:
                        continue
                    except sr.RequestError as e:
                        self.speech_signals.recognition_error.emit(f"Service error: {str(e)}")
                        time.sleep(1)
        except Exception as e:
            self.speech_signals.recognition_error.emit(f"Microphone error: {str(e)}")

    def update_listening_indicator(self):
        """Update listening indicator with blinking effect"""
        pass

    def on_recognition_started(self):
        self.speech_input.setPlaceholderText("Listening...")

    def on_recognition_finished(self, text):
        if text == "Ready! Start speaking...":
            return
        self.speech_input.setText(text)
        current_time = time.time()
        if text and text != "No Hand Detected":
            timestamp = time.strftime("%H:%M:%S")
            history_entry = f"[{timestamp}] Speech: {text}"
            self.translation_history.append(history_entry)
            if len(self.translation_history) > 20:
                self.translation_history.pop(0)
            self.history_text.setText("\n".join(self.translation_history))
            self.history_text.verticalScrollBar().setValue(
                self.history_text.verticalScrollBar().maximum()
            )

    def on_recognition_error(self, error_message):
        print(f"Recognition error: {error_message}")
        self.speech_input.setPlaceholderText("Error: " + error_message)

    def on_listening_state_changed(self, state):
        pass

    def on_voices_loaded(self, voices):
        pass

    def on_playback_error(self, error_message):
        print(f"Audio playback error: {error_message}")

    # ---------------- INPUT/OUTPUT MODE HANDLING ----------------
    def on_io_mode_changed(self, text):
        mode_data = self.io_mode_combo.currentData()
        mode_descriptions = {
            "detection": "🎥 Detection Only - Real-time hand gesture detection and sign language recognition",
            "text_output": "📝 Text Output - Convert detected signs to text display with translation history",
            "speech_output": "🔊 Speech Output - Convert detected signs to speech synthesis",
            "both_output": "📝🔊 Text & Speech - Combined text display and speech synthesis output",
            "bidirectional": "🔄 Bi-directional - Full two-way communication (sign-to-text and text-to-sign)"
        }
        self.mode_description.setText(mode_descriptions.get(mode_data, "Select a mode to begin"))

    def toggle_expand_view(self):
        """Toggles the main application sidebar visibility and updates the button icon."""
        if self.app_controller and hasattr(self.app_controller, 'toggle_sidebar'):

            # 1. Call the controller's method to toggle the sidebar
            self.app_controller.toggle_sidebar()

            # 2. Update the button's UI based on the new sidebar state
            # The fixed width of the left panel and the stretching of the right panel
            # ensure the right panel takes up the newly available space.
            if self.app_controller.is_sidebar_hidden:
                # Sidebar is now hidden -> button suggests 'Show Sidebar' (using maximize icon)
                self.expand_btn.setIcon(self.load_icon("maximize"))
                self.expand_btn.setToolTip("Show Sidebar (Restore View)")
            else:
                # Sidebar is now visible -> button suggests 'Hide Sidebar' (using minimize icon)
                self.expand_btn.setIcon(self.load_icon("minimize"))
                self.expand_btn.setToolTip("Hide Sidebar (Maximize View)")

        self.updateGeometry()

    # ---------------- DETECTION LOGIC ----------------
    def toggle_detection(self):
        if self.current_mode == "INFERENCE":
            self.stop_video_stream()
            self.detect_button.setText("Start Detection")
            self.detect_button.setIcon(self.load_icon("start"))
            self.detect_button.setStyleSheet("""
                QPushButton {
                    background-color: #28a745;
                    color: white;
                    border: none;
                    padding: 12px 20px;
                    border-radius: 6px;
                    font-weight: bold;
                    font-size: 14px;
                    outline: none;
                    text-align: left;
                    padding-left: 10px;
                }
                QPushButton:hover {
                    background-color: #218838;
                }
            """)
            self.prediction_label.setText("Detection stopped")
            # Update compact window status
            if self.compact_window:
                self.compact_window.update_detection_status(False)
        else:
            if not self.app_controller.model:
                QMessageBox.warning(self, "No Model", "Please train a model first before starting detection.")
                return
            self.start_detection_mode()
            self.detect_button.setText("Stop Detection")
            self.detect_button.setIcon(
                self.load_icon("stop"))
            self.detect_button.setStyleSheet("""
                QPushButton {
                    background-color: #dc3545;
                    color: white;
                    border: none;
                    padding: 12px 20px;
                    border-radius: 6px;
                    font-weight: bold;
                    font-size: 14px;
                    outline: none;
                    text-align: left;
                    padding-left: 10px;
                }
                QPushButton:hover {
                    background-color: #c82333;
                }
            """)
            self.prediction_label.setText("Starting detection...")
            # Update compact window status
            if self.compact_window:
                self.compact_window.update_detection_status(True)

    def start_detection_mode(self):
        self.stop_video_stream()
        cam_index = self.camera_combo.currentData()
        self.current_mode = "INFERENCE"
        self.start_video_stream(cam_index)

    def start_video_stream(self, cam_index):
        if self.cap is not None:
            self.cap.release()
        self.cap = cv2.VideoCapture(cam_index)
        if not self.cap.isOpened():
            QMessageBox.critical(self, "Camera Error", f"Failed to open camera {cam_index}")
            self.current_mode = "NONE"
            return
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(30)

    def stop_video_stream(self):
        if self.timer is not None:
            self.timer.stop()
            self.timer = None
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.current_mode = "NONE"
        self.camera_label.clear()
        self.camera_label.setText("Camera Feed")

    def update_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            return
        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.mp_hands.process(rgb_frame)

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                self.draw_landmarks(rgb_frame, hand_landmarks)
                if self.current_mode == "INFERENCE" and self.app_controller.model:
                    self.run_inference(hand_landmarks)
        else:
            current_time = time.time()
            if current_time - self.last_prediction_time > self.prediction_cooldown:
                self.last_prediction = "No Hand Detected"
                self.last_prediction_time = current_time
                self.prediction_label.setText(self.last_prediction)

        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        q_img = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)

        # Update main camera label
        self.camera_label.setPixmap(QPixmap.fromImage(q_img).scaled(
            self.camera_label.width(),
            self.camera_label.height(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        ))

        # Update compact window if active
        if self.is_compact_mode and self.compact_window and self.compact_window.isVisible():
            self.compact_window.update_camera_frame(q_img)

    def draw_landmarks(self, image, landmarks):
        h, w, _ = image.shape
        for landmark in landmarks.landmark:
            x, y = int(landmark.x * w), int(landmark.y * h)
            cv2.circle(image, (x, y), 5, (255, 0, 0), -1)

    def run_inference(self, landmarks):
        current_time = time.time()
        if current_time - self.last_prediction_time < self.prediction_cooldown:
            return

        try:
            landmarks_array = np.array([[lm.x, lm.y, lm.z] for lm in landmarks.landmark]).flatten()
            if len(landmarks_array) != 63:
                return

            # Get prediction probabilities
            prediction_proba = self.app_controller.model.predict_proba([landmarks_array])[0]
            predicted_class_index = np.argmax(prediction_proba)
            confidence = prediction_proba[predicted_class_index]

            # Get the class label from the model
            if hasattr(self.app_controller.model, 'classes_'):
                predicted_class = self.app_controller.model.classes_[predicted_class_index]
            else:
                # Fallback if classes_ attribute doesn't exist
                predicted_class = f"Class_{predicted_class_index}"

            if confidence > 0.7:
                self.last_prediction = str(predicted_class)
                self.last_prediction_time = current_time
                self.prediction_label.setText(f"{predicted_class} ({confidence:.2f})")
                self.translation_updated.emit(str(predicted_class))
            else:
                self.last_prediction = "Low Confidence"
                self.last_prediction_time = current_time
                self.prediction_label.setText(self.last_prediction)

        except Exception as e:
            print(f"Inference error: {e}")
            import traceback
            traceback.print_exc()

    def detect_cameras(self):
        """Detect available cameras without turning on the LED unnecessarily."""
        self.available_cameras = []
        for i in range(3):
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)  # Use DirectShow to reduce LED activation
            if cap is not None and cap.isOpened():
                self.available_cameras.append(i)
            if cap:
                cap.release()

    @Slot(str)
    def on_translation_update(self, text):
        if text and text != "No Hand Detected":
            timestamp = time.strftime("%H:%M:%S")
            history_entry = f"[{timestamp}] {text}"
            self.translation_history.append(history_entry)
            if len(self.translation_history) > 20:
                self.translation_history.pop(0)
            self.history_text.setText("\n".join(self.translation_history))
            self.history_text.verticalScrollBar().setValue(
                self.history_text.verticalScrollBar().maximum()
            )

            # Handle TTS based on mode
            mode = self.io_mode_combo.currentData()
            if mode in ["speech_output", "both_output"]:
                self.synthesize_speech(text)

    def synthesize_speech(self, text):
        """Add text to TTS queue"""
        if hasattr(self, 'tts_worker'):
            self.tts_worker.add_text(text)
            print(f"Added to TTS queue: {text}")

    def update_tts_queue_display(self):
        """Update TTS queue status display"""
        if hasattr(self, 'tts_worker'):
            queue_size = self.tts_worker.get_queue_size()
            if queue_size > 0:
                self.prediction_label.setText(f"TTS Queue: {queue_size} items")
            elif self.last_prediction:
                self.prediction_label.setText(self.last_prediction)

    # ---------------- COMPACT MODE FUNCTIONS ----------------
    def toggle_compact_mode(self):
        """Toggle between normal and compact camera view."""
        if not self.is_compact_mode:
            # === Enter Compact Mode ===
            self.is_compact_mode = True

            # Create floating compact camera window using CompactModeWindow class
            self.compact_window = CompactModeWindow(self)
            self.compact_window.setFixedSize(320, 280)  # Fixed size for 9:1 ratio
            self.compact_window.setWindowFlags(
                Qt.WindowType.WindowStaysOnTopHint |
                Qt.WindowType.FramelessWindowHint |
                Qt.WindowType.Tool
            )
            self.compact_window.closed.connect(self.on_compact_window_closed)

            # Position in lower-right corner of screen with some margin
            screen_geometry = self.screen().availableGeometry()
            x = screen_geometry.width() - self.compact_window.width() - 20
            y = screen_geometry.height() - self.compact_window.height() - 20
            self.compact_window.move(x, y)

            self.compact_window.show()

            # Update detection status
            self.compact_window.update_detection_status(self.current_mode == "INFERENCE")

            # Start preview camera if not in detection mode
            if self.current_mode != "INFERENCE":
                self.start_compact_camera()

            # Update the compact button tooltip and icon
            self.compact_btn.setToolTip("Close Compact View")
            self.compact_btn.setIcon(self.load_icon("maximize"))

        else:
            # === Exit Compact Mode ===
            self.is_compact_mode = False

            # Stop compact camera preview if running
            self.stop_compact_camera()

            # Close compact window
            if self.compact_window:
                self.compact_window.close()
                self.compact_window = None

            # Update the compact button tooltip and icon
            self.compact_btn.setToolTip("Compact Mode (Floating View)")
            self.compact_btn.setIcon(self.load_icon("minimize"))

    def start_compact_camera(self):
        """Start camera feed specifically for compact mode preview."""
        if self.current_mode != "INFERENCE":
            try:
                cam_index = self.camera_combo.currentData()
                self.compact_cap = cv2.VideoCapture(cam_index)
                if self.compact_cap.isOpened():
                    self.compact_timer = QTimer()
                    self.compact_timer.timeout.connect(self.update_compact_frame)
                    self.compact_timer.start(30)
                    if self.compact_window:
                        self.compact_window.camera_label.setText("Camera preview...")
                else:
                    if self.compact_window:
                        self.compact_window.camera_label.setText("Camera unavailable")
            except Exception as e:
                print(f"Error starting compact camera: {e}")
                if self.compact_window:
                    self.compact_window.camera_label.setText("Camera error")

    def stop_compact_camera(self):
        """Stop compact mode camera feed."""
        if hasattr(self, 'compact_timer') and self.compact_timer:
            self.compact_timer.stop()
            self.compact_timer = None
        if hasattr(self, 'compact_cap') and self.compact_cap:
            self.compact_cap.release()
            self.compact_cap = None

    def update_compact_frame(self):
        """Update compact window with camera frame (used for preview mode)."""
        if (hasattr(self, 'compact_cap') and self.compact_cap and
                self.compact_cap.isOpened() and hasattr(self, 'compact_window') and
                self.compact_window and hasattr(self.compact_window, 'camera_label') and
                self.compact_window.camera_label):
            try:
                ret, frame = self.compact_cap.read()
                if ret:
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    h, w, ch = frame.shape
                    bytes_per_line = ch * w
                    q_img = QImage(frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)

                    # Use the proper aspect ratio preserving method
                    self.compact_window.update_camera_frame(q_img)
            except Exception as e:
                print(f"Error updating compact frame: {e}")

    def on_compact_window_closed(self):
        """Handle compact window being closed"""
        self.is_compact_mode = False
        self.stop_compact_camera()
        self.compact_window = None
        # Update the compact button tooltip and icon
        self.compact_btn.setToolTip("Compact Mode (Floating View)")
        self.compact_btn.setIcon(self.load_icon("minimize"))

    def closeEvent(self, event):
        """Cleanup when closing the application"""
        self.stop_video_stream()
        if hasattr(self, 'tts_worker'):
            self.tts_worker.stop()
        if hasattr(self, 'async_loop'):
            self.async_loop.call_soon_threadsafe(self.async_loop.stop)
        event.accept()