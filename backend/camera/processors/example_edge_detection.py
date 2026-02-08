"""Example edge detection processor using Canny edge detector."""

import cv2  # type: ignore[import-untyped]
import numpy as np
from camera.processor import register_processor


@register_processor(
    name="Canny Edge Detection",
    description="Detects edges using the Canny algorithm with automatic threshold adjustment"
)
def edge_detection(frame: np.ndarray, history: list, state: dict) -> np.ndarray:
    """
    Apply Canny edge detection to the input frame.
    
    Args:
        frame: Input BGR frame (H, W, 3)
        history: List to store processing state (not used here)
        state: Persistent dict that survives across calls (resets on Start/Stop)
        
    Returns:
        Edge-detected frame as BGR (edges in white on black background)
    """
    # Convert to grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(gray, (5, 5), 1.4)
    
    # Apply Canny edge detection
    # Lower threshold = 50, Upper threshold = 150
    edges = cv2.Canny(blurred, 50, 150)
    
    # Convert back to BGR for display (edges will be white on black)
    edges_bgr = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    
    return edges_bgr