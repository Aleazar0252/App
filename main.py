import sys
from PySide6.QtWidgets import QApplication
from app_main import TertiaLearnApp

if __name__ == "__main__":
    app = QApplication(sys.argv)

    from PySide6.QtGui import QFont


    app.setFont(QFont("Helvetica", 10))

    window = TertiaLearnApp()
    window.show()
    sys.exit(app.exec())