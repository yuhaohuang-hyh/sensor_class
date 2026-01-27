"""Pose estimation processor using YOLO11 nano model."""

import cv2
import numpy as np
from camera.processor import register_processor

_model = None

def get_model():
    global _model
    if _model is None:
        from ultralytics import YOLO
        import torch

        # Use medium model for better accuracy
        _model = YOLO('yolo11m-pose.pt')

        # Set device to MPS (Metal Performance Shaders) for Mac GPU
        if torch.backends.mps.is_available():
            _model.to('mps')
            print("Using MPS (Metal) GPU acceleration")
        elif torch.cuda.is_available():
            _model.to('cuda')
            print("Using CUDA GPU acceleration")
        else:
            print("Using CPU")
    return _model


@register_processor(
    name="YOLO11 Pose",
    description="Pose estimation with keypoint overlay using YOLO11 medium (GPU accelerated)"
)
def pose_estimation(frame: np.ndarray, history: list, state: dict):
    """
    Detect and draw human poses in the frame.
    
    Args:
        frame: Input BGR frame
        history: List to store processing state
        state: Persistent dict that survives across calls
        
    Returns:
        Dict with 'frame' and 'display' keys, or just the frame
    """
    frame_out = frame.copy()
    results = get_model()(frame, conf=0.25, verbose=False)[0]
    
    # Track number of people detected
    num_people = 0
    num_keypoints_total = 0

    if results.keypoints is not None:
        num_people = len(results.keypoints.data)
        
        for kpts in results.keypoints.data:
            kpts_np = kpts.cpu().numpy()
            
            # Count visible keypoints (confidence > 0.5)
            visible_kpts = sum(1 for kpt in kpts_np if kpt[2] > 0.5)
            num_keypoints_total += visible_kpts

            # Draw skeleton connections
            skeleton = [
                (5, 7), (7, 9), (6, 8), (8, 10),  # arms
                (5, 6), (5, 11), (6, 12), (11, 12),  # torso
                (11, 13), (13, 15), (12, 14), (14, 16)  # legs
            ]

            for start, end in skeleton:
                if kpts_np[start][2] > 0.5 and kpts_np[end][2] > 0.5:
                    pt1 = (int(kpts_np[start][0]), int(kpts_np[start][1]))
                    pt2 = (int(kpts_np[end][0]), int(kpts_np[end][1]))
                    cv2.line(frame_out, pt1, pt2, (0, 255, 0), 2)

            # Draw keypoints
            for kpt in kpts_np:
                if kpt[2] > 0.5:
                    cv2.circle(frame_out, (int(kpt[0]), int(kpt[1])), 4, (0, 0, 255), -1)
    
    # Update state counters
    state['frame_count'] = state.get('frame_count', 0) + 1
    state['total_people_seen'] = state.get('total_people_seen', 0) + num_people

    return {
        'frame': frame_out,
        'display': {
            'People Detected': num_people,
            'Keypoints Visible': num_keypoints_total,
            'Frames Processed': state['frame_count'],
            'Total People Seen': state['total_people_seen']
        }
    }
