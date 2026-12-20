import os
import cv2
import mediapipe as mp
import pyautogui
import time
import gesture_utils as util

from pynput.mouse import Button, Controller

# --------------------------------------------------
# GLOBAL CONFIGURATION
# --------------------------------------------------

mouse = Controller()

SCREEN_WIDTH, SCREEN_HEIGHT = pyautogui.size()

CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

GESTURE_COOLDOWN = 0.4

pyautogui.FAILSAFE = True

# Screenshot folder (inside the project directory)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCREENSHOT_DIR = os.path.join(BASE_DIR, "screenshot")


# --------------------------------------------------
# MEDIAPIPE CONFIGURATION
# --------------------------------------------------

mp_hands = mp.solutions.hands

hands = mp_hands.Hands(
    static_image_mode=False,
    model_complexity=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
    max_num_hands=1,
)

drawing_utils = mp.solutions.drawing_utils


# --------------------------------------------------
# GESTURE CONTROL CLASS
# --------------------------------------------------


class GestureControl:

    def __init__(self):

        self.cap = cv2.VideoCapture(0)

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)

        self.draw = drawing_utils

        self.is_dragging = False
        self.last_gesture_time = 0
        self.last_gesture = None
        self.running = True

        if not self.cap.isOpened():
            raise RuntimeError("Unable to open webcam.")

    # --------------------------------------------------
    # PROCESS CAMERA FRAME
    # --------------------------------------------------

    def process_frame(self):

        ret, frame = self.cap.read()

        if not ret:
            return None

        frame = cv2.flip(frame, 1)

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        processed = hands.process(rgb_frame)

        if processed.multi_hand_landmarks:

            hand_landmarks = processed.multi_hand_landmarks[0]

            self.draw.draw_landmarks(
                rgb_frame, hand_landmarks, mp_hands.HAND_CONNECTIONS
            )

            landmark_list = []

            for lm in hand_landmarks.landmark:
                landmark_list.append((lm.x, lm.y))

            self.detect_gesture(landmark_list, processed, rgb_frame)

        else:

            self.release_drag()

        # Convert RGB back to BGR for OpenCV display
        frame = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR)

        return frame

    # --------------------------------------------------
    # GESTURE DETECTION
    # --------------------------------------------------

    def detect_gesture(self, landmark_list, processed, frame):

        if len(landmark_list) < 21:
            return

        index_finger_tip = self.find_finger_tip(processed)

        thumb_index_dist = util.get_distance([landmark_list[4], landmark_list[5]])

        current_time = time.time()

        # Mouse movement
        if (
            self.all_fingers_up(landmark_list)
            and util.get_angle(landmark_list[5], landmark_list[6], landmark_list[8])
            > 90
        ):

            self.last_gesture = "Moving Mouse"
            self.move_mouse(index_finger_tip)

        # Left click
        elif self.left_click(landmark_list, thumb_index_dist):

            self.perform_click("left")

        # Right click
        elif self.right_click(landmark_list, thumb_index_dist):

            self.perform_click("right")

        # Double click
        elif self.double_click(landmark_list, thumb_index_dist):

            if current_time - self.last_gesture_time > GESTURE_COOLDOWN:

                mouse.click(Button.left, 2)

                self.last_gesture_time = current_time
                self.last_gesture = "Double Click"

        # Screenshot
        elif self.screenshot(landmark_list, thumb_index_dist):

            if current_time - self.last_gesture_time > 2:

                # Create screenshot folder if it doesn't exist
                os.makedirs(SCREENSHOT_DIR, exist_ok=True)

                # Generate screenshot filename
                filename = f"screenshot_{int(time.time())}.png"

                screenshot_path = os.path.join(SCREENSHOT_DIR, filename)

                # Capture and save screenshot
                pyautogui.screenshot().save(screenshot_path)

                print(f"Screenshot saved: {screenshot_path}")

                self.last_gesture_time = current_time
                self.last_gesture = "Screenshot"

        # Scroll down
        elif self.scroll_down(landmark_list, thumb_index_dist):

            pyautogui.scroll(-1)

            self.last_gesture = "Scroll Down"

            cv2.putText(
                frame,
                "Scroll Down",
                (50, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (255, 0, 0),
                2,
            )

        # Scroll up
        elif self.scroll_up(landmark_list):

            pyautogui.scroll(1)

            self.last_gesture = "Scroll Up"

            cv2.putText(
                frame,
                "Scroll Up",
                (50, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (255, 0, 0),
                2,
            )

        # Drag and drop
        elif self.drag_gesture(landmark_list, thumb_index_dist):

            if index_finger_tip is not None:

                x = int(index_finger_tip.x * SCREEN_WIDTH)
                y = int(index_finger_tip.y * SCREEN_HEIGHT)

                if not self.is_dragging:

                    pyautogui.mouseDown(button="left")

                    self.is_dragging = True

                    print("Drag started")

                pyautogui.moveTo(x, y, duration=0.01)

                self.last_gesture = "Dragging"

        else:

            self.release_drag()
            self.last_gesture = None

    # --------------------------------------------------
    # MOUSE CLICK HANDLER
    # --------------------------------------------------

    def perform_click(self, button):

        current_time = time.time()

        if current_time - self.last_gesture_time < GESTURE_COOLDOWN:
            return

        if button == "left":

            mouse.click(Button.left)

            self.last_gesture = "Left Click"

        elif button == "right":

            mouse.click(Button.right)

            self.last_gesture = "Right Click"

        self.last_gesture_time = current_time

    # --------------------------------------------------
    # FIND INDEX FINGER TIP
    # --------------------------------------------------

    def find_finger_tip(self, processed):

        if processed.multi_hand_landmarks:

            hand_landmarks = processed.multi_hand_landmarks[0]

            return hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]

        return None

    # --------------------------------------------------
    # MOUSE MOVEMENT
    # --------------------------------------------------

    def move_mouse(self, index_finger_tip):

        if index_finger_tip is not None:

            x = int(index_finger_tip.x * SCREEN_WIDTH)
            y = int(index_finger_tip.y * SCREEN_HEIGHT)

            pyautogui.moveTo(x, y, duration=0.01)

    # --------------------------------------------------
    # LEFT CLICK
    # --------------------------------------------------

    def left_click(self, landmark_list, thumb_index_dist):

        return (
            util.get_angle(landmark_list[5], landmark_list[6], landmark_list[8]) < 50
            and util.get_angle(landmark_list[9], landmark_list[10], landmark_list[12])
            > 90
            and thumb_index_dist > 50
        )

    # --------------------------------------------------
    # RIGHT CLICK
    # --------------------------------------------------

    def right_click(self, landmark_list, thumb_index_dist):

        return (
            util.get_angle(landmark_list[9], landmark_list[10], landmark_list[12]) < 50
            and util.get_angle(landmark_list[5], landmark_list[6], landmark_list[8])
            > 90
            and thumb_index_dist > 50
        )

    # --------------------------------------------------
    # DOUBLE CLICK
    # --------------------------------------------------

    def double_click(self, landmark_list, thumb_index_dist):

        return (
            util.get_angle(landmark_list[5], landmark_list[6], landmark_list[8]) < 70
            and util.get_angle(landmark_list[9], landmark_list[10], landmark_list[12])
            < 70
            and util.get_angle(landmark_list[13], landmark_list[14], landmark_list[16])
            < 70
            and util.get_angle(landmark_list[17], landmark_list[18], landmark_list[20])
            < 70
            and thumb_index_dist > 100
        )

    # --------------------------------------------------
    # SCREENSHOT GESTURE
    # --------------------------------------------------

    def screenshot(self, landmark_list, thumb_index_dist):

        return (
            util.get_angle(landmark_list[5], landmark_list[6], landmark_list[8]) < 50
            and util.get_angle(landmark_list[9], landmark_list[10], landmark_list[12])
            < 50
            and util.get_angle(landmark_list[13], landmark_list[14], landmark_list[16])
            < 50
            and util.get_angle(landmark_list[17], landmark_list[18], landmark_list[20])
            < 50
            and thumb_index_dist < 50
        )

    # --------------------------------------------------
    # SCROLL DOWN
    # --------------------------------------------------

    def scroll_down(self, landmark_list, thumb_index_dist):

        angle_ring_finger = (
            util.get_angle(landmark_list[13], landmark_list[14], landmark_list[16]) < 50
            and util.get_angle(landmark_list[17], landmark_list[18], landmark_list[20])
            > 90
        )

        return angle_ring_finger and thumb_index_dist > 100

    # --------------------------------------------------
    # SCROLL UP
    # --------------------------------------------------

    def scroll_up(self, landmark_list):

        thumb_up = landmark_list[4][1] < landmark_list[3][1]
        pinky_up = landmark_list[20][1] < landmark_list[19][1]

        index_down = landmark_list[8][1] > landmark_list[7][1]
        middle_down = landmark_list[12][1] > landmark_list[11][1]
        ring_down = landmark_list[16][1] > landmark_list[15][1]

        return thumb_up and pinky_up and index_down and middle_down and ring_down

    # --------------------------------------------------
    # ALL FINGERS UP
    # --------------------------------------------------

    def all_fingers_up(self, landmark_list):

        return (
            util.get_angle(landmark_list[5], landmark_list[6], landmark_list[8]) > 60
            and util.get_angle(landmark_list[9], landmark_list[10], landmark_list[12])
            > 60
            and util.get_angle(landmark_list[13], landmark_list[14], landmark_list[16])
            > 60
            and util.get_angle(landmark_list[17], landmark_list[18], landmark_list[20])
            > 60
            and util.get_distance([landmark_list[4], landmark_list[5]]) < 50
        )

    # --------------------------------------------------
    # DRAG GESTURE
    # --------------------------------------------------

    def drag_gesture(self, landmark_list, thumb_index_dist):

        return (
            util.get_angle(landmark_list[5], landmark_list[6], landmark_list[8]) > 90
            and util.get_angle(landmark_list[9], landmark_list[10], landmark_list[12])
            < 70
            and util.get_angle(landmark_list[13], landmark_list[14], landmark_list[16])
            < 70
            and util.get_angle(landmark_list[17], landmark_list[18], landmark_list[20])
            > 90
            and thumb_index_dist < 130
        )

    # --------------------------------------------------
    # RELEASE DRAG
    # --------------------------------------------------

    def release_drag(self):

        if self.is_dragging:

            pyautogui.mouseUp(button="left")

            self.is_dragging = False

            print("Drag stopped")

    # --------------------------------------------------
    # RELEASE RESOURCES
    # --------------------------------------------------

    def release_resources(self):

        self.running = False

        self.release_drag()

        if self.cap.isOpened():

            self.cap.release()

        hands.close()

        print("Camera and MediaPipe resources released.")
