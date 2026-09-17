import sys
import threading

import cv2
import numpy as np

from PyQt5.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
    QPushButton,
)

from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtCore import (
    QThread,
    pyqtSignal,
    Qt,
)

from main import GestureControl
from voiceAssistant import listen_for_command


# ============================================================
# VIDEO THREAD
# ============================================================

class VideoThread(QThread):

    update_frame = pyqtSignal(QImage)

    def __init__(self):

        super().__init__()

        self.gesture_control = GestureControl()

        self.running = True

    # ========================================================
    # THREAD RUN
    # ========================================================

    def run(self):

        while self.running:

            frame = self.gesture_control.process_frame()

            if frame is None:

                continue

            # ------------------------------------------------
            # OpenCV frame is BGR
            # Qt expects RGB
            # ------------------------------------------------

            frame = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            frame = np.ascontiguousarray(frame)

            height, width, channels = frame.shape

            bytes_per_line = channels * width

            qt_image = QImage(
                frame.data,
                width,
                height,
                bytes_per_line,
                QImage.Format_RGB888
            ).copy()

            self.update_frame.emit(qt_image)

        self.gesture_control.release_resources()

    # ========================================================
    # STOP THREAD
    # ========================================================

    def stop(self):

        self.running = False

        self.quit()

        self.wait()


# ============================================================
# MAIN APPLICATION WINDOW
# ============================================================

class GestureControlApp(QMainWindow):

    start_signal = pyqtSignal()
    exit_signal = pyqtSignal()

    def __init__(self):

        super().__init__()

        # ----------------------------------------------------
        # Window
        # ----------------------------------------------------

        self.setWindowTitle(
            "Hand Gesture Control System"
        )

        self.setGeometry(
            100,
            100,
            800,
            600
        )

        # ----------------------------------------------------
        # Central widget
        # ----------------------------------------------------

        self.central_widget = QWidget()

        self.setCentralWidget(
            self.central_widget
        )

        # ----------------------------------------------------
        # Layout
        # ----------------------------------------------------

        self.layout = QVBoxLayout()

        self.central_widget.setLayout(
            self.layout
        )

        # ----------------------------------------------------
        # Video label
        # ----------------------------------------------------

        self.label = QLabel()

        self.label.setText(
            "Waiting for 'open' command..."
        )

        self.label.setAlignment(
            Qt.AlignCenter
        )

        self.label.setMinimumSize(
            640,
            480
        )

        self.layout.addWidget(
            self.label
        )

        # ----------------------------------------------------
        # Exit button
        # ----------------------------------------------------

        self.exit_button = QPushButton(
            "Exit"
        )

        self.exit_button.clicked.connect(
            self.exit_application
        )

        self.layout.addWidget(
            self.exit_button
        )

        # ----------------------------------------------------
        # Thread
        # ----------------------------------------------------

        self.thread = None

        # ----------------------------------------------------
        # Signals
        # ----------------------------------------------------

        self.start_signal.connect(
            self.start_camera
        )

        self.exit_signal.connect(
            self.exit_application
        )

        # ----------------------------------------------------
        # Voice assistant
        # ----------------------------------------------------

        self.voice_thread = threading.Thread(
            target=self.run_voice_assistant,
            daemon=True
        )

        self.voice_thread.start()

    # ========================================================
    # VOICE ASSISTANT
    # ========================================================

    def run_voice_assistant(self):

        try:

            listen_for_command(
                self.start_signal,
                self.exit_signal
            )

        except Exception as error:

            print(
                f"Voice assistant error: {error}"
            )

    # ========================================================
    # UPDATE VIDEO
    # ========================================================

    def update_image(self, qt_image):

        pixmap = QPixmap.fromImage(
            qt_image
        )

        pixmap = pixmap.scaled(
            self.label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        self.label.setPixmap(
            pixmap
        )

    # ========================================================
    # START CAMERA
    # ========================================================

    def start_camera(self):

        # Prevent multiple camera threads
        if (
            self.thread is not None
            and self.thread.isRunning()
        ):

            print(
                "Camera is already running."
            )

            return

        print(
            "Starting camera..."
        )

        self.label.setText(
            "Starting Camera..."
        )

        self.thread = VideoThread()

        self.thread.update_frame.connect(
            self.update_image
        )

        self.thread.finished.connect(
            self.camera_finished
        )

        self.thread.start()

    # ========================================================
    # CAMERA FINISHED
    # ========================================================

    def camera_finished(self):

        print(
            "Camera thread finished."
        )

        self.thread = None

    # ========================================================
    # EXIT APPLICATION
    # ========================================================

    def exit_application(self):

        print(
            "Exiting the application..."
        )

        if (
            self.thread is not None
            and self.thread.isRunning()
        ):

            self.thread.stop()

        QApplication.quit()

    # ========================================================
    # WINDOW CLOSE EVENT
    # ========================================================

    def closeEvent(self, event):

        print(
            "Closing application..."
        )

        if (
            self.thread is not None
            and self.thread.isRunning()
        ):

            self.thread.stop()

        event.accept()


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":

    app = QApplication(
        sys.argv
    )

    window = GestureControlApp()

    window.show()

    sys.exit(
        app.exec_()
    )