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
import socket
import av
from movenet_pose import MoveNetPose, draw_keypoints, draw_skeleton


def connect_to_camera(ip: str, port: int, timeout: float = 5.0):
    """Connect to camera service and return socket."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    sock.connect((ip, port))
    
    # Read welcome message
    response = sock.recv(1024).decode().strip()
    if response != "OK":
        raise Exception(f"Unexpected response: {response}")
    
    return sock


def start_stream(sock):
    """Send START command to camera service."""
    sock.send(b"START\n")
    # Initialize H.264 decoder
    decoder = av.codec.CodecContext.create('h264', 'r')
    return decoder


def stop_stream(sock):
    """Send STOP command to camera service."""
    sock.send(b"STOP\n")
    time.sleep(0.1)
    # Clear buffer
    sock.settimeout(0.05)
    try:
        sock.recv(65536)
    except socket.timeout:
        pass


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
    try:
        sock = connect_to_camera(camera_ip, camera_port)
        print("Connected!")
    except Exception as e:
        print(f"Error: Could not connect to camera service: {e}")
        print("\nTroubleshooting:")
        print("  1. Check if camera service is running: systemctl status camera_server")
        print("  2. Check IP address and port")
        print("  3. Try: ping", camera_ip)
        return
    
    print("Starting camera stream...")
    try:
        decoder = start_stream(sock)
        sock.settimeout(0.5)
    except Exception as e:
        print(f"Error: Could not start camera stream: {e}")
        sock.close()
        return
    
    # Fixed camera resolution (640x480)
    actual_width, actual_height = 640, 480
    print(f"Camera resolution: {actual_width}x{actual_height}")
    
    # FPS tracking
    fps_history = []
    frame_count = 0
    start_time = time.time()
    
    print("\nRunning pose estimation...")
    print("Press 'q' to quit, 's' to save screenshot")
    
    try:
        while True:
            # Receive H.264 data from camera service
            try:
                data = sock.recv(65536)
                if not data:
                    print("Connection closed by server")
                    break
                
                # Decode H.264 packet
                packet = av.Packet(data)
                frames = decoder.decode(packet)
                
                for av_frame in frames:
                    frame_start = time.perf_counter()
                    
                    # Convert to numpy array (BGR format)
                    frame = av_frame.to_ndarray(format='bgr24')
                    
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
                    
            except socket.timeout:
                continue
            except Exception as e:
                # Ignore decode errors (waiting for keyframe)
                if frame_count == 0:
                    continue
                else:
                    raise
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    
    finally:
        # Cleanup
        print("\nStopping camera stream...")
        try:
            stop_stream(sock)
            sock.send(b"DISCONNECT\n")
        except:
            pass
        sock.close()
        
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
