import numpy as np


def get_angle(a, b, c):
    """
    Calculate the angle between three points.

    Args:
        a: First landmark.
        b: Middle landmark (joint).
        c: Third landmark.

    Returns:
        Angle in degrees (0-180).
    """

    radians = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(
        a[1] - b[1], a[0] - b[0]
    )

    angle = np.abs(np.degrees(radians))

    # Normalize angle to the range 0-180
    angle = (angle + 180) % 360 - 180

    return np.abs(angle)


def get_distance(landmark_list):
    """
    Calculate the distance between two normalized landmarks.

    Args:
        landmark_list: List containing two (x, y) coordinates.

    Returns:
        Scaled distance between 0 and 1000.
    """

    if landmark_list is None or len(landmark_list) < 2:
        return None

    (x1, y1), (x2, y2) = landmark_list[:2]

    distance = np.hypot(x2 - x1, y2 - y1)

    return float(np.interp(distance, [0, 1], [0, 1000]))
