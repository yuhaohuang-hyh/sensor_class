#!/usr/bin/env python3
"""
Pose Video Recorder
Records video with pose overlay at ~5 FPS by dropping frames
"""

import cv2
import numpy as np
import time
import socket
import av
from datetime import datetime
from collections import deque
from movenet_pose import MoveNetPose, KEYPOINT_DICT, KEYPOINT_EDGES


def connect_to_camera(ip: str, port: int, timeout: float = 5.0):
    """Connect to camera service and return socket."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    sock.connect((ip, port))
    
    response = sock.recv(1024).decode().strip()
    if response != "OK":
        raise Exception(f"Unexpected response: {response}")
    
    return sock


def start_stream(sock):
    """Send START command to camera service."""
    sock.send(b"START\n")
    decoder = av.codec.CodecContext.create('h264', 'r')
    return decoder


def stop_stream(sock):
    """Send STOP command to camera service."""
    sock.send(b"STOP\n")
    time.sleep(0.1)
    sock.settimeout(0.05)
    try:
        sock.recv(65536)
    except socket.timeout:
        pass


def draw_skeleton_on_frame(frame, keypoints, threshold=0.3):
    """Draw pose skeleton on frame (in-place modification)."""
    h, w = frame.shape[:2]
    
    # Draw skeleton edges (thick cyan lines)
    for start_idx, end_idx in KEYPOINT_EDGES:
        y1, x1, c1 = keypoints[start_idx]
        y2, x2, c2 = keypoints[end_idx]
        
        if c1 >= threshold and c2 >= threshold:
            px1 = int(x1 * w)
            py1 = int(y1 * h)
            px2 = int(x2 * w)
            py2 = int(y2 * h)
            
            # Draw thick line (cyan)
            cv2.line(frame, (px1, py1), (px2, py2), (0, 255, 255), 4)
    
    # Draw keypoints as circles
    for i, (y, x, conf) in enumerate(keypoints):
        if conf >= threshold:
            px = int(x * w)
            py = int(y * h)
            
            # Draw green circle
            cv2.circle(frame, (px, py), 5, (0, 255, 0), -1)
    
    return frame


def add_info_overlay(frame, fps, inference_time, detected_kp, frame_num):
    """Add info text overlay on frame."""
    # Add semi-transparent background for text
    overlay = frame.copy()
    cv2.rectangle(overlay, (5, 5), (250, 80), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)
    
    # Add text
    y_pos = 25
    cv2.putText(frame, f"FPS: {fps:.1f}", (10, y_pos), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    y_pos += 25
    cv2.putText(frame, f"Inference: {inference_time:.0f}ms", (10, y_pos),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    y_pos += 25
    cv2.putText(frame, f"Keypoints: {detected_kp}/17", (10, y_pos),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    return frame


def record_pose_video(
    model_path: str = "movenet_lightning_int8.tflite",
    output_path: str = None,
    duration_seconds: int = 60,
    target_fps: int = 5,
    threshold: float = 0.3
):
    """Record video with pose overlay."""
    
    # Generate output filename if not provided
    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"pose_video_{timestamp}.mp4"
    
    print("Initializing MoveNet...")
    detector = MoveNetPose(model_path, num_threads=4)
    
    # Camera service runs locally
    camera_ip = "localhost"
    camera_port = 8554
    
    print(f"Connecting to camera service at {camera_ip}:{camera_port}...")
    try:
        sock = connect_to_camera(camera_ip, camera_port)
        print("Connected!")
    except Exception as e:
        print(f"Error: Could not connect to camera service: {e}")
        return
    
    print("Starting camera stream...")
    try:
        decoder = start_stream(sock)
        sock.settimeout(0.5)
    except Exception as e:
        print(f"Error: Could not start camera stream: {e}")
        sock.close()
        return
    
    # Video writer setup (will initialize on first frame)
    video_writer = None
    frame_width = 640
    frame_height = 480
    
    # Frame dropping logic
    # Camera streams at ~15 fps, we want ~5 fps
    # So process every 3rd frame
    camera_fps = 15
    frame_skip = int(camera_fps / target_fps)
    print(f"Processing every {frame_skip} frame(s) to achieve ~{target_fps} FPS")
    
    # Tracking
    received_frame_count = 0
    processed_frame_count = 0
    fps_history = []
    start_time = time.time()
    
    print(f"\nRecording to: {output_path}")
    print(f"Duration: {duration_seconds} seconds")
    print("Press Ctrl+C to stop early\n")
    
    try:
        while True:
            # Check duration
            elapsed = time.time() - start_time
            if elapsed >= duration_seconds:
                print(f"\nReached target duration of {duration_seconds} seconds")
                break
            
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
                    received_frame_count += 1
                    
                    # Drop frames to match target FPS
                    if received_frame_count % frame_skip != 0:
                        continue
                    
                    frame_start = time.perf_counter()
                    
                    # Convert to numpy array (BGR format for OpenCV)
                    frame = av_frame.to_ndarray(format='bgr24')
                    
                    # Initialize video writer on first frame
                    if video_writer is None:
                        frame_height, frame_width = frame.shape[:2]
                        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                        video_writer = cv2.VideoWriter(
                            output_path, fourcc, target_fps, 
                            (frame_width, frame_height)
                        )
                        print(f"Video writer initialized: {frame_width}x{frame_height} @ {target_fps} FPS")
                    
                    # Convert BGR to RGB for MoveNet
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    
                    # Run pose detection
                    keypoints, inference_time = detector.detect(frame_rgb)
                    
                    # Draw skeleton on frame (BGR format)
                    frame = draw_skeleton_on_frame(frame, keypoints, threshold)
                    
                    # Count detected keypoints
                    detected_kp = sum(1 for kp in keypoints if kp[2] >= threshold)
                    
                    # Calculate FPS
                    frame_time = (time.perf_counter() - frame_start) * 1000
                    fps = 1000.0 / frame_time if frame_time > 0 else 0
                    fps_history.append(fps)
                    if len(fps_history) > 30:
                        fps_history.pop(0)
                    avg_fps = sum(fps_history) / len(fps_history)
                    
                    # Add info overlay
                    frame = add_info_overlay(frame, avg_fps, inference_time, 
                                            detected_kp, processed_frame_count)
                    
                    # Write frame to video
                    video_writer.write(frame)
                    
                    processed_frame_count += 1
                    
                    # Print progress
                    if processed_frame_count % 10 == 0:
                        remaining = duration_seconds - elapsed
                        print(f"Frame {processed_frame_count}: {avg_fps:.1f} FPS, "
                              f"{detected_kp}/17 keypoints, "
                              f"{remaining:.0f}s remaining")
                    
            except socket.timeout:
                continue
            except Exception as e:
                # Ignore decode errors (waiting for keyframe)
                if processed_frame_count == 0:
                    continue
                else:
                    raise
    
    except KeyboardInterrupt:
        print("\nRecording stopped by user")
    
    finally:
        # Cleanup
        print("\nStopping camera stream...")
        try:
            stop_stream(sock)
            sock.send(b"DISCONNECT\n")
        except:
            pass
        sock.close()
        
        # Close video writer
        if video_writer is not None:
            video_writer.release()
            print(f"Video saved to: {output_path}")
        
        # Print stats
        elapsed = time.time() - start_time
        print(f"\nRecording statistics:")
        print(f"  Duration: {elapsed:.1f}s")
        print(f"  Frames received: {received_frame_count}")
        print(f"  Frames processed: {processed_frame_count}")
        print(f"  Frames dropped: {received_frame_count - processed_frame_count}")
        if elapsed > 0:
            print(f"  Average processing FPS: {processed_frame_count / elapsed:.1f}")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Record pose estimation video with skeleton overlay"
    )
    parser.add_argument(
        "--model", 
        default="movenet_lightning_int8.tflite",
        help="Path to TFLite model"
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Output video path (default: pose_video_TIMESTAMP.mp4)"
    )
    parser.add_argument(
        "--duration", "-d",
        type=int, 
        default=60,
        help="Recording duration in seconds (default: 60)"
    )
    parser.add_argument(
        "--fps",
        type=int, 
        default=5,
        help="Target FPS for output video (default: 5)"
    )
    parser.add_argument(
        "--threshold", 
        type=float, 
        default=0.3,
        help="Keypoint confidence threshold (default: 0.3)"
    )
    
    args = parser.parse_args()
    
    record_pose_video(
        model_path=args.model,
        output_path=args.output,
        duration_seconds=args.duration,
        target_fps=args.fps,
        threshold=args.threshold
    )


if __name__ == "__main__":
    main()

