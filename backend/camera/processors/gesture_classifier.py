"""Pose estimation processor with feature extraction for gesture classification."""

import cv2
import numpy as np
from camera.processor import register_processor


# COCO Keypoint indices - use these to access specific body parts
NOSE = 0              # Face
LEFT_EYE, RIGHT_EYE = 1, 2
LEFT_EAR, RIGHT_EAR = 3, 4
LEFT_SHOULDER, RIGHT_SHOULDER = 5, 6    # Upper body
LEFT_ELBOW, RIGHT_ELBOW = 7, 8
LEFT_WRIST, RIGHT_WRIST = 9, 10
LEFT_HIP, RIGHT_HIP = 11, 12            # Lower body
LEFT_KNEE, RIGHT_KNEE = 13, 14
LEFT_ANKLE, RIGHT_ANKLE = 15, 16

SKELETON = [
    (LEFT_SHOULDER, LEFT_ELBOW), (LEFT_ELBOW, LEFT_WRIST),
    (RIGHT_SHOULDER, RIGHT_ELBOW), (RIGHT_ELBOW, RIGHT_WRIST),
    (LEFT_SHOULDER, RIGHT_SHOULDER), (LEFT_SHOULDER, LEFT_HIP), (RIGHT_SHOULDER, RIGHT_HIP), (LEFT_HIP, RIGHT_HIP),
    (LEFT_HIP, LEFT_KNEE), (LEFT_KNEE, LEFT_ANKLE), (RIGHT_HIP, RIGHT_KNEE), (RIGHT_KNEE, RIGHT_ANKLE),
]

_pose_model = None


def get_pose_model():
    global _pose_model
    if _pose_model is None:
        from ultralytics import YOLO
        import torch
        _pose_model = YOLO('yolo11m-pose.pt')
        if torch.backends.mps.is_available():
            _pose_model.to('mps')
        elif torch.cuda.is_available():
            _pose_model.to('cuda')
    return _pose_model


def extract_features(keypoints_list):
    """
    Extract mean x,y position for each keypoint. Returns list of 34 features.

    IMPORTANT: Must match the training notebook exactly!

    TODO: Improve accuracy by adding std, velocity, angles, or normalization.
    """
    num_keypoints = 17
    features = []

    for kp_idx in range(num_keypoints):
        x_values = []
        y_values = []
        for frame in keypoints_list:
            x_values.append(frame[kp_idx][0])
            y_values.append(frame[kp_idx][1])

        mean_x = sum(x_values) / len(x_values)
        mean_y = sum(y_values) / len(y_values)

        features.append(mean_x)
        features.append(mean_y)

    return features


def predict_gesture(keypoints_list, model_path):
    """
    Predict gesture from a sequence of keypoints.

    Args:
        keypoints_list: List of keypoint arrays from multiple frames.
                        Each element is a (17, 3) array of [x, y, confidence].
        model_path: Path to the trained model file (.joblib)

    Returns:
        tuple: (predicted_label, confidence) where:
            - predicted_label: String name of the predicted gesture (e.g., "jumping_jack")
            - confidence: Float between 0 and 1 indicating prediction confidence

    Returns (None, 0.0) if prediction fails.

    Example usage:
        label, conf = predict_gesture(keypoints, "./gesture_model.joblib")
        print(f"Predicted: {label} ({conf:.0%})")

    TODO: You can extend this function to also trigger actions like:
        - Sending results to the display (whisplay.display_client)
        - Playing audio feedback (whisplay.audio_client)
    """
    import joblib
    from pathlib import Path

    model_path = Path(model_path)

    # Check model exists
    if not model_path.exists():
        print(f"Model not found: {model_path}")
        return None, 0.0

    # Check we have enough keypoints
    if len(keypoints_list) < 10:
        print("Not enough keypoints for prediction")
        return None, 0.0

    # Extract features and predict
    features = extract_features(keypoints_list)
    features_array = np.array(features).reshape(1, -1)

    model = joblib.load(model_path)
    prediction = model.predict(features_array)[0]

    # Get confidence if available
    if hasattr(model, 'predict_proba'):
        confidence = float(max(model.predict_proba(features_array)[0]))
    else:
        confidence = 1.0

    return prediction, confidence


@register_processor(
    name="Pose Estimation",
    description="YOLO pose estimation with skeleton overlay"
)
def pose_estimation(frame: np.ndarray, history: list, state: dict):
    """Pose estimation with skeleton drawing."""
    frame_out = frame.copy()
    results = get_pose_model()(frame, conf=0.25, verbose=False)[0]
    keypoints_list = []
    num_people = 0

    if results.keypoints is not None and len(results.keypoints.data) > 0:
        num_people = len(results.keypoints.data)
        kpts = results.keypoints.data[0].cpu().numpy()
        keypoints_list.append(kpts)

        for s, e in SKELETON:
            if kpts[s][2] > 0.5 and kpts[e][2] > 0.5:
                cv2.line(frame_out, (int(kpts[s][0]), int(kpts[s][1])),
                         (int(kpts[e][0]), int(kpts[e][1])), (0, 255, 0), 2)
        for kpt in kpts:
            if kpt[2] > 0.5:
                cv2.circle(frame_out, (int(kpt[0]), int(kpt[1])), 4, (0, 0, 255), -1)

    return {'frame': frame_out, 'display': {'People': num_people}, 'keypoints': keypoints_list}
