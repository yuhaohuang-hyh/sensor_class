#!/usr/bin/env python3
"""
Pose Server - Streams MoveNet pose estimation data over TCP
Connects to local camera_server and serves pose keypoints to network clients
"""

import socket
import argparse
import signal
import sys
import time
import json
import base64
import av
import cv2
from movenet_pose import MoveNetPose

# Configuration - set to True to include base64-encoded frames with pose data
SEND_FRAMES = False
FRAME_JPEG_QUALITY = 70  # JPEG quality (0-100), lower = smaller size


class PoseServer:
    def __init__(self, model_path, camera_port=8554, server_port=8766, threshold=0.3):
        self.model_path = model_path
        self.camera_port = camera_port
        self.server_port = server_port
        self.threshold = threshold
        self.running = True
        
        # Initialize pose detector
        print("Initializing MoveNet...")
        self.detector = MoveNetPose(model_path, num_threads=4)
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        print(f"\nReceived signal {signum}, shutting down...")
        self.running = False
    
    def _connect_camera(self, max_retries=5, initial_delay=1.0):
        """
        Connect to local camera server with retry logic
        
        Args:
            max_retries: Maximum number of connection attempts
            initial_delay: Initial delay between retries (doubles each time)
        """
        delay = initial_delay
        
        for attempt in range(1, max_retries + 1):
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(5.0)
                sock.connect(("localhost", self.camera_port))
                
                # Read welcome message
                response = sock.recv(1024).decode().strip()
                if response != "OK":
                    raise Exception(f"Unexpected camera response: {response}")
                
                print(f"✓ Camera handshake OK")
                return sock
            
            except (ConnectionRefusedError, socket.timeout, OSError) as e:
                if attempt < max_retries:
                    print(f"Camera connection attempt {attempt}/{max_retries} failed: {e}")
                    print(f"Retrying in {delay:.1f}s...")
                    time.sleep(delay)
                    delay *= 2  # Exponential backoff
                else:
                    print(f"✗ Failed to connect to camera after {max_retries} attempts")
                    raise Exception(f"Camera server not available on localhost:{self.camera_port}. "
                                  f"Make sure camera_server is running: systemctl status camera_server")
    
    def _disconnect_camera(self, camera_sock, streaming):
        """Disconnect from camera server"""
        try:
            if streaming:
                camera_sock.send(b"STOP\n")
            camera_sock.send(b"DISCONNECT\n")
        except:
            pass
        finally:
            camera_sock.close()
            print("Disconnected from camera")
    
    def _handle_client(self, client_sock, client_addr):
        """Handle individual client connection"""
        print(f"Client connected from {client_addr[0]}:{client_addr[1]}")
        
        # Set TCP_NODELAY for low latency
        client_sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        
        # Send welcome
        client_sock.send(b"OK\n")
        
        streaming = False
        frame_count = 0
        pose_count = 0
        camera_sock = None
        decoder = None
        client_sock.settimeout(0.1)
        
        # Heartbeat tracking
        last_heartbeat = time.time()
        heartbeat_frame_count = 0
        heartbeat_pose_count = 0
        bytes_received = 0
        
        try:
            while self.running:
                # Check for commands
                try:
                    cmd = client_sock.recv(64).decode().strip()
                    if not cmd:
                        break
                    
                    if cmd == "START":
                        if not camera_sock:
                            # Connect to camera if not already connected
                            print("Connecting to camera server...")
                            try:
                                camera_sock = self._connect_camera()
                                camera_sock.settimeout(0.1)
                                decoder = av.codec.CodecContext.create('h264', 'r')
                                print("✓ Camera connected, H.264 decoder initialized")
                            except Exception as e:
                                error_msg = f"ERROR: Failed to connect to camera: {e}\n"
                                client_sock.send(error_msg.encode())
                                print(f"✗ Failed to connect to camera: {e}")
                                continue
                        
                        if not streaming:
                            # Start streaming from camera
                            print("Sending START command to camera...")
                            camera_sock.send(b"START\n")
                            streaming = True
                            frame_count = 0
                            pose_count = 0
                            heartbeat_frame_count = 0
                            heartbeat_pose_count = 0
                            bytes_received = 0
                            last_heartbeat = time.time()
                            print("✓ Started streaming pose data, waiting for frames...")
                    
                    elif cmd == "STOP":
                        if streaming:
                            # Stop streaming but keep camera connected
                            camera_sock.send(b"STOP\n")
                            streaming = False
                            client_sock.send(b"OK\n")
                            print("Stopped streaming (camera still connected)")
                        else:
                            client_sock.send(b"OK\n")
                    
                    elif cmd == "DISCONNECT":
                        print("Client requested disconnect")
                        break
                    else:
                        client_sock.send(b"ERROR: Unknown command\n")
                
                except socket.timeout:
                    pass
                
                # Process camera frames and stream pose data if active
                if streaming and camera_sock:
                    try:
                        data = camera_sock.recv(65536)
                        if not data:
                            print("✗ Camera connection closed")
                            streaming = False
                            camera_sock = None
                            break
                        
                        bytes_received += len(data)
                        
                        # Try to decode H.264 - this may fail until we get keyframe
                        try:
                            packet = av.Packet(data)
                            frames = decoder.decode(packet)
                        except Exception as decode_error:
                            # Ignore decode errors until we get a keyframe
                            if frame_count == 0:
                                # Still waiting for first valid frame - this is normal
                                # Log occasionally
                                current_time = time.time()
                                if current_time - last_heartbeat >= 5.0:
                                    print(f"[Heartbeat] Waiting for keyframe... ({bytes_received} bytes received)")
                                    last_heartbeat = current_time
                            else:
                                # We were receiving frames but now getting errors - that's bad
                                import traceback
                                print(f"✗ Decode error after {frame_count} frames: {decode_error}")
                                traceback.print_exc()
                                raise
                            frames = []  # No frames to process
                        
                        # Process each decoded frame
                        for av_frame in frames:
                            # First frame decoded
                            if frame_count == 0:
                                print(f"✓ First frame decoded! ({bytes_received} bytes received)")
                            
                            try:
                                # Convert to RGB numpy array
                                frame = av_frame.to_ndarray(format='rgb24')
                                
                                # Run pose detection (returns letterboxed frame)
                                keypoints, inference_time, letterboxed_frame = self.detector.detect(frame)
                                
                                # Convert to JSON and send
                                pose_data = self._format_pose_data(keypoints, letterboxed_frame)
                                num_keypoints = len(pose_data['kp'])
                                
                                # Send to client
                                json_str = json.dumps(pose_data) + "\n"
                                json_bytes = json_str.encode()
                                bytes_sent = client_sock.send(json_bytes)
                                
                                # Verify all bytes were sent
                                if bytes_sent != len(json_bytes):
                                    print(f"⚠ Warning: Partial send - sent {bytes_sent}/{len(json_bytes)} bytes")
                                
                                pose_count += 1
                                heartbeat_pose_count += 1
                                
                                # First pose sent
                                if pose_count == 1:
                                    print(f"✓ First pose sent! ({num_keypoints} keypoints, {inference_time:.1f}ms, {bytes_sent} bytes)")
                                
                                frame_count += 1
                                heartbeat_frame_count += 1
                                
                                # Heartbeat log every 5 seconds
                                current_time = time.time()
                                if current_time - last_heartbeat >= 5.0:
                                    elapsed = current_time - last_heartbeat
                                    fps = heartbeat_frame_count / elapsed if elapsed > 0 else 0
                                    print(f"[Heartbeat] {heartbeat_frame_count} frames in last {elapsed:.1f}s, "
                                          f"{fps:.1f} fps, total: {frame_count} frames, {pose_count} poses, "
                                          f"last: {num_keypoints} keypoints")
                                    # Reset interval counters
                                    heartbeat_frame_count = 0
                                    heartbeat_pose_count = 0
                                    last_heartbeat = current_time
                            
                            except (BrokenPipeError, ConnectionResetError):
                                print("✗ Client disconnected during send")
                                streaming = False
                                break
                            except Exception as pose_error:
                                # Error in pose detection or processing
                                import traceback
                                print(f"✗ Error processing frame: {pose_error}")
                                traceback.print_exc()
                                # Don't break - try next frame
                    
                    except socket.timeout:
                        # Check if we're stuck waiting for data
                        current_time = time.time()
                        if current_time - last_heartbeat >= 5.0:
                            if frame_count == 0:
                                print("[Heartbeat] Waiting for camera frames... (no data received)")
                            last_heartbeat = current_time
                        pass
                    except Exception as e:
                        # Unexpected error
                        import traceback
                        print(f"✗ Unexpected error: {e}")
                        traceback.print_exc()
                        streaming = False
                        break
        
        except Exception as e:
            print(f"✗ Client error: {e}")
        finally:
            # Disconnect from camera if still connected
            if camera_sock:
                self._disconnect_camera(camera_sock, streaming)
            
            client_sock.close()
            print(f"Client {client_addr[0]}:{client_addr[1]} disconnected "
                  f"(processed {frame_count} frames, sent {pose_count} poses)")
    
    def _format_pose_data(self, keypoints, frame=None):
        """Format keypoints as compact JSON, optionally with frame data"""
        # keypoints shape: (17, 3) -> [y, x, confidence]
        # Only include keypoints above threshold
        data = {
            "ts": int(time.time() * 1000),
            "kp": []
        }
        
        for i in range(17):
            y, x, conf = keypoints[i]
            if conf >= self.threshold:
                data["kp"].append({
                    "i": i,  # keypoint index
                    "x": round(float(x), 3),
                    "y": round(float(y), 3),
                    "c": round(float(conf), 2)
                })
        
        # Include frame if SEND_FRAMES is enabled
        if SEND_FRAMES and frame is not None:
            # Frame is already letterboxed to 192x192 by MoveNet preprocessor
            # Convert RGB to BGR for cv2.imencode
            bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            _, jpeg = cv2.imencode('.jpg', bgr_frame, [cv2.IMWRITE_JPEG_QUALITY, FRAME_JPEG_QUALITY])
            data["frame"] = base64.b64encode(jpeg.tobytes()).decode('ascii')
            data["frame_size"] = list(frame.shape[:2])  # [height, width]
        
        return data
    
    def run(self):
        """Main server loop"""
        # Setup server socket
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("0.0.0.0", self.server_port))
        server_sock.listen(1)
        server_sock.settimeout(1.0)
        
        print(f"Pose TCP Server listening on port {self.server_port}")
        print(f"Camera server: localhost:{self.camera_port}")
        print("Waiting for client connection...")
        print("(Camera will be connected when client sends START command)")
        
        try:
            while self.running:
                try:
                    client_sock, client_addr = server_sock.accept()
                    self._handle_client(client_sock, client_addr)
                    print("Waiting for new connection...")
                except socket.timeout:
                    continue
        
        finally:
            server_sock.close()
            print("Server shutdown complete")


def main():
    parser = argparse.ArgumentParser(description="MoveNet Pose Server")
    parser.add_argument(
        "--model",
        default="movenet_lightning_int8.tflite",
        help="Path to TFLite model"
    )
    parser.add_argument(
        "--camera-port",
        type=int,
        default=8554,
        help="Camera server port (default: 8554)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8766,
        help="Pose server port (default: 8766)"
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.3,
        help="Keypoint confidence threshold (default: 0.3)"
    )
    
    args = parser.parse_args()
    
    server = PoseServer(
        model_path=args.model,
        camera_port=args.camera_port,
        server_port=args.port,
        threshold=args.threshold
    )
    
    server.run()


if __name__ == "__main__":
    main()

