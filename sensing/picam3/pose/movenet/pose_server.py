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
import av
import numpy as np
from threading import Thread, Lock
from movenet_pose import MoveNetPose


class PoseServer:
    def __init__(self, model_path, camera_port=8554, server_port=8766, threshold=0.3):
        self.model_path = model_path
        self.camera_port = camera_port
        self.server_port = server_port
        self.threshold = threshold
        self.running = True
        
        # Shared state
        self.latest_keypoints = None
        self.keypoints_lock = Lock()
        
        # Initialize pose detector
        print("Initializing MoveNet...")
        self.detector = MoveNetPose(model_path, num_threads=4)
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        print(f"\nReceived signal {signum}, shutting down...")
        self.running = False
    
    def _connect_camera(self):
        """Connect to local camera server"""
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5.0)
        sock.connect(("localhost", self.camera_port))
        
        # Read welcome message
        response = sock.recv(1024).decode().strip()
        if response != "OK":
            raise Exception(f"Unexpected camera response: {response}")
        
        return sock
    
    def _camera_thread(self):
        """Background thread that continuously processes camera frames"""
        print(f"Connecting to camera server at localhost:{self.camera_port}...")
        
        while self.running:
            try:
                camera_sock = self._connect_camera()
                print("Connected to camera!")
                
                # Start streaming
                camera_sock.send(b"START\n")
                decoder = av.codec.CodecContext.create('h264', 'r')
                camera_sock.settimeout(1.0)
                
                frame_count = 0
                while self.running:
                    try:
                        data = camera_sock.recv(65536)
                        if not data:
                            print("Camera connection closed")
                            break
                        
                        # Decode H.264
                        packet = av.Packet(data)
                        frames = decoder.decode(packet)
                        
                        for av_frame in frames:
                            # Convert to RGB numpy array
                            frame = av_frame.to_ndarray(format='rgb24')
                            
                            # Run pose detection
                            keypoints, _ = self.detector.detect(frame)
                            
                            # Update shared state
                            with self.keypoints_lock:
                                self.latest_keypoints = keypoints
                            
                            frame_count += 1
                    
                    except socket.timeout:
                        continue
                    except Exception as e:
                        if frame_count == 0:  # Waiting for keyframe
                            continue
                        else:
                            raise
                
            except Exception as e:
                if self.running:
                    print(f"Camera error: {e}, reconnecting in 2s...")
                    time.sleep(2)
            finally:
                try:
                    camera_sock.close()
                except:
                    pass
    
    def _handle_client(self, client_sock, client_addr):
        """Handle individual client connection"""
        print(f"Client connected from {client_addr[0]}:{client_addr[1]}")
        
        # Set TCP_NODELAY for low latency
        client_sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        
        # Send welcome
        client_sock.send(b"OK\n")
        
        streaming = False
        client_sock.settimeout(0.1)
        
        try:
            while self.running:
                # Check for commands
                try:
                    cmd = client_sock.recv(64).decode().strip()
                    if not cmd:
                        break
                    
                    if cmd == "START":
                        streaming = True
                        print("Started streaming pose data")
                    elif cmd == "STOP":
                        streaming = False
                        client_sock.send(b"OK\n")
                        print("Stopped streaming pose data")
                    elif cmd == "DISCONNECT":
                        print("Client requested disconnect")
                        break
                    else:
                        client_sock.send(b"ERROR: Unknown command\n")
                
                except socket.timeout:
                    pass
                
                # Stream pose data if active
                if streaming:
                    with self.keypoints_lock:
                        keypoints = self.latest_keypoints
                    
                    if keypoints is not None:
                        # Convert to JSON
                        data = self._format_pose_data(keypoints)
                        try:
                            client_sock.send((json.dumps(data) + "\n").encode())
                        except (BrokenPipeError, ConnectionResetError):
                            break
                    
                    time.sleep(0.01)  # ~100Hz max
        
        except Exception as e:
            print(f"Client error: {e}")
        finally:
            client_sock.close()
            print(f"Client {client_addr[0]}:{client_addr[1]} disconnected")
    
    def _format_pose_data(self, keypoints):
        """Format keypoints as compact JSON"""
        # keypoints shape: (1, 1, 17, 3) -> [y, x, confidence]
        kp = keypoints[0, 0]  # (17, 3)
        
        # Only include keypoints above threshold
        data = {
            "ts": int(time.time() * 1000),
            "kp": []
        }
        
        for i in range(17):
            y, x, conf = kp[i]
            if conf >= self.threshold:
                data["kp"].append({
                    "i": i,  # keypoint index
                    "x": round(float(x), 3),
                    "y": round(float(y), 3),
                    "c": round(float(conf), 2)
                })
        
        return data
    
    def run(self):
        """Main server loop"""
        # Start camera processing thread
        camera_thread = Thread(target=self._camera_thread, daemon=True)
        camera_thread.start()
        
        # Setup server socket
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("0.0.0.0", self.server_port))
        server_sock.listen(1)
        server_sock.settimeout(1.0)
        
        print(f"Pose TCP Server listening on port {self.server_port}")
        print("Waiting for client connection...")
        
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

