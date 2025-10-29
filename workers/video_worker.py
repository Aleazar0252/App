import os
import time
import numpy as np
import cv2
import mediapipe as mp

from PySide6.QtCore import QObject, Signal

from utils.config import DATA_DIR

# Mediapipe setup
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils


class VideoWorker(QObject):
    frame_ready = Signal(np.ndarray)
    recording_update = Signal(int)
    prediction_update = Signal(str)
    recording_done = Signal(str)
    finished = Signal()

    def __init__(self, mode, model, label, camera_index=0, width=640, height=480):
        super().__init__()
        self.mode = mode
        self.model = model
        self.label = label
        self.camera_index = camera_index
        self.width = width
        self.height = height
        self._is_running = True
        self.cap = None
        self.hands_processor = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
        self.features_to_save = []
        self.last_frame = None  # Store last frame for immediate updates

    def extract_features(self, hand_landmarks):
        """Flattens landmark coordinates into a feature vector."""
        data = []
        for lm in hand_landmarks.landmark:
            data.extend([lm.x, lm.y, lm.z])
        return data

    def run(self):
        """The main loop for capturing video frames and processing them."""
        self.cap = cv2.VideoCapture(self.camera_index)

        if not self.cap.isOpened():
            self.recording_done.emit(f"Error: Cannot open camera {self.camera_index}")
            self._is_running = False
            self.finished.emit()
            return

        # Set camera resolution to fixed dimensions
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

        while self._is_running:
            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.01)
                continue

            # Flip the frame for a more natural mirror effect
            frame = cv2.flip(frame, 1)

            # Resize frame to ensure consistent dimensions
            if frame.shape[1] != self.width or frame.shape[0] != self.height:
                frame = cv2.resize(frame, (self.width, self.height))

            self.last_frame = frame  # Store the last frame

            # MediaPipe processing
            image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands_processor.process(image_rgb)

            # Draw landmarks and extract data
            hand_data = None
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                    hand_data = self.extract_features(hand_landmarks)

            # Update status based on mode
            if self.mode == 'RECORD':
                if hand_data:
                    self.features_to_save.append(hand_data)
                    self.recording_update.emit(len(self.features_to_save))

            elif self.mode == 'INFERENCE' and self.model:
                if hand_data:
                    # Make prediction
                    data_np = np.array(hand_data).reshape(1, -1)
                    prediction = self.model.predict(data_np)[0]
                    self.prediction_update.emit(str(prediction))

                    # Draw prediction on frame
                    cv2.putText(frame, f'Sign: {prediction}', (10, 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 2, cv2.LINE_AA)
                else:
                    self.prediction_update.emit("No Hand Detected")

            self.frame_ready.emit(frame)
            time.sleep(0.03)

        # Cleanup after the loop breaks
        if self.mode == 'RECORD':
            if self.features_to_save:
                label = self.label.upper()
                output_path = os.path.join(DATA_DIR, f"{label}.npy")
                np.save(output_path, np.array(self.features_to_save))
                message = f"✅ Saved {len(self.features_to_save)} samples for '{label}' at {output_path}"
            else:
                message = "Recording stopped. 0 samples collected/saved."
            self.recording_done.emit(message)

        # Release resources
        self.cleanup()
        self.finished.emit()

    def cleanup(self):
        """Release resources when done."""
        if self.cap and self.cap.isOpened():
            self.cap.release()
        if self.hands_processor:
            self.hands_processor.close()

    def stop(self):
        """Gracefully stop the video loop."""
        self._is_running = False