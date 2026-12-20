import sys
import threading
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
from PyQt5.QtCore import QThread, pyqtSignal, Qt

from gesture_controller import GestureControl
from voice_assistant import listen_for_command

# --------------------------------------------------
# VIDEO PROCESSING THREAD
# --------------------------------------------------


class VideoThread(QThread):

    update_frame = pyqtSignal(QImage)
    camera_error = pyqtSignal(str)

    def __init__(self):
        super().__init__()

        self.gesture_control = None
        self.running = True

    def run(self):

        try:

            self.gesture_control = GestureControl()

            while self.running:

                frame = self.gesture_control.process_frame()

                if frame is None:
                    continue

                # Convert BGR to RGB for PyQt
                frame = np.ascontiguousarray(frame[:, :, ::-1])

                height, width, channels = frame.shape

                bytes_per_line = channels * width

                qt_image = QImage(
                    frame.data, width, height, bytes_per_line, QImage.Format_RGB888
                ).copy()

                self.update_frame.emit(qt_image)

        except Exception as error:

            self.camera_error.emit(str(error))

        finally:

            if self.gesture_control is not None:
                self.gesture_control.release_resources()

    def stop(self):

        self.running = False

        if self.isRunning():
            self.wait()


# --------------------------------------------------
# MAIN APPLICATION WINDOW
# --------------------------------------------------


class GestureControlApp(QMainWindow):

    start_signal = pyqtSignal()
    exit_signal = pyqtSignal()

    def __init__(self):

        super().__init__()

        # Window configuration
        self.setWindowTitle("Hand Gesture Control System")

        self.setGeometry(90, 40, 700, 500)

        # Central widget
        self.central_widget = QWidget()

        self.setCentralWidget(self.central_widget)

        self.layout = QVBoxLayout()

        # Video display label
        self.label = QLabel("Waiting for 'open' voice command...")

        self.label.setAlignment(Qt.AlignCenter)

        self.label.setMinimumSize(640, 400)

        self.layout.addWidget(self.label)

        # Exit button
        self.exit_button = QPushButton("Exit")

        self.exit_button.clicked.connect(self.exit_application)

        self.layout.addWidget(self.exit_button)

        self.central_widget.setLayout(self.layout)

        # Thread references
        self.thread = None

        # Connect signals
        self.start_signal.connect(self.start_camera)

        self.exit_signal.connect(self.exit_application)

        # Start voice assistant in background
        self.voice_thread = threading.Thread(
            target=self.run_voice_assistant, daemon=True
        )

        self.voice_thread.start()

    # --------------------------------------------------
    # VOICE ASSISTANT
    # --------------------------------------------------

    def run_voice_assistant(self):

        try:

            listen_for_command(self.start_signal, self.exit_signal)

        except Exception as error:

            print(f"Voice assistant error: {error}")

    # --------------------------------------------------
    # START CAMERA
    # --------------------------------------------------

    def start_camera(self):

        # Prevent multiple camera threads
        if self.thread is not None and self.thread.isRunning():
            return

        self.label.setText("Starting Camera...")

        self.thread = VideoThread()

        self.thread.update_frame.connect(self.update_image)

        self.thread.camera_error.connect(self.show_camera_error)

        self.thread.start()

    # --------------------------------------------------
    # UPDATE VIDEO DISPLAY
    # --------------------------------------------------

    def update_image(self, qt_image):

        pixmap = QPixmap.fromImage(qt_image)

        self.label.setPixmap(
            pixmap.scaled(
                self.label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
        )

    # --------------------------------------------------
    # CAMERA ERROR HANDLING
    # --------------------------------------------------

    def show_camera_error(self, error):

        self.label.setText(f"Camera Error:\n{error}")

    # --------------------------------------------------
    # EXIT APPLICATION
    # --------------------------------------------------

    def exit_application(self):

        print("Exiting application...")

        self.exit_button.setEnabled(False)

        if self.thread is not None and self.thread.isRunning():

            self.thread.stop()

        QApplication.quit()

    # --------------------------------------------------
    # WINDOW CLOSE EVENT
    # --------------------------------------------------

    def closeEvent(self, event):

        if self.thread is not None and self.thread.isRunning():

            self.thread.stop()

        event.accept()


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = GestureControlApp()

    window.show()

    sys.exit(app.exec_())
