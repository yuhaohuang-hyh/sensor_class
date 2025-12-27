#!/usr/bin/env python3
"""
Live camera pose estimation demo for Raspberry Pi Zero 2W
Connects to camera service and runs pose estimation on received frames
Optimized for low memory and CPU usage
"""

import cv2
import numpy as np
import time
import argparse
import sys
import os
from movenet_pose import MoveNetPose, draw_keypoints, draw_skeleton

# Add parent directories to path to import camera client
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'backend'))
from camera.client import CameraClient


def run_camera_demo(
    model_path: str = "movenet_lightning_int8.tflite",
    camera_ip: str = "localhost",
    camera_port: int = 8554,
    show_fps: bool = True,
    headless: bool = False,
    threshold: float = 0.3
):
    """
    Run live pose estimation from camera service
    
    Args:
        model_path: Path to TFLite model
        camera_ip: IP address of camera server
        camera_port: Port of camera server
        show_fps: Display FPS counter
        headless: Run without display (just print results)
        threshold: Keypoint confidence threshold
    """
    
    print("Initializing MoveNet...")
    detector = MoveNetPose(model_path, num_threads=4)
    
    print(f"Connecting to camera service at {camera_ip}:{camera_port}...")
    client = CameraClient(buffer_size=5)  # Small buffer for low latency
    
    if not client.connect(camera_ip, camera_port):
        print("Error: Could not connect to camera service")
        print("\nTroubleshooting:")
        print("  1. Check if camera service is running: systemctl status camera_server")
        print("  2. Check IP address and port")
        print("  3. Try: ping", camera_ip)
        return
    
    print("Starting camera stream...")
    if not client.start():
        print("Error: Could not start camera stream")
        client.disconnect()
        return
    
    # Get camera resolution from client
    actual_width, actual_height = client.get_resolution()
    print(f"Camera resolution: {actual_width}x{actual_height}")
    
    # FPS tracking
    fps_history = []
    frame_count = 0
    start_time = time.time()
    
    print("\nRunning pose estimation...")
    print("Press 'q' to quit, 's' to save screenshot")
    
    try:
        while True:
            # Get frame from camera service (wait up to 1 second)
            frame = client.get_frame(timeout=1.0)
            if frame is None:
                print("No frame received (timeout)")
                continue
            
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
        print("\nStopping camera stream...")
        client.stop()
        time.sleep(0.2)
        client.disconnect()
        
        if not headless:
            cv2.destroyAllWindows()
        
        # Print stats
        elapsed = time.time() - start_time
        print(f"\nProcessed {frame_count} frames in {elapsed:.1f}s")
        if elapsed > 0:
            print(f"Average FPS: {frame_count / elapsed:.1f}")


def main():
    parser = argparse.ArgumentParser(
        description="MoveNet pose estimation demo using camera service for Pi Zero 2W"
    )
    parser.add_argument(
        "--model", 
        default="movenet_lightning_int8.tflite",
        help="Path to TFLite model"
    )
    parser.add_argument(
        "--ip", 
        default="localhost",
        help="Camera server IP address (default: localhost)"
    )
    parser.add_argument(
        "--port", 
        type=int, 
        default=8554,
        help="Camera server port (default: 8554)"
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
        camera_ip=args.ip,
        camera_port=args.port,
        show_fps=not args.no_fps,
        headless=args.headless,
        threshold=args.threshold
    )


if __name__ == "__main__":
    main()
