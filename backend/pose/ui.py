"""Simple OpenCV-based UI for pose visualization."""

import sys
import argparse
import cv2
import numpy as np
import time
from pathlib import Path

# Add backend directory to path for proper imports
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from pose.client import PoseClient


# MoveNet keypoint names
KEYPOINT_NAMES = [
    "nose", "left_eye", "right_eye", "left_ear", "right_ear",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist", "left_hip", "right_hip",
    "left_knee", "right_knee", "left_ankle", "right_ankle"
]

# Skeleton connections (pairs of keypoint indices)
SKELETON_CONNECTIONS = [
    (0, 1), (0, 2), (1, 3), (2, 4),  # Head
    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),  # Arms
    (5, 11), (6, 12), (11, 12),  # Torso
    (11, 13), (13, 15), (12, 14), (14, 16)  # Legs
]

# Colors
SKELETON_COLOR = (0, 255, 0)  # Green
KEYPOINT_COLOR = (0, 0, 255)  # Red
TEXT_COLOR = (255, 255, 255)  # White
BG_COLOR = (50, 50, 50)  # Dark gray


def draw_pose(canvas, keypoints, width, height, show_labels=False):
    """
    Draw pose keypoints and skeleton on canvas.
    
    Args:
        canvas: Image to draw on
        keypoints: List of keypoints from pose server
        width: Canvas width
        height: Canvas height
        show_labels: Whether to show keypoint labels
    """
    # Convert keypoints list to dict for easy lookup
    kp_dict = {}
    for kp in keypoints:
        idx = kp['i']
        x_norm = kp['x']
        y_norm = kp['y']
        conf = kp['c']
        
        # Convert normalized coordinates to pixel coordinates
        x = int(x_norm * width)
        y = int(y_norm * height)
        
        kp_dict[idx] = (x, y, conf)
    
    # Draw skeleton connections
    for start_idx, end_idx in SKELETON_CONNECTIONS:
        if start_idx in kp_dict and end_idx in kp_dict:
            x1, y1, _ = kp_dict[start_idx]
            x2, y2, _ = kp_dict[end_idx]
            cv2.line(canvas, (x1, y1), (x2, y2), SKELETON_COLOR, 2)
    
    # Draw keypoints
    for idx, (x, y, conf) in kp_dict.items():
        # Draw circle
        cv2.circle(canvas, (x, y), 5, KEYPOINT_COLOR, -1)
        cv2.circle(canvas, (x, y), 6, SKELETON_COLOR, 1)
        
        # Draw label if requested
        if show_labels:
            label = f"{KEYPOINT_NAMES[idx]} ({conf:.2f})"
            cv2.putText(canvas, label, (x + 8, y - 8),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, TEXT_COLOR, 1)


def run_visualization(ip: str, port: int = 8766, width: int = 640, height: int = 480,
                      show_labels: bool = False, show_fps: bool = True):
    """
    Run pose visualization window.
    
    Args:
        ip: Pose server IP address
        port: Pose server port
        width: Display width
        height: Display height
        show_labels: Show keypoint labels
        show_fps: Show FPS counter
    """
    print("Initializing pose client...")
    client = PoseClient(buffer_size=10)
    
    print(f"Connecting to {ip}:{port}...")
    if not client.connect(ip, port):
        print("Failed to connect!")
        return
    
    print("Starting pose stream...")
    if not client.start():
        print("Failed to start streaming!")
        client.disconnect()
        return
    
    # FPS tracking
    fps_counter = 0
    fps_start_time = time.time()
    fps_display = 0.0
    
    print("\nVisualization running...")
    print("Press 'q' to quit, 'l' to toggle labels")
    
    try:
        while True:
            # Get pose data (non-blocking)
            pose_data = client.get_data(timeout=0.01)
            
            # Create blank canvas
            canvas = np.full((height, width, 3), BG_COLOR, dtype=np.uint8)
            
            if pose_data is not None:
                keypoints = pose_data.get('kp', [])
                
                # Draw pose
                if keypoints:
                    draw_pose(canvas, keypoints, width, height, show_labels)
                
                # Update FPS
                fps_counter += 1
                current_time = time.time()
                if current_time - fps_start_time >= 1.0:
                    fps_display = fps_counter / (current_time - fps_start_time)
                    fps_counter = 0
                    fps_start_time = current_time
            
            # Draw info text
            info_y = 25
            cv2.putText(canvas, f"Pose Visualizer - {ip}:{port}", (10, info_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, TEXT_COLOR, 1)
            
            if show_fps:
                info_y += 30
                cv2.putText(canvas, f"FPS: {fps_display:.1f}", (10, info_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, TEXT_COLOR, 1)
            
            if pose_data:
                keypoints = pose_data.get('kp', [])
                info_y += 30
                cv2.putText(canvas, f"Keypoints: {len(keypoints)}/17", (10, info_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, TEXT_COLOR, 1)
            
            # Show canvas
            cv2.imshow('Pose Visualization', canvas)
            
            # Handle key presses
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('l'):
                show_labels = not show_labels
                print(f"Labels: {'ON' if show_labels else 'OFF'}")
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    
    finally:
        # Cleanup
        print("Stopping stream...")
        client.stop()
        time.sleep(0.2)
        client.disconnect()
        cv2.destroyAllWindows()
        print("Done!")


def main():
    parser = argparse.ArgumentParser(description="Pose Visualization UI")
    parser.add_argument(
        "ip",
        help="Pose server IP address"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8766,
        help="Pose server port (default: 8766)"
    )
    parser.add_argument(
        "--width",
        type=int,
        default=640,
        help="Display width (default: 640)"
    )
    parser.add_argument(
        "--height",
        type=int,
        default=480,
        help="Display height (default: 480)"
    )
    parser.add_argument(
        "--show-labels",
        action="store_true",
        help="Show keypoint labels"
    )
    parser.add_argument(
        "--no-fps",
        action="store_true",
        help="Hide FPS counter"
    )
    
    args = parser.parse_args()
    
    run_visualization(
        ip=args.ip,
        port=args.port,
        width=args.width,
        height=args.height,
        show_labels=args.show_labels,
        show_fps=not args.no_fps
    )


if __name__ == "__main__":
    main()

