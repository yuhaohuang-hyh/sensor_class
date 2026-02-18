"""IMU gesture classifier: feature extraction and prediction.

Parallel to camera/processors/gesture_classifier.py but for IMU timeseries data.
Records raw 12-channel IMU samples and uses statistical features for classification.
"""

import numpy as np
from typing import List, Dict, Any, Optional, Tuple


# The 12 IMU channels used for feature extraction
IMU_CHANNELS = ['ax', 'ay', 'az', 'gx', 'gy', 'gz', 'r', 'p', 'y', 'mx', 'my', 'mz']


def extract_features(samples_list: List[Dict[str, Any]]) -> List[float]:
    """
    Extract statistical features from a sequence of IMU samples.

    For each of the 12 IMU channels, computes: mean, std, min, max → 48 features total.

    IMPORTANT: Must match the training pipeline exactly!

    TODO: Students can improve accuracy by adding:
        - FFT-based frequency features
        - Signal energy
        - Zero-crossing rate
        - Inter-axis correlations
        - Jerk (derivative of acceleration)

    Args:
        samples_list: List of IMU sample dicts, each containing keys
                      ax, ay, az, gx, gy, gz, r, p, y, mx, my, mz

    Returns:
        List of 48 float features (4 stats × 12 channels)
    """
    features = []

    for channel in IMU_CHANNELS:
        values = [sample.get(channel, 0) for sample in samples_list]
        arr = np.array(values, dtype=np.float64)

        features.append(float(np.mean(arr)))
        features.append(float(np.std(arr)))
        features.append(float(np.min(arr)))
        features.append(float(np.max(arr)))

    return features


def predict_gesture(samples_list: List[Dict[str, Any]], model_path: str) -> Tuple[Optional[str], float]:
    """
    Predict gesture from a sequence of IMU samples.

    Args:
        samples_list: List of IMU sample dicts from the recording window.
                      Each dict has keys: ax, ay, az, gx, gy, gz, r, p, y, mx, my, mz
        model_path: Path to the trained model file (.joblib)

    Returns:
        tuple: (predicted_label, confidence) where:
            - predicted_label: String name of the predicted gesture (e.g., "walking")
            - confidence: Float between 0 and 1 indicating prediction confidence

    Returns (None, 0.0) if prediction fails.

    Example usage:
        label, conf = predict_gesture(samples, "./imu_gesture_model.joblib")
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

    # Check we have enough samples (at least ~0.5s of data at typical rates)
    if len(samples_list) < 10:
        print("Not enough IMU samples for prediction")
        return None, 0.0

    # Extract features and predict
    features = extract_features(samples_list)
    features_array = np.array(features).reshape(1, -1)

    model = joblib.load(model_path)
    prediction = model.predict(features_array)[0]

    # Get confidence if available
    if hasattr(model, 'predict_proba'):
        confidence = float(max(model.predict_proba(features_array)[0]))
    else:
        confidence = 1.0

    return prediction, confidence
