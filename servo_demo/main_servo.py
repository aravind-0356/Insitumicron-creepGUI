# servo_demo/main_servo.py
"""
Servo Tracking & Precision Actuator Control Demonstrator - Application Entry Point.
"""
import sys
import os

# Ensure parent directory is in Python path for shared modules
_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_CURRENT_DIR)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from logging_config import setup_logging, get_logger, resource_path
from theme import GLOBAL_STYLESHEET
from servo_demo.ui.main_window import ServoDemoWindow

logger = setup_logging()

def main():
    logger.info("Launching Camera Tracking & Precision Actuator Demonstrator...")

    # Windows DPI awareness
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
    os.environ["QT_SCALE_FACTOR"] = "0.6667"

    app = QApplication(sys.argv)
    app.setStyleSheet(GLOBAL_STYLESHEET)

    font = app.font()
    font.setFamily("Segoe UI")
    font.setPointSize(12)
    app.setFont(font)

    icon_path = resource_path("app_icon.ico")
    if os.path.exists(icon_path):
        from PySide6.QtGui import QIcon
        app.setWindowIcon(QIcon(icon_path))

    window = ServoDemoWindow()
    window.show()

    logger.info("Application window shown successfully.")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
