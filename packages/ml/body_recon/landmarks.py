"""2D pose landmarks via MediaPipe's legacy `solutions.pose` API (bundles its
own model, no separate model-file download needed - simplest CPU-friendly
option for Phase 1)."""

from dataclasses import dataclass

import mediapipe as mp
import numpy as np

_POSE = mp.solutions.pose

# A subset of MediaPipe's 33 landmarks we actually need.
NOSE = 0
LEFT_SHOULDER, RIGHT_SHOULDER = 11, 12
LEFT_HIP, RIGHT_HIP = 23, 24
LEFT_ANKLE, RIGHT_ANKLE = 27, 28
LEFT_HEEL, RIGHT_HEEL = 29, 30

VISIBILITY_THRESHOLD = 0.5


@dataclass
class PoseResult:
    landmarks: np.ndarray  # (33, 4): x, y (normalized 0-1), z, visibility
    image_width: int
    image_height: int

    def visible(self, index: int) -> bool:
        return self.landmarks[index, 3] >= VISIBILITY_THRESHOLD

    def px(self, index: int) -> tuple[float, float]:
        """Pixel coordinates for a landmark."""
        x, y = self.landmarks[index, 0], self.landmarks[index, 1]
        return x * self.image_width, y * self.image_height


class FramingError(Exception):
    """Raised when the photo doesn't look like a usable full-body shot."""


def detect_pose(image_rgb: np.ndarray) -> PoseResult:
    h, w = image_rgb.shape[:2]
    with _POSE.Pose(static_image_mode=True, model_complexity=1) as pose:
        result = pose.process(image_rgb)

    if not result.pose_landmarks:
        raise FramingError("no person detected in the photo")

    landmarks = np.array(
        [[lm.x, lm.y, lm.z, lm.visibility] for lm in result.pose_landmarks.landmark],
        dtype=np.float32,
    )
    pose_result = PoseResult(landmarks=landmarks, image_width=w, image_height=h)

    required = [NOSE, LEFT_SHOULDER, RIGHT_SHOULDER, LEFT_HIP, RIGHT_HIP, LEFT_ANKLE, RIGHT_ANKLE]
    missing = [i for i in required if not pose_result.visible(i)]
    if missing:
        raise FramingError(
            "photo doesn't look like a full-body shot (some body parts aren't visible) - "
            "please use a photo with your whole body, head to feet, clearly visible"
        )

    return pose_result


def estimate_pixel_height(pose_result: PoseResult) -> float:
    """Approximate head-to-foot pixel height. Top of head is estimated as a
    small offset above the nose (nose isn't the head's top point); this is a
    rough approximation, not an anatomical measurement."""
    _, nose_y = pose_result.px(NOSE)
    _, l_shoulder_y = pose_result.px(LEFT_SHOULDER)
    _, r_shoulder_y = pose_result.px(RIGHT_SHOULDER)
    shoulder_y = (l_shoulder_y + r_shoulder_y) / 2
    head_offset = abs(shoulder_y - nose_y) * 0.6
    top_y = nose_y - head_offset

    _, l_ankle_y = pose_result.px(LEFT_ANKLE)
    _, r_ankle_y = pose_result.px(RIGHT_ANKLE)
    bottom_y = max(l_ankle_y, r_ankle_y)

    return bottom_y - top_y
