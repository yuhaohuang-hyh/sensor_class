#!/usr/bin/env python3
"""
Live camera pose estimation demo for Raspberry Pi Zero 2W
Optimized for low memory and CPU usage
"""

import cv2
import numpy as np
import time
import argparse
from movenet_pose import MoveNetPose, draw_keypoints, draw_skeleton


def run_camera_demo(
    model_path: str = "movenet_lightning_int8.tflite",
    camera_id: int = 0,
    width: int = 320,
    height: int = 240,
    fps_target: int = 15,
    show_fps: bool = True,
    headless: bool = False,
    threshold: float = 0.3
):
    """
    Run live pose estimation from camera
    
    Args:
        model_path: Path to TFLite model
        camera_id: Camera device ID (0 for /dev/video0)
        width: Capture width (lower = faster)
        height: Capture height
        fps_target: Target FPS for capture
        show_fps: Display FPS counter
        headless: Run without display (just print results)
        threshold: Keypoint confidence threshold
    """
    
    print("Initializing MoveNet...")
    detector = MoveNetPose(model_path, num_threads=4)
    
    print(f"Opening camera {camera_id}...")
    cap = cv2.VideoCapture(camera_id)
    
    if not cap.isOpened():
        # Try with different backend for Pi camera
        print("Trying with V4L2 backend...")
        cap = cv2.VideoCapture(camera_id, cv2.CAP_V4L2)
    
    if not cap.isOpened():
        print("Error: Could not open camera")
        print("\nTroubleshooting:")
        print("  1. Check if camera is connected: ls /dev/video*")
        print("  2. For Pi Camera, ensure it's enabled in raspi-config")
        print("  3. Try: libcamera-hello --list-cameras")
        return
    
    # Set camera properties for Pi Zero 2W performance
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_FPS, fps_target)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize latency
    
    # Verify settings
    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"Camera resolution: {actual_width}x{actual_height}")
    
    # FPS tracking
    fps_history = []
    frame_count = 0
    start_time = time.time()
    
    print("\nRunning pose estimation...")
    print("Press 'q' to quit, 's' to save screenshot")
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Failed to grab frame")
                break
            
            frame_start = time.perf_counter()
            
            # Convert BGR to RGB for MoveNet
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Run pose detection
            keypoints, inference_time = detector.detect(frame_rgb)
            
            # Draw results on frame
            draw_skeleton(frame, keypoints, threshold=threshold)
            draw_keypoints(frame, keypoints, threshold=threshold)
            
            # Calculate FPS
            frame_time = (time.perf_counter() - frame_start) * 1000
            fps = 1000.0 / frame_time if frame_time > 0 else 0
            fps_history.append(fps)
            if len(fps_history) > 30:
                fps_history.pop(0)
            avg_fps = sum(fps_history) / len(fps_history)
            
            frame_count += 1
            
            if headless:
                # Print results to console
                if frame_count % 10 == 0:  # Every 10 frames
                    kp_dict = detector.get_keypoints_pixels(
                        keypoints, actual_height, actual_width, threshold
                    )
                    detected = len(kp_dict)
                    print(f"Frame {frame_count}: {avg_fps:.1f} FPS, "
                          f"inference {inference_time:.1f}ms, "
                          f"{detected}/17 keypoints detected")
            else:
                # Add FPS overlay
                if show_fps:
                    info_text = f"FPS: {avg_fps:.1f} | Inference: {inference_time:.1f}ms"
                    cv2.putText(frame, info_text, (10, 25), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                # Show frame
                cv2.imshow('MoveNet Pose Estimation', frame)
                
                # Handle key presses
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    filename = f"pose_screenshot_{frame_count}.jpg"
                    cv2.imwrite(filename, frame)
                    print(f"Saved: {filename}")
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    
    finally:
        # Cleanup
        cap.release()
        if not headless:
            cv2.destroyAllWindows()
        
        # Print stats
        elapsed = time.time() - start_time
        print(f"\nProcessed {frame_count} frames in {elapsed:.1f}s")
        print(f"Average FPS: {frame_count / elapsed:.1f}")


def main():
    parser = argparse.ArgumentParser(
        description="MoveNet pose estimation camera demo for Pi Zero 2W"
    )
    parser.add_argument(
        "--model", 
        default="movenet_lightning_int8.tflite",
        help="Path to TFLite model"
    )
    parser.add_argument(
        "--camera", 
        type=int, 
        default=0,
        help="Camera device ID"
    )
    parser.add_argument(
        "--width", 
        type=int, 
        default=320,
        help="Capture width (default: 320)"
    )
    parser.add_argument(
        "--height", 
        type=int, 
        default=240,
        help="Capture height (default: 240)"
    )
    parser.add_argument(
        "--fps", 
        type=int, 
        default=15,
        help="Target FPS (default: 15)"
    )
    parser.add_argument(
        "--threshold", 
        type=float, 
        default=0.3,
        help="Keypoint confidence threshold (default: 0.3)"
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run without display window"
    )
    parser.add_argument(
        "--no-fps",
        action="store_true",
        help="Hide FPS counter"
    )
    
    args = parser.parse_args()
    
    run_camera_demo(
        model_path=args.model,
        camera_id=args.camera,
        width=args.width,
        height=args.height,
        fps_target=args.fps,
        show_fps=not args.no_fps,
        headless=args.headless,
        threshold=args.threshold
    )


if __name__ == "__main__":
    main()
