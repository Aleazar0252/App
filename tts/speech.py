import sys
import os
import asyncio
import threading
import time
import queue
import tempfile
from PySide6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout,
                               QWidget, QTextEdit, QPushButton, QComboBox, QSlider,
                               QLabel, QGroupBox, QProgressBar, QMessageBox, QSplitter)
from PySide6.QtCore import Qt, QTimer, Signal, QObject
from PySide6.QtGui import QFont, QIcon
import edge_tts
import speech_recognition as sr
import pyaudio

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
    """Asynchronous TTS worker using edge_tts with actual audio playback"""

    def __init__(self):
        super().__init__()
        self.text_queue = queue.Queue()
        self.is_running = False
        self.is_paused = False
        self.current_voice = "en-US-AriaNeural"
        self.rate = "+0%"
        self.volume = "+0%"
        self.loop = None
        self.task = None

    async def get_voices(self):
        """Get available voices from edge_tts"""
        try:
            voices = await edge_tts.list_voices()
            return voices
        except Exception as e:
            print(f"Error getting voices: {e}")
            return []

    async def speak_text(self, text):
        """Speak text using edge_tts and play audio"""
        try:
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


class SpeechApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.speech_signals = SpeechSignals()
        self.setup_ui()
        self.setup_async_tts()
        self.setup_speech_recognition()
        self.connect_signals()

        # Timers
        self.listening_timer = QTimer()
        self.listening_timer.timeout.connect(self.update_listening_indicator)
        self.listening_blink_state = False

        self.tts_queue_timer = QTimer()
        self.tts_queue_timer.timeout.connect(self.update_tts_queue_display)
        self.tts_queue_timer.start(500)

    def setup_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Speech Synthesis & Recognition App (edge_tts)")
        self.setGeometry(100, 100, 900, 700)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QVBoxLayout(central_widget)

        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Horizontal)

        # Text-to-Speech section
        tts_group = self.create_tts_section()

        # Speech-to-Text section
        stt_group = self.create_stt_section()

        splitter.addWidget(tts_group)
        splitter.addWidget(stt_group)
        splitter.setSizes([400, 400])

        main_layout.addWidget(splitter)

        # Status bar
        self.status_label = QLabel("Ready - Loading voices...")
        self.status_label.setStyleSheet("padding: 5px; background-color: #f0f0f0;")
        main_layout.addWidget(self.status_label)

    def create_tts_section(self):
        """Create Text-to-Speech section"""
        group = QGroupBox("Text-to-Speech (Microsoft Edge Voices)")
        layout = QVBoxLayout(group)

        # Text input
        self.tts_text = QTextEdit()
        self.tts_text.setPlaceholderText(
            "Enter text to convert to speech... Multiple paragraphs will be spoken continuously.")
        self.tts_text.setMinimumHeight(150)
        self.tts_text.setText("""Hello! Welcome to the Speech Synthesis application.

This is a test of the text to speech functionality.

If you can hear this, the audio playback is working correctly!

You can enter multiple paragraphs and they will be spoken continuously.""")
        layout.addWidget(self.tts_text)

        # Voice selection
        voice_layout = QHBoxLayout()
        voice_layout.addWidget(QLabel("Voice:"))
        self.voice_combo = QComboBox()
        self.voice_combo.setMinimumWidth(300)
        self.voice_combo.addItem("Loading voices...")
        voice_layout.addWidget(self.voice_combo)

        # Voice info
        self.voice_info = QLabel("")
        self.voice_info.setStyleSheet("color: #666; font-size: 10px;")
        voice_layout.addWidget(self.voice_info)

        layout.addLayout(voice_layout)

        # Controls
        controls_layout = QHBoxLayout()

        # Rate control
        controls_layout.addWidget(QLabel("Rate:"))
        self.rate_combo = QComboBox()
        self.rate_combo.addItems(["-50%", "-25%", "+0%", "+25%", "+50%", "+75%", "+100%"])
        self.rate_combo.setCurrentText("+0%")
        controls_layout.addWidget(self.rate_combo)

        # Volume control
        controls_layout.addWidget(QLabel("Volume:"))
        self.volume_combo = QComboBox()
        self.volume_combo.addItems(["-50%", "-25%", "+0%", "+25%", "+50%"])
        self.volume_combo.setCurrentText("+0%")
        controls_layout.addWidget(self.volume_combo)

        layout.addLayout(controls_layout)

        # Audio status
        audio_status_layout = QHBoxLayout()
        audio_status_layout.addWidget(QLabel("Audio:"))
        self.audio_status = QLabel("Checking audio playback...")
        self.audio_status.setStyleSheet("color: #666; font-weight: bold;")
        audio_status_layout.addWidget(self.audio_status)
        audio_status_layout.addStretch()
        layout.addLayout(audio_status_layout)

        # Queue status
        queue_layout = QHBoxLayout()
        queue_layout.addWidget(QLabel("Queue:"))
        self.queue_status = QLabel("0 items waiting")
        self.queue_status.setStyleSheet("color: #666; font-weight: bold;")
        queue_layout.addWidget(self.queue_status)
        queue_layout.addStretch()
        layout.addLayout(queue_layout)

        # Buttons
        button_layout = QHBoxLayout()

        self.speak_btn = QPushButton("Start Speaking")
        self.speak_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; font-weight: bold; }")
        self.speak_btn.clicked.connect(self.start_speaking)

        self.stop_btn = QPushButton("Stop All")
        self.stop_btn.setStyleSheet("QPushButton { background-color: #f44336; color: white; }")
        self.stop_btn.clicked.connect(self.stop_speaking)

        self.pause_btn = QPushButton("Pause")
        self.pause_btn.setStyleSheet("QPushButton { background-color: #ff9800; color: white; }")
        self.pause_btn.clicked.connect(self.toggle_pause)

        self.clear_queue_btn = QPushButton("Clear Queue")
        self.clear_queue_btn.clicked.connect(self.clear_tts_queue)

        button_layout.addWidget(self.speak_btn)
        button_layout.addWidget(self.pause_btn)
        button_layout.addWidget(self.stop_btn)
        button_layout.addWidget(self.clear_queue_btn)

        layout.addLayout(button_layout)

        # Progress bar
        self.tts_progress = QProgressBar()
        self.tts_progress.setVisible(False)
        layout.addWidget(self.tts_progress)

        # Tips
        tips_label = QLabel(
            "💡 Uses Microsoft Edge neural voices • Multiple paragraphs spoken continuously • Natural sounding speech")
        tips_label.setWordWrap(True)
        tips_label.setStyleSheet(
            "color: #666; font-style: italic; padding: 5px; background-color: #f8f9fa; border-radius: 5px;")
        layout.addWidget(tips_label)

        return group

    def create_stt_section(self):
        """Create Speech-to-Text section"""
        group = QGroupBox("Speech-to-Text")
        layout = QVBoxLayout(group)

        # Text output
        self.stt_text = QTextEdit()
        self.stt_text.setPlaceholderText("Recognized speech will appear here...")
        self.stt_text.setMinimumHeight(150)
        layout.addWidget(self.stt_text)

        # Controls
        controls_layout = QHBoxLayout()

        # Microphone selection
        controls_layout.addWidget(QLabel("Microphone:"))
        self.mic_combo = QComboBox()
        self.populate_microphones()
        controls_layout.addWidget(self.mic_combo)

        layout.addLayout(controls_layout)

        # Buttons
        button_layout = QHBoxLayout()

        self.listen_btn = QPushButton("Start Continuous Listening")
        self.listen_btn.setStyleSheet("QPushButton { background-color: #2196F3; color: white; font-weight: bold; }")
        self.listen_btn.clicked.connect(self.toggle_listening)

        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self.clear_stt_text)

        button_layout.addWidget(self.listen_btn)
        button_layout.addWidget(self.clear_btn)

        layout.addLayout(button_layout)

        # Listening indicator
        self.listening_indicator = QLabel("Not listening")
        self.listening_indicator.setAlignment(Qt.AlignCenter)
        self.listening_indicator.setStyleSheet("""
            QLabel {
                padding: 10px;
                background-color: #f44336;
                color: white;
                border-radius: 5px;
                font-weight: bold;
            }
        """)
        layout.addWidget(self.listening_indicator)

        # Tips
        tips_label = QLabel(
            "💡 Speak clearly in English for best results • Pause between sentences • Continuous listening until stopped")
        tips_label.setWordWrap(True)
        tips_label.setStyleSheet("color: #666; font-style: italic; padding: 5px;")
        layout.addWidget(tips_label)

        return group

    def setup_async_tts(self):
        """Setup asynchronous TTS with edge_tts"""
        try:
            # Create async loop in a separate thread
            self.async_loop = asyncio.new_event_loop()
            self.async_thread = threading.Thread(target=self.run_async_loop, daemon=True)
            self.async_thread.start()

            # Create TTS worker
            self.tts_worker = AsyncTTSWorker()

            # Update audio status
            if HAS_PLAYSOUND:
                self.audio_status.setText("Audio: playsound available")
                self.audio_status.setStyleSheet("color: #4CAF50; font-weight: bold;")
            elif HAS_PYGAME:
                self.audio_status.setText("Audio: pygame available")
                self.audio_status.setStyleSheet("color: #4CAF50; font-weight: bold;")
            else:
                self.audio_status.setText("Audio: No playback library found!")
                self.audio_status.setStyleSheet("color: #f44336; font-weight: bold;")

            # Start voice loading
            asyncio.run_coroutine_threadsafe(self.load_voices(), self.async_loop)

            self.is_tts_running = False

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to initialize TTS: {str(e)}")

    def run_async_loop(self):
        """Run the asyncio event loop in a separate thread"""
        asyncio.set_event_loop(self.async_loop)
        self.async_loop.run_forever()

    async def load_voices(self):
        """Load available voices asynchronously"""
        try:
            voices = await self.tts_worker.get_voices()
            # Filter for English voices for simplicity
            english_voices = [v for v in voices if v['Locale'].startswith('en-')]
            self.speech_signals.tts_voice_list_ready.emit(english_voices)
        except Exception as e:
            print(f"Error loading voices: {e}")

    def setup_speech_recognition(self):
        """Initialize speech recognition"""
        self.recognizer = sr.Recognizer()
        self.recognizer.pause_threshold = 0.8
        self.recognizer.phrase_threshold = 0.3
        self.recognizer.non_speaking_duration = 0.5

        self.is_listening = False
        self.listening_thread = None

    def connect_signals(self):
        """Connect signals to slots"""
        self.rate_combo.currentTextChanged.connect(self.on_rate_changed)
        self.volume_combo.currentTextChanged.connect(self.on_volume_changed)
        self.voice_combo.currentIndexChanged.connect(self.on_voice_changed)

        # Speech signals
        self.speech_signals.recognition_started.connect(self.on_recognition_started)
        self.speech_signals.recognition_finished.connect(self.on_recognition_finished)
        self.speech_signals.recognition_error.connect(self.on_recognition_error)
        self.speech_signals.listening_state_changed.connect(self.on_listening_state_changed)
        self.speech_signals.tts_voice_list_ready.connect(self.on_voices_loaded)
        self.speech_signals.tts_playback_error.connect(self.on_playback_error)

    def populate_microphones(self):
        """Populate microphone selection combo box"""
        self.mic_combo.clear()
        audio = pyaudio.PyAudio()

        for i in range(audio.get_device_count()):
            device_info = audio.get_device_info_by_index(i)
            if device_info['maxInputChannels'] > 0:
                self.mic_combo.addItem(device_info['name'], i)

        audio.terminate()

        if self.mic_combo.count() == 0:
            self.mic_combo.addItem("Default Microphone", 0)

    def on_voices_loaded(self, voices):
        """Handle when voices are loaded"""
        self.voice_combo.clear()
        for voice in voices:
            display_name = f"{voice['ShortName']} - {voice['Locale']}"
            self.voice_combo.addItem(display_name, voice)

        if voices:
            self.status_label.setText(f"Ready - {len(voices)} voices loaded")
            self.voice_info.setText(f"{voices[0]['Locale']} • {voices[0]['Gender']}")
            # Set the first voice as default
            if self.voice_combo.currentData():
                self.tts_worker.current_voice = self.voice_combo.currentData()['ShortName']

    def on_voice_changed(self):
        """Handle voice selection change"""
        if self.voice_combo.currentData():
            voice_data = self.voice_combo.currentData()
            self.tts_worker.current_voice = voice_data['ShortName']
            self.voice_info.setText(f"{voice_data['Locale']} • {voice_data['Gender']}")

    def on_rate_changed(self, rate):
        """Handle rate change"""
        self.tts_worker.rate = rate

    def on_volume_changed(self, volume):
        """Handle volume change"""
        self.tts_worker.volume = volume

    def start_speaking(self):
        """Start continuous speaking"""
        text = self.tts_text.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Warning", "Please enter some text to speak.")
            return

        try:
            # Clear existing queue
            self.tts_worker.clear_queue()

            # Split and add text to queue
            paragraphs = [p.strip() for p in text.split('\n') if p.strip()]
            for paragraph in paragraphs:
                self.tts_worker.add_text(paragraph)

            # Update UI
            self.speak_btn.setText("Add More Text")
            self.speak_btn.setStyleSheet("QPushButton { background-color: #2196F3; color: white; font-weight: bold; }")
            self.tts_progress.setVisible(True)
            self.tts_progress.setRange(0, 0)

            # Start TTS if not running
            if not self.is_tts_running:
                self.is_tts_running = True
                self.tts_worker.start(self.async_loop)

            self.status_label.setText(f"Speaking {len(paragraphs)} paragraphs with {self.tts_worker.current_voice}...")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to start speaking: {str(e)}")

    def add_to_queue(self):
        """Add current text to speaking queue"""
        text = self.tts_text.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Warning", "Please enter some text to add to queue.")
            return

        paragraphs = [p.strip() for p in text.split('\n') if p.strip()]
        for paragraph in paragraphs:
            self.tts_worker.add_text(paragraph)

        self.status_label.setText(f"Added {len(paragraphs)} paragraphs to queue")

    def stop_speaking(self):
        """Stop all speaking"""
        try:
            self.tts_worker.stop()
            self.tts_worker.clear_queue()
            self.is_tts_running = False
            self.speak_btn.setText("Start Speaking")
            self.speak_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; font-weight: bold; }")
            self.tts_progress.setVisible(False)
            self.pause_btn.setText("Pause")
            self.status_label.setText("Speech stopped")
        except Exception as e:
            print(f"Error stopping speech: {e}")

    def toggle_pause(self):
        """Toggle pause/resume for speaking"""
        if self.is_tts_running:
            if not self.tts_worker.is_paused:
                self.tts_worker.is_paused = True
                self.pause_btn.setText("Resume")
                self.status_label.setText("Speech paused")
            else:
                self.tts_worker.is_paused = False
                self.pause_btn.setText("Pause")
                self.status_label.setText("Speech resumed")

    def clear_tts_queue(self):
        """Clear the TTS queue"""
        self.tts_worker.clear_queue()
        self.status_label.setText("Queue cleared")

    def update_tts_queue_display(self):
        """Update the TTS queue status display"""
        if hasattr(self, 'tts_worker'):
            queue_size = self.tts_worker.get_queue_size()
            self.queue_status.setText(f"{queue_size} items waiting")

            # Update button behavior
            if self.is_tts_running:
                if self.speak_btn.text() == "Start Speaking":
                    self.speak_btn.clicked.disconnect()
                    self.speak_btn.clicked.connect(self.add_to_queue)
                    self.speak_btn.setText("Add More Text")
            else:
                if self.speak_btn.text() == "Add More Text":
                    self.speak_btn.clicked.disconnect()
                    self.speak_btn.clicked.connect(self.start_speaking)
                    self.speak_btn.setText("Start Speaking")

    def on_playback_error(self, error_message):
        """Handle audio playback errors"""
        self.status_label.setText(f"Audio error: {error_message}")

    def toggle_listening(self):
        """Toggle speech recognition"""
        if not self.is_listening:
            self.start_listening()
        else:
            self.stop_listening()

    def start_listening(self):
        """Start speech recognition in a separate thread"""
        self.is_listening = True
        self.listen_btn.setText("Stop Continuous Listening")
        self.listen_btn.setStyleSheet("QPushButton { background-color: #f44336; color: white; font-weight: bold; }")

        self.listening_timer.start(500)
        self.listening_thread = threading.Thread(target=self.continuous_listen)
        self.listening_thread.daemon = True
        self.listening_thread.start()

    def stop_listening(self):
        """Stop speech recognition"""
        self.is_listening = False
        self.listen_btn.setText("Start Continuous Listening")
        self.listen_btn.setStyleSheet("QPushButton { background-color: #2196F3; color: white; font-weight: bold; }")
        self.listening_indicator.setText("Not listening")
        self.listening_indicator.setStyleSheet("""
            QLabel {
                padding: 10px;
                background-color: #f44336;
                color: white;
                border-radius: 5px;
                font-weight: bold;
            }
        """)
        self.listening_timer.stop()

    def continuous_listen(self):
        """Continuous speech recognition"""
        self.speech_signals.recognition_started.emit()

        try:
            mic_index = self.mic_combo.currentData()
            with sr.Microphone(device_index=mic_index) as source:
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
        self.listening_blink_state = not self.listening_blink_state
        if self.listening_blink_state:
            self.listening_indicator.setText("🎤 LISTENING... Speak now!")
            self.listening_indicator.setStyleSheet("""
                QLabel {
                    padding: 10px;
                    background-color: #4CAF50;
                    color: white;
                    border-radius: 5px;
                    font-weight: bold;
                }
            """)
        else:
            self.listening_indicator.setText("🎤 LISTENING...")
            self.listening_indicator.setStyleSheet("""
                QLabel {
                    padding: 10px;
                    background-color: #45a049;
                    color: white;
                    border-radius: 5px;
                    font-weight: bold;
                }
            """)

    def clear_stt_text(self):
        """Clear speech-to-text output"""
        self.stt_text.clear()

    def on_recognition_started(self):
        """Handle recognition started"""
        self.status_label.setText("Starting continuous listening...")

    def on_recognition_finished(self, text):
        """Handle recognized speech"""
        current_text = self.stt_text.toPlainText()
        timestamp = time.strftime("%H:%M:%S")

        new_text = f"{current_text}\n[{timestamp}] {text}" if current_text else f"[{timestamp}] {text}"
        self.stt_text.setText(new_text)
        self.stt_text.verticalScrollBar().setValue(self.stt_text.verticalScrollBar().maximum())
        self.status_label.setText(f"Recognized: {text}")

    def on_recognition_error(self, error_message):
        """Handle recognition error"""
        self.status_label.setText(f"Error: {error_message}")

    def on_listening_state_changed(self, state):
        """Handle listening state change"""
        if state:
            self.status_label.setText("Continuous listening started")
        else:
            self.status_label.setText("Continuous listening stopped")

    def closeEvent(self, event):
        """Clean up when closing"""
        self.stop_listening()
        self.stop_speaking()
        if hasattr(self, 'async_loop'):
            self.async_loop.call_soon_threadsafe(self.async_loop.stop)
        event.accept()


def main():
    # Check for required dependencies
    try:
        import edge_tts
        import speech_recognition
        import pyaudio
    except ImportError as e:
        print(f"Missing required dependency: {e}")
        print("Please install: pip install edge-tts SpeechRecognition pyaudio PySide6")
        print("For audio playback, also install: pip install playsound")
        return

    # Create and run application
    app = QApplication(sys.argv)
    app.setApplicationName("Speech App (edge_tts)")

    app.setStyle('Fusion')

    window = SpeechApp()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()