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
    
    # Shape: (num_frames, 17, 3)
    kpts_array = np.array(keypoints_list)
    
    # ========== 1. BASELINE: Mean Position (34 features) ==========
    
    for kp_idx in range(num_keypoints):
        x_values = kpts_array[:, kp_idx, 0]
        y_values = kpts_array[:, kp_idx, 1]

        mean_x = np.mean(x_values)
        mean_y = np.mean(y_values)

        features.append(mean_x)
        features.append(mean_y)
    # ========== 2. Standard Deviation -(34 features) ==========
    # important: classify standing (low std) vs jumping_jack (high std)
    
    for kp_idx in range(num_keypoints):
        x_values = kpts_array[:, kp_idx, 0]
        y_values = kpts_array[:, kp_idx, 1]

        std_x = np.std(x_values)
        std_y = np.std(y_values)

        features.append(std_x)
        features.append(std_y)

    # ========== 3. Range of Motion - max and min (34 features) ==========
    # important: classify standing (low range) vs jumping_jack (high range)

    for kp_idx in range(num_keypoints):
        x_values = kpts_array[:, kp_idx, 0]
        y_values = kpts_array[:, kp_idx, 1]
        
        range_x = np.max(x_values) - np.min(x_values)
        range_y = np.max(y_values) - np.min(y_values)
        
        features.append(range_x)
        features.append(range_y)
    
    return features

    # ========== 4. left-right symmetry - squat vs lunge (12 features) ==========
    # squat: left-right symmetry; lunge: left-right asymmetry

    # left and right wrist y position difference
    left_wrist_y = np.mean(kpts_array[:, LEFT_WRIST, 1])
    right_wrist_y = np.mean(kpts_array[:, RIGHT_WRIST, 1])
    features.append(abs(left_wrist_y - right_wrist_y))
    
    # left and right ankle y position difference
    left_ankle_y = np.mean(kpts_array[:, LEFT_ANKLE, 1])
    right_ankle_y = np.mean(kpts_array[:, RIGHT_ANKLE, 1])
    features.append(abs(left_ankle_y - right_ankle_y))
    
    # left and right knee y position difference
    left_knee_y = np.mean(kpts_array[:, LEFT_KNEE, 1])
    right_knee_y = np.mean(kpts_array[:, RIGHT_KNEE, 1])
    features.append(abs(left_knee_y - right_knee_y))
    
    # left and right hip y position difference
    left_hip_y = np.mean(kpts_array[:, LEFT_HIP, 1])
    right_hip_y = np.mean(kpts_array[:, RIGHT_HIP, 1])
    features.append(abs(left_hip_y - right_hip_y))

    # left and right knee range, Difference in knee flexion between the left and right knees 
    left_knee_range = np.max(kpts_array[:, LEFT_KNEE, 1]) - np.min(kpts_array[:, LEFT_KNEE, 1])
    right_knee_range = np.max(kpts_array[:, RIGHT_KNEE, 1]) - np.min(kpts_array[:, RIGHT_KNEE, 1])
    features.append(abs(left_knee_range - right_knee_range))
    
    # left and right shoulder y position difference
    left_shoulder_y = np.mean(kpts_array[:, LEFT_SHOULDER, 1])
    right_shoulder_y = np.mean(kpts_array[:, RIGHT_SHOULDER, 1])
    features.append(abs(left_shoulder_y - right_shoulder_y))
    
    # left and right wrist range, Difference in wrist flexion between the left and right wrists
    left_wrist_range = np.max(kpts_array[:, LEFT_WRIST, 1]) - np.min(kpts_array[:, LEFT_WRIST, 1])
    right_wrist_range = np.max(kpts_array[:, RIGHT_WRIST, 1]) - np.min(kpts_array[:, RIGHT_WRIST, 1])
    features.append(abs(left_wrist_range - right_wrist_range))

    # left and right ankle range, Difference in ankle flexion between the left and right ankles
    left_ankle_range = np.max(kpts_array[:, LEFT_ANKLE, 1]) - np.min(kpts_array[:, LEFT_ANKLE, 1])
    right_ankle_range = np.max(kpts_array[:, RIGHT_ANKLE, 1]) - np.min(kpts_array[:, RIGHT_ANKLE, 1])
    features.append(abs(left_ankle_range - right_ankle_range))
    
    # left and right knee x position difference
    left_knee_x = np.mean(kpts_array[:, LEFT_KNEE, 0])
    right_knee_x = np.mean(kpts_array[:, RIGHT_KNEE, 0])
    features.append(abs(left_knee_x - right_knee_x))
    
    # left and right ankle x position difference
    left_ankle_x = np.mean(kpts_array[:, LEFT_ANKLE, 0])
    right_ankle_x = np.mean(kpts_array[:, RIGHT_ANKLE, 0])
    features.append(abs(left_ankle_x - right_ankle_x))
    
    # left and right hip x position difference
    left_hip_x = np.mean(kpts_array[:, LEFT_HIP, 0])
    right_hip_x = np.mean(kpts_array[:, RIGHT_HIP, 0])
    features.append(abs(left_hip_x - right_hip_x))
    
    # left and right wrist x position difference
    left_wrist_x = np.mean(kpts_array[:, LEFT_WRIST, 0])
    right_wrist_x = np.mean(kpts_array[:, RIGHT_WRIST, 0])
    features.append(abs(left_wrist_x - right_wrist_x))

    # ========== 5. key joint angles(8 features) ==========
    
    def calculate_angle(p1, p2, p3):
        """Calculate angle at p2 formed by p1-p2-p3."""
        v1 = p1 - p2
        v2 = p3 - p2
        
        cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-6)
        cos_angle = np.clip(cos_angle, -1.0, 1.0)
        angle = np.arccos(cos_angle)
        return np.degrees(angle)

    # calculate angles for each frame and take average
    left_knee_angles = []
    right_knee_angles = []
    left_elbow_angles = []
    right_elbow_angles = []

    for frame in kpts_array:
        # left knee angle: hip(11) - knee(13) - ankle(15)
        if frame[11][2] > 0.3 and frame[13][2] > 0.3 and frame[15][2] > 0.3:
            angle = calculate_angle(frame[11][:2], frame[13][:2], frame[15][:2])
            left_knee_angles.append(angle)
        
        # right knee angle: hip(12) - knee(14) - ankle(16)
        if frame[12][2] > 0.3 and frame[14][2] > 0.3 and frame[16][2] > 0.3:
            angle = calculate_angle(frame[12][:2], frame[14][:2], frame[16][:2])
            right_knee_angles.append(angle)
        
        # left elbow angle: shoulder(5) - elbow(7) - wrist(9)
        if frame[5][2] > 0.3 and frame[7][2] > 0.3 and frame[9][2] > 0.3:
            angle = calculate_angle(frame[5][:2], frame[7][:2], frame[9][:2])
            left_elbow_angles.append(angle)
        
        # right elbow angle: shoulder(6) - elbow(8) - wrist(10)
        if frame[6][2] > 0.3 and frame[8][2] > 0.3 and frame[10][2] > 0.3:
            angle = calculate_angle(frame[6][:2], frame[8][:2], frame[10][:2])
            right_elbow_angles.append(angle)

    # append angle features
    features.append(np.mean(left_knee_angles) if left_knee_angles else 180)
    features.append(np.std(left_knee_angles) if left_knee_angles else 0)
    features.append(np.mean(right_knee_angles) if right_knee_angles else 180)
    features.append(np.std(right_knee_angles) if right_knee_angles else 0)
    features.append(np.mean(left_elbow_angles) if left_elbow_angles else 180)
    features.append(np.std(left_elbow_angles) if left_elbow_angles else 0)
    features.append(np.mean(right_elbow_angles) if right_elbow_angles else 180)
    features.append(np.std(right_elbow_angles) if right_elbow_angles else 0)

    # ========== 6. body height and width (4 features) ==========
    # normalized features

    # body height (average distance from nose to ankles)
    nose_y = np.mean(kpts_array[:, NOSE, 1])
    avg_ankle_y = np.mean([np.mean(kpts_array[:, LEFT_ANKLE, 1]), 
                            np.mean(kpts_array[:, RIGHT_ANKLE, 1])])
    body_height = abs(avg_ankle_y - nose_y)
    features.append(body_height)
    
    # shoulder width
    shoulder_width = abs(np.mean(kpts_array[:, LEFT_SHOULDER, 0]) - 
                         np.mean(kpts_array[:, RIGHT_SHOULDER, 0]))
    features.append(shoulder_width)
    
    # hip width
    hip_width = abs(np.mean(kpts_array[:, LEFT_HIP, 0]) - 
                    np.mean(kpts_array[:, RIGHT_HIP, 0]))
    features.append(hip_width)
    
    # arm span (distance between wrists)
    wrist_width = abs(np.mean(kpts_array[:, LEFT_WRIST, 0]) - 
                      np.mean(kpts_array[:, RIGHT_WRIST, 0]))
    features.append(wrist_width)
    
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
    import socket
    import json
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

    # ===== Task 4: Show on Whisplay LCD =====
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5.0)
        sock.connect(("10.12.194.1", 8767))
        # Read welcome
        buf = ""
        while "\n" not in buf:
            buf += sock.recv(4096).decode()
        # Send WRITE
        gesture_name = prediction.replace('_', ' ')
        cmd = {"cmd": "WRITE", "lines": [gesture_name, f"Conf: {confidence:.0%}"],
               "font_size": 30, "fg": 0xFFFF, "bg": 0x0000}
        sock.sendall((json.dumps(cmd) + "\n").encode())
        buf = ""
        while "\n" not in buf:
            buf += sock.recv(4096).decode()
        # Disconnect
        sock.sendall((json.dumps({"cmd": "DISCONNECT"}) + "\n").encode())
        sock.close()
        print(f"✓ Display: {gesture_name} ({confidence:.0%})")
    except Exception as e:
        print(f"Display error: {e}")
    # ==========================================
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
