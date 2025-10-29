import sys
import io
import os
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFileDialog, QFrame, QMessageBox, QComboBox
)
from PySide6.QtGui import QPixmap, Qt, QIcon, QFont
from PySide6.QtCore import QSize, Signal, QThread, Slot

# --- Try to import external dependencies ---
try:
    # Import new_session required for single model load
    from rembg import remove, new_session
    from PIL import Image

    HAS_REMBG = True
except ImportError:
    HAS_REMBG = False
    print("WARNING: 'rembg' or 'Pillow' not installed. Only UI will be visible.")


# --- 1. Worker Thread for Background Removal (to prevent UI freezing) ---

class RemoverWorker(QThread):
    """Handles the heavy background removal task in a separate thread."""
    # Signal now emits QPixmap for display AND the processed PNG bytes for saving
    processing_done = Signal(QPixmap, bytes)
    error_occurred = Signal(str)

    # UPDATED: Worker now takes the pre-loaded rembg session object
    def __init__(self, input_image_bytes, rembg_session, model_name):
        super().__init__()
        self.input_image_bytes = input_image_bytes
        self.rembg_session = rembg_session
        self.model_name = model_name  # Keep model name for error reporting

    def run(self):
        if not HAS_REMBG:
            self.error_occurred.emit(
                "Dependency Error: 'rembg' or 'Pillow' libraries are missing. Cannot process image.")
            return

        if self.rembg_session is None:
            self.error_occurred.emit(
                "Model Error: The background removal model failed to load. Please check rembg dependencies.")
            return

        try:
            # Open image from bytes
            input_image = Image.open(io.BytesIO(self.input_image_bytes))

            # --- FIX: Use the session object to perform removal (faster and avoids the argument conflict) ---
            # Using 'session=' avoids the 'multiple values for model' error by changing the call signature.
            output_image = remove(input_image, session=self.rembg_session)

            # Save the processed image to a byte array (PNG preserves transparency)
            byte_arr = io.BytesIO()
            output_image.save(byte_arr, format='PNG')
            processed_png_bytes = byte_arr.getvalue()

            # Convert the bytes to QPixmap for display
            qimg = QPixmap()
            qimg.loadFromData(processed_png_bytes)

            # Emit the QPixmap for UI and the raw bytes for saving
            self.processing_done.emit(qimg, processed_png_bytes)

        except Exception as e:
            # Catch and report any runtime errors
            self.error_occurred.emit(f"An error occurred during removal (Model: {self.model_name}): {e}")


# --- 2. Main Application UI ---

class BgRemoverApp(QWidget):
    # Store the rembg session here, loaded only once
    REM_BG_SESSION = None

    def __init__(self):
        super().__init__()
        # Initial model setup, only run if rembg is available
        if HAS_REMBG:
            self.current_model = "u2net"  # Default model
            self._load_rembg_session(self.current_model)

        self.setWindowTitle("AI Background Remover")
        self.setMinimumSize(800, 600)
        self.processed_pixmap = None
        self.processed_png_bytes = None
        self.input_bytes = None
        self.current_worker = None
        self.setup_styles()
        self.setup_ui()

    def _load_rembg_session(self, model_name):
        """Loads or reloads the rembg model session."""
        try:
            # Use new_session to load the model just once
            BgRemoverApp.REM_BG_SESSION = new_session(model_name)
            self.current_model = model_name
            print(f"Rembg session loaded successfully with model: {model_name}")
        except Exception as e:
            BgRemoverApp.REM_BG_SESSION = None
            QMessageBox.critical(self, "Model Load Error", f"Failed to load rembg model '{model_name}': {e}")
            print(f"Error loading rembg model: {e}")

    def setup_styles(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #f0f4f8; /* Light background */
                color: #2c3e50; /* Dark text */
                font-family: 'Inter', sans-serif;
            }
            QPushButton {
                background-color: #3498db; /* Blue button */
                color: white;
                border: none;
                padding: 12px 25px;
                border-radius: 8px;
                font-size: 16px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton#SaveButton {
                background-color: #2ecc71; /* Green for Save */
            }
            QPushButton#SaveButton:hover {
                background-color: #27ae60;
            }
            QFrame {
                border: 2px dashed #bdc3c7; /* Dashed border for visual separation */
                border-radius: 10px;
                background-color: white;
            }
            QLabel {
                font-size: 14px;
                color: #7f8c8d;
                padding: 10px;
            }
            QComboBox {
                padding: 8px;
                border: 1px solid #bdc3c7;
                border-radius: 6px;
                font-size: 14px;
                min-width: 150px;
            }
        """)

    def setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(20)

        # Title Label
        title_label = QLabel("Instant Background Removal")
        title_label.setFont(QFont("Inter", 24, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: #34495e;")
        self.main_layout.addWidget(title_label)

        # Image Display Area (Horizontal Split)
        display_area = QHBoxLayout()

        # --- Original Image Frame ---
        self.original_frame = QFrame()
        self.original_frame.setLayout(QVBoxLayout())
        self.original_label = QLabel("Original Image")
        self.original_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.original_label.setStyleSheet("border: none;")
        self.original_frame.layout().addWidget(self.original_label)
        self.original_frame.layout().setContentsMargins(10, 10, 10, 10)
        display_area.addWidget(self.original_frame)

        # --- Processed Image Frame (Added Checkerboard Background for Transparency) ---
        self.processed_frame = QFrame()
        self.processed_frame.setLayout(QVBoxLayout())
        self.processed_label = QLabel("Processed Image (Transparent Background)")
        self.processed_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.processed_label.setStyleSheet(
            "border: none; background-color: #eee; "
            "background-image: repeating-linear-gradient(45deg, #ccc 25%, transparent 25%, transparent 75%, #ccc 75%, #ccc), "
            "repeating-linear-gradient(45deg, #ccc 25%, #fff 25%, #fff 75%, #ccc 75%, #ccc);"
            "background-size: 20px 20px; background-position: 0 0, 10px 10px;"
        )
        self.processed_frame.layout().addWidget(self.processed_label)
        self.processed_frame.layout().setContentsMargins(10, 10, 10, 10)
        display_area.addWidget(self.processed_frame)

        self.main_layout.addLayout(display_area, 1)  # Set stretch factor to 1

        # --- Control Buttons ---
        control_layout = QHBoxLayout()
        control_layout.setSpacing(15)

        # Model Selection Combobox
        self.model_combo = QComboBox()
        self.model_combo.addItem("Standard Quality (u2net)", "u2net")
        self.model_combo.addItem("Faster (u2netp)", "u2netp")
        self.model_combo.addItem("Fastest/Lighter (u2net_lite)", "u2net_lite")
        self.model_combo.setToolTip("Select a lighter model for faster processing.")

        # Connect signal to handler for reloading the model
        # Use currentIndexChanged to get the index for reliable data retrieval
        self.model_combo.currentIndexChanged.connect(self.on_model_changed)

        control_layout.addWidget(QLabel("Model:"))
        control_layout.addWidget(self.model_combo)

        self.upload_btn = QPushButton("📂 Upload Image")
        self.upload_btn.clicked.connect(self.upload_image)
        control_layout.addWidget(self.upload_btn)

        self.save_btn = QPushButton("💾 Save Image")
        self.save_btn.setObjectName("SaveButton")
        self.save_btn.setEnabled(False)
        control_layout.addWidget(self.save_btn)
        # Connect save button last to ensure all member variables are initialized
        self.save_btn.clicked.connect(self.save_image)

        self.main_layout.addLayout(control_layout)

        if not HAS_REMBG:
            QMessageBox.critical(self, "Missing Dependencies",
                                 "The 'rembg' and 'Pillow' libraries are required for image processing. "
                                 "Please install them using 'pip install rembg[cli] pillow'.")

    @Slot(int)
    def on_model_changed(self, index):
        """Reloads the rembg session when a new model is selected."""
        new_model_name = self.model_combo.itemData(index)
        if new_model_name and new_model_name != self.current_model:
            # Inform user that model is loading
            self.processed_label.setText(f"Loading model: {new_model_name}...")
            QApplication.processEvents()  # Force UI update
            self._load_rembg_session(new_model_name)

            # If an image is already loaded, re-process it with the new model
            if self.input_bytes and BgRemoverApp.REM_BG_SESSION:
                self.start_removal_process()

    def resizeEvent(self, event):
        """Update image scaling when window size changes."""
        self.display_pixmaps()
        super().resizeEvent(event)

    def display_pixmaps(self):
        """Scales and displays both pixmaps."""
        target_size = self.original_frame.size()

        # Display original image
        if hasattr(self, 'original_pixmap') and self.original_pixmap:
            scaled_orig = self.original_pixmap.scaled(
                target_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            self.original_label.setPixmap(scaled_orig)
            self.original_label.setText("Original Image")

        # Display processed image
        if self.processed_pixmap:
            scaled_proc = self.processed_pixmap.scaled(
                target_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            self.processed_label.setPixmap(scaled_proc)
            self.processed_label.setText("Processed Image (Click Save)")

        # Ensure the labels center the image
        self.original_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.processed_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def start_removal_process(self):
        """Starts the background removal process using the currently loaded model/session."""
        current_model_display = self.model_combo.currentText().split('(')[1][:-1]
        self.processed_label.setText(f"Processing... Please wait. (Model: {current_model_display})")

        self.processed_label.setPixmap(QPixmap())  # Clear old processed image
        self.save_btn.setEnabled(False)
        self.upload_btn.setEnabled(False)
        self.model_combo.setEnabled(False)  # Disable controls during processing

        model_name = self.model_combo.currentData()

        # Start background removal in a thread, passing the session object
        self.current_worker = RemoverWorker(
            self.input_bytes,
            rembg_session=BgRemoverApp.REM_BG_SESSION,
            model_name=model_name
        )
        self.current_worker.processing_done.connect(self.on_processing_done)
        self.current_worker.error_occurred.connect(self.on_processing_error)
        self.current_worker.start()

    @Slot()
    def upload_image(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Image", "",
                                                   "Images (*.png *.jpg *.jpeg *.webp)")
        if not file_path:
            return

        if BgRemoverApp.REM_BG_SESSION is None and HAS_REMBG:
            QMessageBox.warning(self, "Model Not Ready",
                                "The model is not yet loaded or failed to load. Please wait or check dependencies.")
            return

        try:
            # Read file bytes
            with open(file_path, 'rb') as f:
                self.input_bytes = f.read()

            # Display original image
            self.original_pixmap = QPixmap()
            self.original_pixmap.loadFromData(self.input_bytes)
            self.display_pixmaps()

            self.start_removal_process()

        except Exception as e:
            QMessageBox.critical(self, "File Error", f"Could not read or process file: {e}")
            self.upload_btn.setEnabled(True)
            self.model_combo.setEnabled(True)

    @Slot(QPixmap, bytes)  # Updated slot signature to receive bytes
    def on_processing_done(self, pixmap, png_bytes):
        self.processed_pixmap = pixmap
        self.processed_png_bytes = png_bytes  # Store the processed bytes for fast saving
        self.display_pixmaps()
        self.save_btn.setEnabled(True)
        self.upload_btn.setEnabled(True)
        self.model_combo.setEnabled(True)
        self.current_worker = None

    @Slot(str)
    def on_processing_error(self, error_message):
        self.processed_label.setText(f"Error: {error_message}")
        self.save_btn.setEnabled(False)
        self.upload_btn.setEnabled(True)
        self.model_combo.setEnabled(True)
        self.current_worker = None
        QMessageBox.warning(self, "Processing Failed", error_message)

    @Slot()
    def save_image(self):
        # FIX: Check for stored bytes, not just the display pixmap
        if not self.processed_png_bytes:
            QMessageBox.warning(self, "Save Error", "No processed image available to save.")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Save Image", "processed_image.png", "PNG Files (*.png)")

        if file_path:
            try:
                # Save the pre-generated PNG bytes instantly!
                with open(file_path, 'wb') as f:
                    f.write(self.processed_png_bytes)

                QMessageBox.information(self, "Success", f"Image successfully saved to:\n{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Save Error", f"Failed to save image: {e}")


# --- Main Execution ---
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BgRemoverApp()
    window.show()
    sys.exit(app.exec())
