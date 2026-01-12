"""Simple OpenCV-based UI for pose visualization."""

import sys
import argparse
import base64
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
    
    # Pose state
    last_valid_keypoints = []
    last_valid_frame = None  # Persist last frame to prevent flickering
    last_pose_time = time.time()
    total_frames = 0
    frames_with_pose = 0
    
    print("\nVisualization running...")
    print("Press 'q' to quit, 'l' to toggle labels")
    
    # Track if we're receiving frames
    receiving_frames = False
    
    try:
        while True:
            # Get pose data (non-blocking)
            pose_data = client.get_data(timeout=0.01)
            
            if pose_data is not None:
                keypoints = pose_data.get('kp', [])
                total_frames += 1
                
                # Check for frame data
                if 'frame' in pose_data:
                    try:
                        # Decode base64 JPEG frame
                        jpeg_bytes = base64.b64decode(pose_data['frame'])
                        jpeg_array = np.frombuffer(jpeg_bytes, dtype=np.uint8)
                        decoded_frame = cv2.imdecode(jpeg_array, cv2.IMREAD_COLOR)
                        if decoded_frame is not None:
                            last_valid_frame = decoded_frame
                        if not receiving_frames:
                            frame_size = pose_data.get('frame_size', 'unknown')
                            print(f"Receiving frames from server (size: {frame_size})")
                            receiving_frames = True
                    except Exception as e:
                        print(f"Failed to decode frame: {e}")
                
                # Only update if we have valid keypoints
                if keypoints:
                    last_valid_keypoints = keypoints
                    last_pose_time = time.time()
                    frames_with_pose += 1
                
                # Update FPS
                fps_counter += 1
                current_time = time.time()
                if current_time - fps_start_time >= 1.0:
                    fps_display = fps_counter / (current_time - fps_start_time)
                    fps_counter = 0
                    fps_start_time = current_time
            
            # Calculate time since last valid pose
            time_since_pose = time.time() - last_pose_time
            
            # Create canvas - use last valid frame if available, otherwise dark gray
            if last_valid_frame is not None:
                # Resize frame to display size
                canvas = cv2.resize(last_valid_frame, (width, height))
            else:
                canvas = np.full((height, width, 3), BG_COLOR, dtype=np.uint8)
            
            # Draw last valid pose if recent (within 2 seconds)
            if last_valid_keypoints and time_since_pose < 2.0:
                draw_pose(canvas, last_valid_keypoints, width, height, show_labels)
                
                # Add fade indicator if pose is getting old
                if time_since_pose > 0.5:
                    alpha = int((2.0 - time_since_pose) / 1.5 * 255)
                    overlay = canvas.copy()
                    cv2.rectangle(overlay, (0, 0), (width, height), BG_COLOR, -1)
                    cv2.addWeighted(overlay, 1.0 - alpha/255.0, canvas, alpha/255.0, 0, canvas)
            
            # Draw info text
            info_y = 25
            cv2.putText(canvas, f"Pose Visualizer - {ip}:{port}", (10, info_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, TEXT_COLOR, 1)
            
            if show_fps:
                info_y += 30
                cv2.putText(canvas, f"FPS: {fps_display:.1f}", (10, info_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, TEXT_COLOR, 1)
            
            info_y += 30
            if time_since_pose < 0.5:
                # Active pose
                status_color = (0, 255, 0)  # Green
                status_text = f"Keypoints: {len(last_valid_keypoints)}/17"
            elif time_since_pose < 2.0:
                # Recent pose (fading)
                status_color = (0, 255, 255)  # Yellow
                status_text = f"Last seen {time_since_pose:.1f}s ago"
            else:
                # No pose
                status_color = (128, 128, 128)  # Gray
                status_text = "Waiting for pose..."
            
            cv2.putText(canvas, status_text, (10, info_y),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, status_color, 1)
            
            # Show detection rate
            if total_frames > 0:
                info_y += 30
                detection_rate = frames_with_pose / total_frames * 100
                cv2.putText(canvas, f"Detection: {detection_rate:.1f}%", (10, info_y),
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
        if total_frames > 0:
            print(f"\nStats: {frames_with_pose}/{total_frames} frames had poses ({frames_with_pose/total_frames*100:.1f}%)")
        else:
            print("\nNo frames received")
        print("Done!")


def main():
    parser = argparse.ArgumentParser(description="Pose Visualization UI")
    parser.add_argument(
        "--ip",
        default="10.12.194.1",
        help="Pose server IP address (default: 10.12.194.1)"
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

