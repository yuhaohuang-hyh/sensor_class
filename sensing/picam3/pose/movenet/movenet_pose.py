"""
MoveNet Pose Estimation for Raspberry Pi Zero 2W
Optimized for limited resources using Lightning INT8 model
"""

import numpy as np
from tflite_runtime.interpreter import Interpreter
from typing import Dict, List, Tuple, Optional
import time


# MoveNet keypoint indices
KEYPOINT_DICT = {
    'nose': 0,
    'left_eye': 1,
    'right_eye': 2,
    'left_ear': 3,
    'right_ear': 4,
    'left_shoulder': 5,
    'right_shoulder': 6,
    'left_elbow': 7,
    'right_elbow': 8,
    'left_wrist': 9,
    'right_wrist': 10,
    'left_hip': 11,
    'right_hip': 12,
    'left_knee': 13,
    'right_knee': 14,
    'left_ankle': 15,
    'right_ankle': 16
}

# Skeleton connections for drawing
KEYPOINT_EDGES = [
    (0, 1), (0, 2),           # nose to eyes
    (1, 3), (2, 4),           # eyes to ears
    (0, 5), (0, 6),           # nose to shoulders
    (5, 7), (7, 9),           # left arm
    (6, 8), (8, 10),          # right arm
    (5, 6),                   # shoulders
    (5, 11), (6, 12),         # shoulders to hips
    (11, 12),                 # hips
    (11, 13), (13, 15),       # left leg
    (12, 14), (14, 16),       # right leg
]


class MoveNetPose:
    """
    MoveNet Lightning pose estimator optimized for Raspberry Pi Zero 2W
    """
    
    def __init__(self, model_path: str = "movenet_lightning_int8.tflite", num_threads: int = 4):
        """
        Initialize the MoveNet interpreter
        
        Args:
            model_path: Path to the TFLite model file
            num_threads: Number of CPU threads to use (Pi Zero 2W has 4 cores)
        """
        self.interpreter = Interpreter(model_path=model_path, num_threads=num_threads)
        self.interpreter.allocate_tensors()
        
        self.input_details = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()
        
        # Get input dimensions
        self.input_shape = self.input_details[0]['shape']
        self.input_height = self.input_shape[1]
        self.input_width = self.input_shape[2]
        self.input_dtype = self.input_details[0]['dtype']
        
        print(f"Model loaded: input shape {self.input_shape}, dtype {self.input_dtype}")
        print(f"Using {num_threads} threads")
    
    def preprocess(self, image: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Preprocess image for MoveNet inference using letterboxing
        
        Args:
            image: Input image as numpy array (H, W, 3) in RGB format
            
        Returns:
            Tuple of (preprocessed tensor, letterboxed image for visualization)
        """
        import cv2
        
        h, w = image.shape[:2]
        target_size = max(self.input_width, self.input_height)
        
        # Calculate letterbox padding to make square
        if h > w:
            # Portrait: add horizontal padding
            pad_total = h - w
            pad_left = pad_total // 2
            pad_right = pad_total - pad_left
            padded = cv2.copyMakeBorder(image, 0, 0, pad_left, pad_right, 
                                         cv2.BORDER_CONSTANT, value=(0, 0, 0))
        elif w > h:
            # Landscape: add vertical padding
            pad_total = w - h
            pad_top = pad_total // 2
            pad_bottom = pad_total - pad_top
            padded = cv2.copyMakeBorder(image, pad_top, pad_bottom, 0, 0,
                                         cv2.BORDER_CONSTANT, value=(0, 0, 0))
        else:
            # Already square
            padded = image
        
        # Resize to model input size (now aspect-ratio preserving)
        letterboxed = cv2.resize(padded, (self.input_width, self.input_height))
        
        # Add batch dimension
        input_tensor = np.expand_dims(letterboxed, axis=0)
        
        # Convert to expected dtype (uint8 for INT8 model)
        if self.input_dtype == np.uint8:
            input_tensor = input_tensor.astype(np.uint8)
        else:
            # For float models, normalize to [0, 1] or [-1, 1]
            input_tensor = input_tensor.astype(np.float32) / 255.0
        
        return input_tensor, letterboxed
    
    def detect(self, image: np.ndarray) -> Tuple[np.ndarray, float, np.ndarray]:
        """
        Run pose detection on an image
        
        Args:
            image: Input image as numpy array (H, W, 3) in RGB format
            
        Returns:
            Tuple of (keypoints array [17, 3], inference time in ms, letterboxed frame)
            Each keypoint has [y, x, confidence] normalized to [0, 1]
            The letterboxed frame is the exact 192x192 image that was processed
        """
        # Preprocess with letterboxing
        input_tensor, letterboxed_frame = self.preprocess(image)
        
        # Run inference
        start_time = time.perf_counter()
        self.interpreter.set_tensor(self.input_details[0]['index'], input_tensor)
        self.interpreter.invoke()
        keypoints_with_scores = self.interpreter.get_tensor(self.output_details[0]['index'])
        inference_time = (time.perf_counter() - start_time) * 1000
        
        # Output shape is [1, 1, 17, 3] - reshape to [17, 3]
        keypoints = keypoints_with_scores[0, 0, :, :]
        
        return keypoints, inference_time, letterboxed_frame
    
    def get_keypoints_pixels(self, keypoints: np.ndarray, 
                              image_height: int, 
                              image_width: int,
                              threshold: float = 0.3) -> Dict[str, Tuple[int, int, float]]:
        """
        Convert normalized keypoints to pixel coordinates
        
        Args:
            keypoints: Keypoints array [17, 3] with [y, x, confidence]
            image_height: Original image height
            image_width: Original image width
            threshold: Minimum confidence threshold
            
        Returns:
            Dictionary mapping keypoint names to (x, y, confidence) tuples
        """
        result = {}
        for name, idx in KEYPOINT_DICT.items():
            y, x, conf = keypoints[idx]
            if conf >= threshold:
                pixel_x = int(x * image_width)
                pixel_y = int(y * image_height)
                result[name] = (pixel_x, pixel_y, conf)
        return result


def draw_keypoints(image: np.ndarray, 
                   keypoints: np.ndarray, 
                   threshold: float = 0.3,
                   radius: int = 5,
                   color: Tuple[int, int, int] = (0, 255, 0)) -> np.ndarray:
    """
    Draw keypoints on an image
    
    Args:
        image: Input image (will be modified in place)
        keypoints: Keypoints array [17, 3]
        threshold: Minimum confidence to draw
        radius: Circle radius for keypoints
        color: BGR color tuple
        
    Returns:
        Image with keypoints drawn
    """
    import cv2
    
    h, w = image.shape[:2]
    
    for i, (y, x, conf) in enumerate(keypoints):
        if conf >= threshold:
            px = int(x * w)
            py = int(y * h)
            cv2.circle(image, (px, py), radius, color, -1)
    
    return image


def draw_skeleton(image: np.ndarray,
                  keypoints: np.ndarray,
                  threshold: float = 0.3,
                  thickness: int = 2,
                  color: Tuple[int, int, int] = (0, 255, 255)) -> np.ndarray:
    """
    Draw skeleton connections on an image
    
    Args:
        image: Input image (will be modified in place)
        keypoints: Keypoints array [17, 3]
        threshold: Minimum confidence for both endpoints
        thickness: Line thickness
        color: BGR color tuple
        
    Returns:
        Image with skeleton drawn
    """
    import cv2
    
    h, w = image.shape[:2]
    
    for start_idx, end_idx in KEYPOINT_EDGES:
        y1, x1, c1 = keypoints[start_idx]
        y2, x2, c2 = keypoints[end_idx]
        
        if c1 >= threshold and c2 >= threshold:
            pt1 = (int(x1 * w), int(y1 * h))
            pt2 = (int(x2 * w), int(y2 * h))
            cv2.line(image, pt1, pt2, color, thickness)
    
    return image


if __name__ == "__main__":
    # Quick test with a sample image
    import cv2
    import sys
    
    model_path = "movenet_lightning_int8.tflite"
    
    # Check if model exists
    import os
    if not os.path.exists(model_path):
        print(f"Model not found at {model_path}")
        print("Run: python download_model.py")
        sys.exit(1)
    
    # Initialize detector
    detector = MoveNetPose(model_path)
    
    # Test with camera or image
    if len(sys.argv) > 1:
        # Use provided image
        image_path = sys.argv[1]
        image = cv2.imread(image_path)
        if image is None:
            print(f"Could not load image: {image_path}")
            sys.exit(1)
        
        # Convert BGR to RGB for inference
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Run detection
        keypoints, inference_time, letterboxed_frame = detector.detect(image_rgb)
        print(f"Inference time: {inference_time:.1f} ms")
        
        # Draw results
        draw_keypoints(image, keypoints)
        draw_skeleton(image, keypoints)
        
        # Save result
        output_path = "pose_result.jpg"
        cv2.imwrite(output_path, image)
        print(f"Result saved to {output_path}")
        
        # Print detected keypoints
        kp_pixels = detector.get_keypoints_pixels(keypoints, image.shape[0], image.shape[1])
        print("\nDetected keypoints:")
        for name, (x, y, conf) in kp_pixels.items():
            print(f"  {name}: ({x}, {y}) confidence: {conf:.2f}")
    else:
        print("Usage: python movenet_pose.py <image_path>")
        print("Or run camera_demo.py for live camera feed")
