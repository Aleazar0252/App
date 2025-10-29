import os
import time
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

from PySide6.QtCore import QThread, Signal

from utils.config import DATA_DIR, MODEL_PATH


class TrainingWorker(QThread):
    finished = Signal()
    log_message = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.model = None

    def run(self):
        """Loads data, trains the classifier, and saves the model."""
        try:
            X, y = [], []
            data_files = [f for f in os.listdir(DATA_DIR) if f.endswith(".npy")]

            if not data_files:
                self.log_message.emit("Error: No .npy data files found in the 'dataset' directory.")
                self.finished.emit()
                return

            self.log_message.emit(f"Found {len(data_files)} sign labels to train on.")

            for file in data_files:
                label = file.replace(".npy", "")
                data = np.load(os.path.join(DATA_DIR, file))
                X.extend(data)
                y.extend([label] * len(data))

            X = np.array(X)
            y = np.array(y)

            if len(X) < 10:
                self.log_message.emit(f"Error: Only {len(X)} total samples. Need more data for proper training.")
                self.finished.emit()
                return

            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

            self.log_message.emit(f"Training on {len(X_train)} samples, testing on {len(X_test)} samples.")

            # Initialize and train model
            model = RandomForestClassifier(n_estimators=100, random_state=42)
            model.fit(X_train, y_train)

            # Evaluate model
            y_pred = model.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)
            self.log_message.emit(f"✅ Training Complete. Model accuracy: {accuracy * 100:.2f}%")

            # Save model
            joblib.dump(model, MODEL_PATH)
            self.model = model
            self.log_message.emit(f"💾 Model saved as '{MODEL_PATH}'.")

        except Exception as e:
            self.log_message.emit(f"An error occurred during training: {e}")
        finally:
            self.finished.emit()