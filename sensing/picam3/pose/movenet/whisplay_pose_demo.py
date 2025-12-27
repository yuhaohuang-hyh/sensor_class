#!/usr/bin/env python3
"""
WhisPlay Pose Display Demo
Live pose estimation on WhisPlay 240x280 screen with stats view toggle
"""

import numpy as np
import time
import socket
import av
import sys
import os
from datetime import datetime
from collections import deque
from PIL import Image, ImageDraw, ImageFont
import psutil

# Add WhisPlay driver to path
sys.path.insert(0, os.path.join("/home/pi/rpi-zero-setup/sensing/Whisplay/Driver"))
from WhisPlay import WhisPlayBoard

# Import pose estimation
from movenet_pose import MoveNetPose, KEYPOINT_DICT, KEYPOINT_EDGES

# RGB565 Colors
BLACK = 0x0000
WHITE = 0xFFFF
CYAN = 0x07FF
GREEN = 0x07E0
RED = 0xF800
YELLOW = 0xFFE0
BLUE = 0x001F

# Display mode
display_mode = "skeleton"  # "skeleton" or "stats"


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


def scale_keypoint(y, x, cam_h=480, cam_w=640, scr_h=280, scr_w=240):
    """Scale keypoint from camera coords to screen coords."""
    px = int(x * cam_w * (scr_w / cam_w))
    py = int(y * cam_h * (scr_h / cam_h))
    return px, py


def draw_skeleton_on_screen(board, keypoints, threshold=0.3):
    """Draw pose skeleton on WhisPlay screen."""
    # Clear screen
    board.fill_screen(BLACK)
    
    # Draw skeleton edges
    for start_idx, end_idx in KEYPOINT_EDGES:
        y1, x1, c1 = keypoints[start_idx]
        y2, x2, c2 = keypoints[end_idx]
        
        if c1 >= threshold and c2 >= threshold:
            px1, py1 = scale_keypoint(y1, x1)
            px2, py2 = scale_keypoint(y2, x2)
            
            # Clamp to screen bounds
            px1 = max(0, min(239, px1))
            py1 = max(0, min(279, py1))
            px2 = max(0, min(239, px2))
            py2 = max(0, min(279, py2))
            
            board.draw_line(px1, py1, px2, py2, CYAN)
    
    # Draw keypoints as small circles (3x3 pixels)
    for i, (y, x, conf) in enumerate(keypoints):
        if conf >= threshold:
            px, py = scale_keypoint(y, x)
            px = max(1, min(238, px))
            py = max(1, min(278, py))
            
            # Draw 3x3 square for keypoint
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    board.draw_pixel(px + dx, py + dy, GREEN)


def get_ip_address():
    """Get local IP address."""
    try:
        hostname = socket.gethostname()
        return socket.gethostbyname(hostname)
    except:
        return "localhost"


def detect_body_parts(keypoints, threshold=0.3):
    """Detect which body parts are visible."""
    kp = KEYPOINT_DICT
    
    # Head: nose, eyes, ears
    head = any(keypoints[kp[name]][2] >= threshold 
               for name in ['nose', 'left_eye', 'right_eye', 'left_ear', 'right_ear'])
    
    # Torso: shoulders and hips
    torso = (keypoints[kp['left_shoulder']][2] >= threshold and 
             keypoints[kp['right_shoulder']][2] >= threshold and
             keypoints[kp['left_hip']][2] >= threshold and 
             keypoints[kp['right_hip']][2] >= threshold)
    
    # Left Arm
    l_arm = (keypoints[kp['left_shoulder']][2] >= threshold and
             keypoints[kp['left_elbow']][2] >= threshold and
             keypoints[kp['left_wrist']][2] >= threshold)
    
    # Right Arm
    r_arm = (keypoints[kp['right_shoulder']][2] >= threshold and
             keypoints[kp['right_elbow']][2] >= threshold and
             keypoints[kp['right_wrist']][2] >= threshold)
    
    # Left Leg
    l_leg = (keypoints[kp['left_hip']][2] >= threshold and
             keypoints[kp['left_knee']][2] >= threshold and
             keypoints[kp['left_ankle']][2] >= threshold)
    
    # Right Leg
    r_leg = (keypoints[kp['right_hip']][2] >= threshold and
             keypoints[kp['right_knee']][2] >= threshold and
             keypoints[kp['right_ankle']][2] >= threshold)
    
    return {
        'head': head,
        'torso': torso,
        'l_arm': l_arm,
        'r_arm': r_arm,
        'l_leg': l_leg,
        'r_leg': r_leg
    }


def analyze_temporal_pose(keypoint_buffer, threshold=0.3):
    """Analyze pose over time using buffered keypoints."""
    if len(keypoint_buffer) < 5:
        return "Warming up..."
    
    kp = KEYPOINT_DICT
    recent_keypoints = list(keypoint_buffer)
    
    # Check for waving (hand moving side to side)
    waving = detect_waving(recent_keypoints, kp, threshold)
    if waving:
        return "Waving!"
    
    # Check standing vs sitting (use most recent frame)
    latest = recent_keypoints[-1]
    l_hip_y = latest[kp['left_hip']][0]
    l_knee_y = latest[kp['left_knee']][0]
    r_hip_y = latest[kp['right_hip']][0]
    r_knee_y = latest[kp['right_knee']][0]
    
    l_hip_conf = latest[kp['left_hip']][2]
    r_hip_conf = latest[kp['right_hip']][2]
    l_knee_conf = latest[kp['left_knee']][2]
    r_knee_conf = latest[kp['right_knee']][2]
    
    if (l_hip_conf >= threshold and l_knee_conf >= threshold and
        r_hip_conf >= threshold and r_knee_conf >= threshold):
        
        avg_hip_y = (l_hip_y + r_hip_y) / 2
        avg_knee_y = (l_knee_y + r_knee_y) / 2
        
        if (avg_knee_y - avg_hip_y) > 0.15:
            return "Standing"
        else:
            return "Sitting"
    
    return "Unknown"


def detect_waving(keypoint_buffer, kp_dict, threshold=0.3):
    """Detect waving motion from buffered keypoints."""
    if len(keypoint_buffer) < 10:
        return False
    
    # Check left or right wrist movement
    for wrist_key in ['left_wrist', 'right_wrist']:
        wrist_idx = kp_dict[wrist_key]
        wrist_positions = []
        
        for keypoints in keypoint_buffer:
            if keypoints[wrist_idx][2] >= threshold:
                wrist_positions.append(keypoints[wrist_idx][1])  # x position
        
        if len(wrist_positions) >= 10:
            # Check for oscillation (side to side movement)
            changes = 0
            direction = None
            for i in range(1, len(wrist_positions)):
                diff = wrist_positions[i] - wrist_positions[i-1]
                if abs(diff) > 0.05:  # Significant movement
                    current_dir = 1 if diff > 0 else -1
                    if direction is not None and current_dir != direction:
                        changes += 1
                    direction = current_dir
            
            # If hand changed direction multiple times, it's waving
            if changes >= 3:
                return True
    
    return False


def rgb_to_rgb565(r, g, b):
    """Convert RGB888 to RGB565."""
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def pil_image_to_rgb565(pil_img):
    """Convert PIL Image to RGB565 byte array."""
    pixel_data = []
    width, height = pil_img.size
    
    for y in range(height):
        for x in range(width):
            r, g, b = pil_img.getpixel((x, y))
            rgb565 = rgb_to_rgb565(r, g, b)
            pixel_data.extend([(rgb565 >> 8) & 0xFF, rgb565 & 0xFF])
    
    return pixel_data


def draw_stats_on_screen(board, keypoints, fps, inference_time, pose_hint, threshold=0.3):
    """Draw rich stats screen using PIL."""
    # Create PIL image
    img = Image.new('RGB', (240, 280), color=(0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Use default font (PIL builtin)
    try:
        font_small = ImageFont.load_default()
    except:
        font_small = None
    
    # Get system info
    current_time = datetime.now().strftime("%I:%M:%S %p")
    ip_addr = get_ip_address()
    cpu_percent = psutil.cpu_percent(interval=0)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    # Count detected keypoints
    detected_kp = sum(1 for kp in keypoints if kp[2] >= threshold)
    
    # Detect body parts
    parts = detect_body_parts(keypoints, threshold)
    
    # Draw text (line by line)
    y_pos = 5
    line_height = 18
    
    draw.text((5, y_pos), "POSE ESTIMATION", fill=(255, 255, 255), font=font_small)
    y_pos += line_height
    
    draw.text((5, y_pos), current_time, fill=(100, 200, 255), font=font_small)
    y_pos += line_height
    
    draw.text((5, y_pos), f"IP: {ip_addr}", fill=(100, 200, 255), font=font_small)
    y_pos += line_height
    
    draw.text((5, y_pos), f"CPU:{int(cpu_percent)}% MEM:{int(mem.percent)}% DSK:{int(disk.percent)}%", 
              fill=(255, 200, 100), font=font_small)
    y_pos += line_height + 5
    
    draw.text((5, y_pos), f"FPS: {fps:.1f}  Inf: {inference_time:.0f}ms", 
              fill=(150, 255, 150), font=font_small)
    y_pos += line_height
    
    draw.text((5, y_pos), f"Keypoints: {detected_kp}/17", 
              fill=(150, 255, 150), font=font_small)
    y_pos += line_height + 5
    
    draw.text((5, y_pos), "BODY PARTS:", fill=(255, 255, 255), font=font_small)
    y_pos += line_height
    
    check = lambda x: "[X]" if x else "[ ]"
    draw.text((5, y_pos), f"{check(parts['head'])} Head  {check(parts['torso'])} Torso", 
              fill=(200, 200, 200), font=font_small)
    y_pos += line_height
    
    draw.text((5, y_pos), f"{check(parts['l_arm'])} L.Arm {check(parts['r_arm'])} R.Arm", 
              fill=(200, 200, 200), font=font_small)
    y_pos += line_height
    
    draw.text((5, y_pos), f"{check(parts['l_leg'])} L.Leg {check(parts['r_leg'])} R.Leg", 
              fill=(200, 200, 200), font=font_small)
    y_pos += line_height + 5
    
    draw.text((5, y_pos), f"Pose: {pose_hint}", fill=(255, 255, 100), font=font_small)
    
    # Convert to RGB565 and display
    pixel_data = pil_image_to_rgb565(img)
    board.draw_image(0, 0, 240, 280, pixel_data)


def run_whisplay_pose_demo(
    model_path: str = "movenet_lightning_int8.tflite",
    threshold: float = 0.3,
    buffer_seconds: float = 5.0
):
    """Run pose estimation with WhisPlay display."""
    global display_mode
    
    # Camera service runs locally
    camera_ip = "localhost"
    camera_port = 8554
    
    print("Initializing WhisPlay board...")
    # Clean up GPIO from any previous run
    try:
        import RPi.GPIO as GPIO
        GPIO.cleanup()
    except:
        pass
    
    board = WhisPlayBoard()
    board.set_backlight(80)
    board.set_rgb(0, 255, 0)  # Start with green (skeleton mode)
    
    print("Initializing MoveNet...")
    detector = MoveNetPose(model_path, num_threads=4)
    
    print(f"Connecting to camera service at {camera_ip}:{camera_port}...")
    try:
        sock = connect_to_camera(camera_ip, camera_port)
        print("Connected!")
    except Exception as e:
        print(f"Error: Could not connect to camera service: {e}")
        board.cleanup()
        return
    
    print("Starting camera stream...")
    try:
        decoder = start_stream(sock)
        sock.settimeout(0.5)
    except Exception as e:
        print(f"Error: Could not start camera stream: {e}")
        sock.close()
        board.cleanup()
        return
    
    # Button toggle handler
    def toggle_display_mode():
        global display_mode
        if display_mode == "skeleton":
            display_mode = "stats"
            board.set_rgb(0, 0, 255)  # Blue for stats
            print("Switched to STATS mode")
        else:
            display_mode = "skeleton"
            board.set_rgb(0, 255, 0)  # Green for skeleton
            print("Switched to SKELETON mode")
    
    board.on_button_press(toggle_display_mode)
    
    # FPS tracking
    fps_history = []
    frame_count = 0
    start_time = time.time()
    
    # Frame buffer for temporal analysis
    # Calculate buffer size based on expected FPS (~10-15 fps on Pi Zero 2W)
    estimated_fps = 10
    buffer_size = int(buffer_seconds * estimated_fps)
    keypoint_buffer = deque(maxlen=buffer_size)
    
    # Store latest stats for stats view
    latest_keypoints = None
    latest_fps = 0
    latest_inference_time = 0
    latest_pose_hint = "Unknown"
    
    print(f"\nRunning pose estimation with {buffer_seconds}s buffer ({buffer_size} frames)...")
    print("Press button to toggle between skeleton and stats view")
    print("Press Ctrl+C to exit")
    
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
                    
                    # Convert to numpy array (RGB format for MoveNet)
                    frame = av_frame.to_ndarray(format='rgb24')
                    
                    # Run pose detection
                    keypoints, inference_time = detector.detect(frame)
                    
                    # Calculate FPS
                    frame_time = (time.perf_counter() - frame_start) * 1000
                    fps = 1000.0 / frame_time if frame_time > 0 else 0
                    fps_history.append(fps)
                    if len(fps_history) > 30:
                        fps_history.pop(0)
                    avg_fps = sum(fps_history) / len(fps_history)
                    
                    frame_count += 1
                    
                    # Add to buffer for temporal analysis
                    keypoint_buffer.append(keypoints)
                    
                    # Analyze pose over time
                    pose_hint = analyze_temporal_pose(keypoint_buffer, threshold)
                    
                    # Store latest data
                    latest_keypoints = keypoints
                    latest_fps = avg_fps
                    latest_inference_time = inference_time
                    latest_pose_hint = pose_hint
                    
                    # Draw based on mode
                    if display_mode == "skeleton":
                        draw_skeleton_on_screen(board, keypoints, threshold)
                    else:  # stats mode
                        draw_stats_on_screen(board, keypoints, avg_fps, inference_time, pose_hint, threshold)
                    
                    # Print occasional console output
                    if frame_count % 30 == 0:
                        detected = sum(1 for kp in keypoints if kp[2] >= threshold)
                        print(f"Frame {frame_count}: {avg_fps:.1f} FPS, {detected}/17 keypoints")
                    
            except socket.timeout:
                # No new data, but still update stats view if in that mode
                if display_mode == "stats" and latest_keypoints is not None:
                    draw_stats_on_screen(board, latest_keypoints, latest_fps, 
                                       latest_inference_time, latest_pose_hint, threshold)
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
        
        board.cleanup()
        
        # Print stats
        elapsed = time.time() - start_time
        print(f"\nProcessed {frame_count} frames in {elapsed:.1f}s")
        if elapsed > 0:
            print(f"Average FPS: {frame_count / elapsed:.1f}")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="MoveNet pose estimation on WhisPlay display (local camera service)"
    )
    parser.add_argument(
        "--model", 
        default="movenet_lightning_int8.tflite",
        help="Path to TFLite model"
    )
    parser.add_argument(
        "--threshold", 
        type=float, 
        default=0.3,
        help="Keypoint confidence threshold (default: 0.3)"
    )
    parser.add_argument(
        "--buffer", 
        type=float, 
        default=5.0,
        help="Frame buffer duration in seconds for temporal analysis (default: 5.0)"
    )
    
    args = parser.parse_args()
    
    run_whisplay_pose_demo(
        model_path=args.model,
        threshold=args.threshold,
        buffer_seconds=args.buffer
    )


if __name__ == "__main__":
    main()

