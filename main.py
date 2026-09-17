import cv2
import mediapipe as mp
import pyautogui
import random
import time
import os
from datetime import datetime

from pynput.mouse import Button, Controller

import util


# ============================================================
# SCREEN
# ============================================================

screen_width, screen_height = pyautogui.size()


# ============================================================
# MEDIAPIPE HANDS
# ============================================================

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    model_complexity=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
    max_num_hands=1
)


# ============================================================
# MOUSE
# ============================================================

mouse = Controller()


# ============================================================
# GESTURE CONTROL CLASS
# ============================================================

class GestureControl:

    def __init__(self):

        # Camera
        self.cap = cv2.VideoCapture(0)

        self.cap.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            640
        )

        self.cap.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            480
        )

        # Drawing
        self.draw = mp_draw

        # Mouse control
        self.mouse_movement_enabled = True

        # Drag state
        self.is_dragging = False

        # Cursor smoothing
        self.previous_x = None
        self.previous_y = None

        self.smoothing_factor = 0.5

        # Gesture cooldown
        self.last_action_time = 0
        self.action_cooldown = 0.5

        # Current gesture
        self.current_gesture = "No Gesture"

        # FPS
        self.previous_frame_time = time.time()

    # ========================================================
    # PROCESS CAMERA FRAME
    # ========================================================

    def process_frame(self):

        ret, frame = self.cap.read()

        if not ret:
            return None

        # Mirror image
        frame = cv2.flip(frame, 1)

        # Convert BGR -> RGB
        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        # MediaPipe processing
        processed = hands.process(rgb_frame)

        landmark_list = []

        if processed.multi_hand_landmarks:

            hand_landmarks = processed.multi_hand_landmarks[0]

            # Draw hand landmarks
            self.draw.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS
            )

            # Get normalized coordinates
            for lm in hand_landmarks.landmark:

                landmark_list.append(
                    (lm.x, lm.y)
                )

            # Detect gesture
            self.detect_gesture(
                landmark_list,
                processed
            )

        else:

            self.current_gesture = "No Hand"

            # Release mouse if hand disappears during drag
            if self.is_dragging:

                pyautogui.mouseUp(
                    button="left"
                )

                self.is_dragging = False

        # Draw information
        self.draw_information(frame)

        return frame

    # ========================================================
    # GESTURE DETECTION
    # ========================================================

    def detect_gesture(
        self,
        landmark_list,
        processed
    ):

        if len(landmark_list) < 21:

            self.current_gesture = "Unknown"

            return

        # ----------------------------------------------------
        # Get index finger tip
        # ----------------------------------------------------

        index_finger_tip = self.find_finger_tip(
            processed
        )

        # ----------------------------------------------------
        # Distance between thumb tip and index base
        # ----------------------------------------------------

        thumb_index_dist = util.get_distance(
            [
                landmark_list[4],
                landmark_list[5]
            ]
        )

        # ----------------------------------------------------
        # DRAG GESTURE
        #
        # Check this before normal mouse movement.
        # ----------------------------------------------------

        if self.drag_gesture(
            landmark_list,
            thumb_index_dist
        ):

            self.current_gesture = "DRAG"

            self.perform_drag(
                index_finger_tip
            )

            return

        # ----------------------------------------------------
        # MOUSE MOVEMENT
        # ----------------------------------------------------

        if (
            self.mouse_movement_enabled
            and self.all_fingers_up(landmark_list)
            and util.get_angle(
                landmark_list[5],
                landmark_list[6],
                landmark_list[8]
            ) > 90
        ):

            self.current_gesture = "MOVE"

            self.move_mouse(
                index_finger_tip
            )

            return

        # ----------------------------------------------------
        # LEFT CLICK
        # ----------------------------------------------------

        if self.left_click(
            landmark_list,
            thumb_index_dist
        ):

            self.current_gesture = "LEFT CLICK"

            if self.action_allowed():

                self.perform_left_click()

            return

        # ----------------------------------------------------
        # RIGHT CLICK
        # ----------------------------------------------------

        if self.right_click(
            landmark_list,
            thumb_index_dist
        ):

            self.current_gesture = "RIGHT CLICK"

            if self.action_allowed():

                self.perform_right_click()

            return

        # ----------------------------------------------------
        # DOUBLE CLICK
        # ----------------------------------------------------

        if self.double_click(
            landmark_list,
            thumb_index_dist
        ):

            self.current_gesture = "DOUBLE CLICK"

            if self.action_allowed():

                self.perform_double_click()

            return

        # ----------------------------------------------------
        # SCREENSHOT
        # ----------------------------------------------------

        if self.screenshot_gesture(
            landmark_list,
            thumb_index_dist
        ):

            self.current_gesture = "SCREENSHOT"

            if self.action_allowed():

                self.take_screenshot()

            return

        # ----------------------------------------------------
        # SCROLL DOWN
        # ----------------------------------------------------

        if self.scroll_down(
            landmark_list,
            thumb_index_dist
        ):

            self.current_gesture = "SCROLL DOWN"

            if self.action_allowed():

                pyautogui.scroll(-1)

            return

        # ----------------------------------------------------
        # SCROLL UP
        # ----------------------------------------------------

        if self.scroll_up(
            landmark_list
        ):

            self.current_gesture = "SCROLL UP"

            if self.action_allowed():

                pyautogui.scroll(1)

            return

        # ----------------------------------------------------
        # PAUSE / RESUME
        # ----------------------------------------------------

        if self.pause_gesture(
            landmark_list
        ):

            if self.action_allowed():

                self.mouse_movement_enabled = (
                    not self.mouse_movement_enabled
                )

                if self.mouse_movement_enabled:

                    self.current_gesture = "CONTROL ON"

                else:

                    self.current_gesture = "CONTROL PAUSED"

            return

        # ----------------------------------------------------
        # NO MATCH
        # ----------------------------------------------------

        self.current_gesture = "No Gesture"

    # ========================================================
    # ACTION COOLDOWN
    # ========================================================

    def action_allowed(self):

        current_time = time.time()

        if (
            current_time - self.last_action_time
            < self.action_cooldown
        ):

            return False

        self.last_action_time = current_time

        return True

    # ========================================================
    # FIND INDEX FINGER TIP
    # ========================================================

    def find_finger_tip(self, processed):

        if processed.multi_hand_landmarks:

            hand_landmarks = (
                processed.multi_hand_landmarks[0]
            )

            return hand_landmarks.landmark[
                mp_hands.HandLandmark.INDEX_FINGER_TIP
            ]

        return None

    # ========================================================
    # MOVE MOUSE
    # ========================================================

    def move_mouse(self, index_finger_tip):

        if index_finger_tip is None:
            return

        x = int(
            index_finger_tip.x * screen_width
        )

        y = int(
            index_finger_tip.y * screen_height
        )

        # ----------------------------------------------------
        # Cursor smoothing
        # ----------------------------------------------------

        if self.previous_x is None:

            self.previous_x = x
            self.previous_y = y

        else:

            self.previous_x = (
                self.previous_x
                + (
                    x - self.previous_x
                ) * self.smoothing_factor
            )

            self.previous_y = (
                self.previous_y
                + (
                    y - self.previous_y
                ) * self.smoothing_factor
            )

        smooth_x = int(self.previous_x)
        smooth_y = int(self.previous_y)

        # Keep cursor inside screen
        smooth_x = max(
            0,
            min(screen_width - 1, smooth_x)
        )

        smooth_y = max(
            0,
            min(screen_height - 1, smooth_y)
        )

        pyautogui.moveTo(
            smooth_x,
            smooth_y,
            duration=0.01
        )

    # ========================================================
    # LEFT CLICK
    # ========================================================

    def left_click(
        self,
        landmark_list,
        thumb_index_dist
    ):

        return (

            util.get_angle(
                landmark_list[5],
                landmark_list[6],
                landmark_list[8]
            ) < 50

            and

            util.get_angle(
                landmark_list[9],
                landmark_list[10],
                landmark_list[12]
            ) > 90

            and

            thumb_index_dist > 50
        )

    def perform_left_click(self):

        mouse.press(Button.left)

        time.sleep(0.1)

        mouse.release(Button.left)

    # ========================================================
    # RIGHT CLICK
    # ========================================================

    def right_click(
        self,
        landmark_list,
        thumb_index_dist
    ):

        return (

            util.get_angle(
                landmark_list[9],
                landmark_list[10],
                landmark_list[12]
            ) < 50

            and

            util.get_angle(
                landmark_list[5],
                landmark_list[6],
                landmark_list[8]
            ) > 90

            and

            thumb_index_dist > 50
        )

    def perform_right_click(self):

        mouse.press(Button.right)

        time.sleep(0.1)

        mouse.release(Button.right)

    # ========================================================
    # DOUBLE CLICK
    # ========================================================

    def double_click(
        self,
        landmark_list,
        thumb_index_dist
    ):

        return (

            util.get_angle(
                landmark_list[5],
                landmark_list[6],
                landmark_list[8]
            ) < 70

            and

            util.get_angle(
                landmark_list[9],
                landmark_list[10],
                landmark_list[12]
            ) < 70

            and

            util.get_angle(
                landmark_list[13],
                landmark_list[14],
                landmark_list[16]
            ) < 70

            and

            util.get_angle(
                landmark_list[17],
                landmark_list[18],
                landmark_list[20]
            ) < 70

            and

            thumb_index_dist > 100
        )

    def perform_double_click(self):

        mouse.click(
            Button.left,
            2
        )

    # ========================================================
    # SCREENSHOT GESTURE
    # ========================================================

    def screenshot_gesture(
        self,
        landmark_list,
        thumb_index_dist
    ):

        # Example gesture:
        # index + middle extended,
        # ring + pinky folded.

        index_up = (
            util.get_angle(
                landmark_list[5],
                landmark_list[6],
                landmark_list[8]
            ) > 90
        )

        middle_up = (
            util.get_angle(
                landmark_list[9],
                landmark_list[10],
                landmark_list[12]
            ) > 90
        )

        ring_down = (
            util.get_angle(
                landmark_list[13],
                landmark_list[14],
                landmark_list[16]
            ) < 70
        )

        pinky_down = (
            util.get_angle(
                landmark_list[17],
                landmark_list[18],
                landmark_list[20]
            ) < 70
        )

        return (
            index_up
            and middle_up
            and ring_down
            and pinky_down
            and thumb_index_dist > 50
        )

    # ========================================================
    # TAKE SCREENSHOT
    # ========================================================

    def take_screenshot(self):

        pictures_path = os.path.join(
            os.path.dirname(
                os.path.abspath(__file__)
            ),
            "Picture"
        )

        if not os.path.exists(pictures_path):

            os.makedirs(pictures_path)

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        screenshot_filename = (
            f"screenshot_{timestamp}.png"
        )

        screenshot_path = os.path.join(
            pictures_path,
            screenshot_filename
        )

        image = pyautogui.screenshot()

        image.save(
            screenshot_path
        )

        print(
            f"Screenshot saved to: "
            f"{screenshot_path}"
        )

    # ========================================================
    # SCROLL DOWN
    # ========================================================

    def scroll_down(
        self,
        landmark_list,
        thumb_index_dist
    ):

        ring_finger_down = (

            util.get_angle(
                landmark_list[13],
                landmark_list[14],
                landmark_list[16]
            ) < 50

            and

            util.get_angle(
                landmark_list[17],
                landmark_list[18],
                landmark_list[20]
            ) > 90
        )

        return (
            ring_finger_down
            and thumb_index_dist > 100
        )

    # ========================================================
    # SCROLL UP
    # ========================================================

    def scroll_up(
        self,
        landmark_list
    ):

        thumb_up = (
            landmark_list[4][1]
            < landmark_list[3][1]
        )

        pinky_up = (
            landmark_list[20][1]
            < landmark_list[19][1]
        )

        index_down = (
            landmark_list[8][1]
            > landmark_list[7][1]
        )

        middle_down = (
            landmark_list[12][1]
            > landmark_list[11][1]
        )

        ring_down = (
            landmark_list[16][1]
            > landmark_list[15][1]
        )

        return (
            thumb_up
            and pinky_up
            and index_down
            and middle_down
            and ring_down
        )

    # ========================================================
    # ALL FINGERS UP
    # ========================================================

    def all_fingers_up(
        self,
        landmark_list
    ):

        return (

            util.get_angle(
                landmark_list[5],
                landmark_list[6],
                landmark_list[8]
            ) > 60

            and

            util.get_angle(
                landmark_list[9],
                landmark_list[10],
                landmark_list[12]
            ) > 60

            and

            util.get_angle(
                landmark_list[13],
                landmark_list[14],
                landmark_list[16]
            ) > 60

            and

            util.get_angle(
                landmark_list[17],
                landmark_list[18],
                landmark_list[20]
            ) > 60

            and

            util.get_distance(
                [
                    landmark_list[4],
                    landmark_list[5]
                ]
            ) < 50
        )

    # ========================================================
    # DRAG GESTURE
    # ========================================================

    def drag_gesture(
        self,
        landmark_list,
        thumb_index_dist
    ):

        return (

            util.get_angle(
                landmark_list[5],
                landmark_list[6],
                landmark_list[8]
            ) > 90

            and

            util.get_angle(
                landmark_list[9],
                landmark_list[10],
                landmark_list[12]
            ) < 70

            and

            util.get_angle(
                landmark_list[13],
                landmark_list[14],
                landmark_list[16]
            ) < 70

            and

            util.get_angle(
                landmark_list[17],
                landmark_list[18],
                landmark_list[20]
            ) > 90

            and

            thumb_index_dist < 130
        )

    # ========================================================
    # PERFORM DRAG
    # ========================================================

    def perform_drag(
        self,
        index_finger_tip
    ):

        if index_finger_tip is None:
            return

        x = int(
            index_finger_tip.x * screen_width
        )

        y = int(
            index_finger_tip.y * screen_height
        )

        if not self.is_dragging:

            pyautogui.mouseDown(
                button="left"
            )

            self.is_dragging = True

            print(
                "Drag started"
            )

        pyautogui.moveTo(
            x,
            y,
            duration=0.05
        )

    # ========================================================
    # PAUSE / RESUME GESTURE
    # ========================================================

    def pause_gesture(
        self,
        landmark_list
    ):

        # Example:
        # thumb + pinky up,
        # other fingers down.

        thumb_up = (
            landmark_list[4][1]
            < landmark_list[3][1]
        )

        pinky_up = (
            landmark_list[20][1]
            < landmark_list[19][1]
        )

        index_down = (
            landmark_list[8][1]
            > landmark_list[7][1]
        )

        middle_down = (
            landmark_list[12][1]
            > landmark_list[11][1]
        )

        ring_down = (
            landmark_list[16][1]
            > landmark_list[15][1]
        )

        return (
            thumb_up
            and pinky_up
            and index_down
            and middle_down
            and ring_down
        )

    # ========================================================
    # DRAW INFORMATION
    # ========================================================

    def draw_information(
        self,
        frame
    ):

        # FPS
        current_time = time.time()

        fps = 1 / max(
            current_time - self.previous_frame_time,
            0.001
        )

        self.previous_frame_time = current_time

        # Gesture
        cv2.putText(
            frame,
            f"Gesture: {self.current_gesture}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        # FPS
        cv2.putText(
            frame,
            f"FPS: {fps:.1f}",
            (20, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        # Control status
        status = (
            "ACTIVE"
            if self.mouse_movement_enabled
            else "PAUSED"
        )

        cv2.putText(
            frame,
            f"Control: {status}",
            (20, 110),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        # Exit instruction
        cv2.putText(
            frame,
            "Press Q to quit",
            (20, 450),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

    # ========================================================
    # RELEASE RESOURCES
    # ========================================================

    def release_resources(self):

        if self.is_dragging:

            pyautogui.mouseUp(
                button="left"
            )

            self.is_dragging = False

        self.cap.release()

        cv2.destroyAllWindows()


# ============================================================
# MAIN PROGRAM
# ============================================================

def main():

    controller = GestureControl()

    try:

        while True:

            frame = controller.process_frame()

            if frame is None:

                print(
                    "Unable to read camera frame."
                )

                break

            cv2.imshow(
                "Hand Gesture Control",
                frame
            )

            # Press Q to quit
            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                break

    except KeyboardInterrupt:

        print(
            "\nProgram stopped."
        )

    finally:

        controller.release_resources()


# ============================================================
# START PROGRAM
# ============================================================

if __name__ == "__main__":

    main()