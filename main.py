import sys
import os
import threading
import math
import numpy as np

# IMPORTANT: Import MediaPipe-dependent modules before PyQt5
from gesture_controller import GestureControl
from voice_assistant import listen_for_command

from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QSizePolicy,
)
from PyQt5.QtGui import (
    QImage,
    QPixmap,
    QColor,
    QPainter,
    QPen,
    QFont,
    QLinearGradient,
    QBrush,
)
from PyQt5.QtCore import (
    Qt,
    QThread,
    pyqtSignal,
    QTimer,
    QRectF,
)

# --------------------------------------------------
# THEME
# --------------------------------------------------

APP_STYLE = """
QMainWindow {
    background-color: #080B14;
}

QWidget {
    color: #E8EAF6;
    font-family: 'Segoe UI';
}

QFrame#Sidebar {
    background-color: #0D1220;
    border-right: 1px solid #202940;
}

QFrame#Panel {
    background-color: #111827;
    border: 1px solid #253149;
    border-radius: 16px;
}

QFrame#CameraPanel {
    background-color: #0B1120;
    border: 1px solid #293653;
    border-radius: 18px;
}

QLabel#Title {
    color: #FFFFFF;
    font-size: 23px;
    font-weight: bold;
}

QLabel#Subtitle {
    color: #8793AC;
    font-size: 11px;
}

QLabel#SectionTitle {
    color: #FFFFFF;
    font-size: 15px;
    font-weight: bold;
}

QLabel#Muted {
    color: #8490A8;
    font-size: 11px;
}

QLabel#Status {
    color: #A78BFA;
    font-size: 14px;
    font-weight: bold;
}

QLabel#Command {
    color: #D8DFF0;
    font-size: 12px;
}

QPushButton {
    background-color: #171F32;
    color: #DCE4F5;
    border: 1px solid #2B3852;
    border-radius: 10px;
    padding: 11px;
    font-size: 12px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #222D46;
    border: 1px solid #8B5CF6;
}

QPushButton#StopButton {
    background-color: #351C2B;
    color: #FF8A9B;
    border: 1px solid #713044;
}

QPushButton#StopButton:hover {
    background-color: #542538;
}

QLabel#CameraPlaceholder {
    background-color: #080E1B;
    border: 1px dashed #35425D;
    border-radius: 12px;
    color: #7886A2;
    font-size: 14px;
}

QFrame#Divider {
    background-color: #253149;
    max-height: 1px;
}
"""


# --------------------------------------------------
# ANIMATED VOICE INDICATOR
# --------------------------------------------------


class VoiceVisualizer(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.phase = 0
        self.listening = True

        self.setMinimumSize(190, 190)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(35)

    def animate(self):
        if self.listening:
            self.phase += 0.12
            self.update()

    def set_listening(self, state):
        self.listening = state
        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        center_x = self.width() / 2
        center_y = self.height() / 2

        center = self.rect().center()

        pulse = math.sin(self.phase) * 7 if self.listening else 0

        # Outer rings
        for radius, opacity in [
            (78 + pulse, 25),
            (65 + pulse / 2, 45),
            (53, 80),
        ]:

            color = QColor(139, 92, 246, opacity)

            painter.setPen(QPen(color, 2))
            painter.setBrush(Qt.NoBrush)

            painter.drawEllipse(center, int(radius), int(radius))

        # Microphone circle
        gradient = QLinearGradient(
            center_x - 35, center_y - 35, center_x + 35, center_y + 35
        )

        gradient.setColorAt(0, QColor("#8B5CF6"))
        gradient.setColorAt(1, QColor("#2563EB"))

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(gradient))

        painter.drawEllipse(QRectF(center_x - 34, center_y - 34, 68, 68))

        # Microphone icon
        painter.setPen(QPen(QColor("#FFFFFF"), 3))

        painter.drawRoundedRect(QRectF(center_x - 9, center_y - 19, 18, 29), 9, 9)

        painter.drawArc(QRectF(center_x - 17, center_y - 7, 34, 31), 0, 180 * 16)

        painter.drawLine(
            int(center_x), int(center_y + 24), int(center_x), int(center_y + 32)
        )

        painter.drawLine(
            int(center_x - 10),
            int(center_y + 32),
            int(center_x + 10),
            int(center_y + 32),
        )

        painter.end()


# --------------------------------------------------
# CAMERA THREAD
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
# MAIN APPLICATION
# --------------------------------------------------


class GestureControlApp(QMainWindow):

    start_signal = pyqtSignal()
    exit_signal = pyqtSignal()

    def __init__(self):

        super().__init__()

        self.setWindowTitle("NEXUS | Gesture Control System")
        self.setMinimumSize(1100, 760)
        self.resize(1320, 900)

        self.thread = None
        self.is_camera_active = False
        self.closing = False

        self.build_ui()

        self.start_signal.connect(self.start_camera)
        self.exit_signal.connect(self.stop_camera)

        # Start voice assistant in background
        self.voice_thread = threading.Thread(
            target=self.run_voice_assistant, daemon=True
        )

        self.voice_thread.start()

    # --------------------------------------------------
    # BUILD UI
    # --------------------------------------------------

    def build_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # SIDEBAR
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(235)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(22, 25, 22, 22)
        sidebar_layout.setSpacing(16)

        # NEXUS brand emblem and project subtitle
        logo_image = QLabel()
        logo_image.setAlignment(Qt.AlignCenter)
        logo_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "nexus_logo.png"
        )

        if os.path.exists(logo_path):
            logo_pixmap = QPixmap(logo_path)
            logo_image.setPixmap(
                logo_pixmap.scaled(112, 82, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        else:
            logo_image.setText("◈")
            logo_image.setStyleSheet(
                "color: #A78BFA; font-size: 52px; font-weight: bold;"
            )

        logo = QLabel("NEXUS")
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet("""
            font-size: 27px;
            font-weight: bold;
            color: #C4B5FD;
            letter-spacing: 3px;
        """)

        logo_subtitle = QLabel("Intelligent Human-Computer Interaction System")
        logo_subtitle.setObjectName("Subtitle")
        logo_subtitle.setAlignment(Qt.AlignCenter)
        logo_subtitle.setWordWrap(True)
        logo_subtitle.setStyleSheet(
            "color: #A5B4D4; font-size: 14px; line-height: 1.6px;font-style: italic;"
        )

        sidebar_layout.addWidget(logo_image)
        sidebar_layout.addWidget(logo)
        sidebar_layout.addWidget(logo_subtitle)

        sidebar_layout.addSpacing(30)

        nav_title = QLabel("WORKSPACE")
        nav_title.setObjectName("Muted")

        sidebar_layout.addWidget(nav_title)

        self.dashboard_button = QPushButton("◈   Dashboard")
        self.dashboard_button.setStyleSheet("""
            background-color: #252044;
            color: #C4B5FD;
            border: 1px solid #6346A5;
            text-align: left;
            padding: 14px;
        """)

        sidebar_layout.addWidget(self.dashboard_button)

        self.gesture_button = QPushButton("✋   Gesture Control")
        self.gesture_button.setStyleSheet("""
            text-align: left;
            padding: 14px;
        """)

        self.gesture_button.clicked.connect(self.start_camera)

        sidebar_layout.addWidget(self.gesture_button)

        self.voice_button = QPushButton("♫   Voice Assistant")
        self.voice_button.setStyleSheet("""
            text-align: left;
            padding: 14px;
        """)

        sidebar_layout.addWidget(self.voice_button)

        sidebar_layout.addStretch()

        sidebar_divider = QFrame()
        sidebar_divider.setObjectName("Divider")
        sidebar_layout.addWidget(sidebar_divider)

        system_label = QLabel("SYSTEM STATUS")
        system_label.setObjectName("Muted")

        sidebar_layout.addWidget(system_label)

        self.system_status = QLabel("●  SYSTEM ONLINE")
        self.system_status.setStyleSheet(
            "color: #4ADE80; font-size: 11px; font-weight: bold;"
        )

        sidebar_layout.addWidget(self.system_status)

        self.stop_button = QPushButton("■   STOP CAMERA")
        self.stop_button.setObjectName("StopButton")
        self.stop_button.clicked.connect(self.stop_camera)

        sidebar_layout.addWidget(self.stop_button)

        main_layout.addWidget(sidebar)

        # MAIN CONTENT
        content = QWidget()

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(28, 24, 28, 22)
        content_layout.setSpacing(20)

        main_layout.addWidget(content, 1)

        # HEADER
        header = QHBoxLayout()

        title_layout = QVBoxLayout()

        title = QLabel("Gesture Control Dashboard")
        title.setObjectName("Title")

        subtitle = QLabel("Your intelligent workspace for hands-free computer control.")
        subtitle.setObjectName("Subtitle")

        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)

        header.addLayout(title_layout)

        header.addStretch()

        self.header_status = QLabel("●  READY")
        self.header_status.setStyleSheet("""
            background-color: #123126;
            color: #4ADE80;
            border-radius: 10px;
            padding: 9px 15px;
            font-size: 11px;
            font-weight: bold;
        """)

        header.addWidget(self.header_status)

        content_layout.addLayout(header)

        # VOICE PANEL
        voice_panel = QFrame()
        voice_panel.setObjectName("Panel")

        voice_layout = QHBoxLayout(voice_panel)
        voice_layout.setContentsMargins(20, 15, 20, 15)
        voice_layout.setSpacing(20)

        self.visualizer = VoiceVisualizer()

        voice_layout.addWidget(self.visualizer)

        voice_info = QVBoxLayout()
        voice_info.setSpacing(10)

        voice_heading = QLabel("VOICE COMMAND CENTER")
        voice_heading.setObjectName("Muted")

        self.voice_status = QLabel("I'm listening...")
        self.voice_status.setStyleSheet("""
            color: #FFFFFF;
            font-size: 25px;
            font-weight: bold;
        """)

        self.voice_description = QLabel("Say OPEN to activate gesture recognition.")
        self.voice_description.setObjectName("Muted")

        self.voice_command = QLabel("●  Waiting for your command")
        self.voice_command.setObjectName("Status")

        voice_info.addWidget(voice_heading)
        voice_info.addWidget(self.voice_status)
        voice_info.addWidget(self.voice_description)
        voice_info.addSpacing(8)
        voice_info.addWidget(self.voice_command)

        voice_layout.addLayout(voice_info, 1)

        content_layout.addWidget(voice_panel)

        # CAMERA PANEL
        camera_panel = QFrame()
        camera_panel.setObjectName("CameraPanel")

        camera_layout = QVBoxLayout(camera_panel)
        camera_layout.setContentsMargins(18, 15, 18, 15)
        camera_layout.setSpacing(12)

        camera_header = QHBoxLayout()

        camera_title = QLabel("LIVE CAMERA FEED")
        camera_title.setObjectName("SectionTitle")

        self.camera_status = QLabel("●  STANDBY")
        self.camera_status.setStyleSheet(
            "color: #FBBF24; font-size: 11px; font-weight: bold;"
        )

        camera_header.addWidget(camera_title)
        camera_header.addStretch()
        camera_header.addWidget(self.camera_status)

        camera_layout.addLayout(camera_header)

        self.camera_label = QLabel()
        self.camera_label.setObjectName("CameraPlaceholder")
        self.camera_label.setAlignment(Qt.AlignCenter)
        self.camera_label.setMinimumHeight(390)
        self.camera_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.camera_label.setText(
            "◉\n\nCAMERA IS IN STANDBY\n\n" "Say OPEN to activate your camera."
        )

        camera_layout.addWidget(self.camera_label, 1)

        content_layout.addWidget(camera_panel, 2)

        # COMMANDS PANEL
        commands_panel = QFrame()
        commands_panel.setObjectName("Panel")

        commands_layout = QVBoxLayout(commands_panel)
        commands_layout.setContentsMargins(18, 15, 18, 15)
        commands_layout.setSpacing(12)

        commands_title = QLabel("VOICE COMMANDS")
        commands_title.setObjectName("SectionTitle")

        commands_layout.addWidget(commands_title)

        commands_row = QHBoxLayout()

        commands = [
            ("OPEN", "Start gesture control"),
            ("STOP", "Stop gesture control"),
        ]

        for command, description in commands:

            command_box = QFrame()
            command_box.setStyleSheet("""
                QFrame {
                    background-color: #182238;
                    border: 1px solid #2D3B56;
                    border-radius: 10px;
                }
            """)

            command_box_layout = QVBoxLayout(command_box)

            command_name = QLabel(command)
            command_name.setStyleSheet("""
                color: #A78BFA;
                font-size: 14px;
                font-weight: bold;
            """)

            command_description = QLabel(description)
            command_description.setObjectName("Muted")

            command_box_layout.addWidget(command_name)
            command_box_layout.addWidget(command_description)

            commands_row.addWidget(command_box)

        commands_layout.addLayout(commands_row)

        content_layout.addWidget(commands_panel)

        # FOOTER
        footer = QLabel(
            "NEXUS  •  HAND GESTURE RECOGNITION SYSTEM  •  POWERED BY MEDIAPIPE"
        )

        footer.setAlignment(Qt.AlignCenter)
        footer.setObjectName("Muted")

        content_layout.addWidget(footer)

    # --------------------------------------------------
    # VOICE ASSISTANT
    # --------------------------------------------------

    def run_voice_assistant(self):

        try:

            listen_for_command(self.start_signal, self.exit_signal)

        except Exception as error:

            print(f"Voice assistant error: {error}")

            self.camera_error_message(f"Voice assistant error: {error}")

    def camera_error_message(self, message):

        # Update the UI safely from the voice-assistant thread.
        QTimer.singleShot(0, lambda: self.voice_description.setText(message))

    # --------------------------------------------------
    # START CAMERA
    # --------------------------------------------------

    def start_camera(self):

        if self.closing:
            return

        if self.thread is not None and self.thread.isRunning():
            return

        self.voice_status.setText("Activating Gesture Control")
        self.voice_description.setText("Initializing webcam and hand tracking...")

        self.voice_command.setText("●  CAMERA INITIALIZING")

        self.camera_status.setText("●  INITIALIZING")
        self.camera_status.setStyleSheet(
            "color: #FBBF24; font-size: 11px; font-weight: bold;"
        )

        self.header_status.setText("●  ACTIVATING")

        self.visualizer.set_listening(False)

        self.thread = VideoThread()

        self.thread.update_frame.connect(self.update_image)
        self.thread.camera_error.connect(self.show_camera_error)
        self.thread.finished.connect(self.camera_finished)

        self.thread.start()

    # --------------------------------------------------
    # UPDATE CAMERA IMAGE
    # --------------------------------------------------

    def update_image(self, qt_image):

        pixmap = QPixmap.fromImage(qt_image)

        self.camera_label.setPixmap(
            pixmap.scaled(
                self.camera_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
        )

        if not self.is_camera_active:

            self.is_camera_active = True

            self.voice_status.setText("Gesture Control Active")
            self.voice_description.setText(
                "Your camera is running. Start using hand gestures."
            )

            self.voice_command.setText("●  HAND TRACKING ACTIVE")

            self.camera_status.setText("●  LIVE")
            self.camera_status.setStyleSheet(
                "color: #4ADE80; font-size: 11px; font-weight: bold;"
            )

            self.header_status.setText("●  ACTIVE")
            self.header_status.setStyleSheet("""
                background-color: #123126;
                color: #4ADE80;
                border-radius: 10px;
                padding: 9px 15px;
                font-size: 11px;
                font-weight: bold;
            """)

    # --------------------------------------------------
    # CAMERA ERROR
    # --------------------------------------------------

    def show_camera_error(self, error):

        self.camera_label.setPixmap(QPixmap())

        self.camera_label.setText(f"CAMERA ERROR\n\n{error}")

        self.camera_status.setText("●  ERROR")
        self.camera_status.setStyleSheet(
            "color: #FB7185; font-size: 11px; font-weight: bold;"
        )

        self.voice_status.setText("Camera Error")
        self.voice_description.setText(str(error))

        self.header_status.setText("●  ERROR")

    # --------------------------------------------------
    # CAMERA THREAD FINISHED
    # --------------------------------------------------

    def camera_finished(self):

        self.is_camera_active = False

    # --------------------------------------------------
    # STOP CAMERA (KEEP APPLICATION OPEN)
    # --------------------------------------------------

    def stop_camera(self):

        if self.closing:
            return

        if self.thread is not None and self.thread.isRunning():
            self.voice_status.setText("Gesture Control Stopped")
            self.voice_description.setText(
                "Camera released. Say OPEN whenever you want to start again."
            )
            self.voice_command.setText("●  CAMERA STOPPED")
            self.camera_status.setText("●  STANDBY")
            self.camera_status.setStyleSheet(
                "color: #FBBF24; font-size: 11px; font-weight: bold;"
            )
            self.header_status.setText("●  READY")
            self.header_status.setStyleSheet("""
                background-color: #123126;
                color: #4ADE80;
                border-radius: 10px;
                padding: 9px 15px;
                font-size: 11px;
                font-weight: bold;
            """)

            self.thread.stop()

        self.is_camera_active = False
        self.visualizer.set_listening(True)
        self.camera_label.setPixmap(QPixmap())
        self.camera_label.setText(
            "◉\\n\\nCAMERA IS IN STANDBY\\n\\nSay OPEN to activate your camera."
        )

        if self.thread is not None and not self.thread.isRunning():
            self.thread = None

        self.voice_status.setText("I'm listening...")
        self.voice_description.setText(
            "Camera is stopped. Say OPEN to activate gesture recognition."
        )
        self.voice_command.setText("●  Waiting for your command")
        self.camera_status.setText("●  STANDBY")
        self.header_status.setText("●  READY")

        # --------------------------------------------------

    # WINDOW CLOSE EVENT
    # --------------------------------------------------

    def closeEvent(self, event):

        self.closing = True

        if self.thread is not None and self.thread.isRunning():
            self.thread.stop()

        event.accept()


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)

    window = GestureControlApp()
    window.show()

    sys.exit(app.exec_())
