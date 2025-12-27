"""Thread-safe TCP client for camera H.264 streaming."""

import socket
import threading
import queue
import time
import av
import numpy as np
from typing import Optional, Callable, Tuple

class CameraClient:
    """Thread-safe TCP client for connecting to camera server and streaming H.264 video."""
    
    def __init__(self, buffer_size: int = 30):
        """
        Initialize the camera client.
        
        Args:
            buffer_size: Maximum number of frames to buffer in the queue (default 30 = 1 second @ 30fps)
        """
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.streaming = False
        self.frame_queue = queue.Queue(maxsize=buffer_size)
        self.receiver_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self.callbacks = []
        self.ip = None
        self.port = None
        self.width = 640
        self.height = 480
        self.fps = 30
        
        # PyAV decoder
        self.codec = None
        self.decoder = None
        
    def connect(self, ip: str, port: int = 8554, timeout: float = 5.0) -> bool:
        """
        Connect to the camera server.
        
        Args:
            ip: Server IP address
            port: Server port number
            timeout: Connection timeout in seconds
            
        Returns:
            True if connection successful, False otherwise
        """
        with self._lock:
            if self.connected:
                print("Already connected")
                return False
                
            try:
                self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket.settimeout(timeout)
                self.socket.connect((ip, port))
                
                # Read welcome message
                response = self.socket.recv(1024).decode().strip()
                if response == "OK":
                    self.connected = True
                    self.ip = ip
                    self.port = port
                    print(f"Connected to {ip}:{port}")
                    return True
                else:
                    print(f"Unexpected response: {response}")
                    self.socket.close()
                    self.socket = None
                    return False
                    
            except Exception as e:
                print(f"Connection failed: {e}")
                if self.socket:
                    self.socket.close()
                    self.socket = None
                return False
    
    def disconnect(self) -> bool:
        """
        Disconnect from the camera server.
        
        Returns:
            True if disconnection successful, False otherwise
        """
        with self._lock:
            if not self.connected:
                return False
                
            try:
                # Stop streaming if active
                if self.streaming:
                    self._send_command("STOP")
                    self.streaming = False
                    self._stop_event.set()
                    
                # Send disconnect command
                self._send_command("DISCONNECT")
                
                # Wait for receiver thread to finish
                if self.receiver_thread and self.receiver_thread.is_alive():
                    self.receiver_thread.join(timeout=2.0)
                
                # Close socket
                if self.socket:
                    self.socket.close()
                    self.socket = None
                    
                self.connected = False
                print("Disconnected")
                return True
                
            except Exception as e:
                print(f"Disconnect error: {e}")
                return False
    
    def config(self, fps: Optional[int] = None, width: Optional[int] = None, 
               height: Optional[int] = None, gop: Optional[int] = None) -> bool:
        """
        Configure camera parameters. Must be called before START.
        
        Args:
            fps: Frames per second
            width: Frame width in pixels
            height: Frame height in pixels
            gop: GOP size (I-frame interval)
            
        Returns:
            True if configuration successful, False otherwise
        """
        with self._lock:
            if not self.connected:
                print("Not connected")
                return False
                
            if self.streaming:
                print("Cannot configure while streaming")
                return False
            
            try:
                # Build CONFIG command
                params = []
                if fps is not None:
                    params.append(f"fps={fps}")
                    self.fps = fps
                if width is not None:
                    params.append(f"width={width}")
                    self.width = width
                if height is not None:
                    params.append(f"height={height}")
                    self.height = height
                if gop is not None:
                    params.append(f"gop={gop}")
                
                if not params:
                    return True  # No changes
                
                cmd = "CONFIG " + " ".join(params)
                self._send_command(cmd)
                
                # Read response
                self.socket.settimeout(2.0)
                response = self.socket.recv(1024).decode().strip()
                if response == "OK":
                    print(f"Configuration updated: {cmd}")
                    return True
                else:
                    print(f"Configuration failed: {response}")
                    return False
                    
            except Exception as e:
                print(f"Config failed: {e}")
                return False
    
    def start(self) -> bool:
        """
        Start streaming camera data.
        
        Returns:
            True if streaming started successfully, False otherwise
        """
        with self._lock:
            if not self.connected:
                print("Not connected")
                return False
                
            if self.streaming:
                print("Already streaming")
                return False
                
            try:
                # Clear the queue
                while not self.frame_queue.empty():
                    try:
                        self.frame_queue.get_nowait()
                    except queue.Empty:
                        break
                
                # Initialize H.264 decoder
                self.codec = av.codec.Codec('h264', 'r')
                self.decoder = av.codec.CodecContext.create('h264', 'r')
                
                # Send START command
                self._send_command("START")
                
                # Start receiver thread
                self._stop_event.clear()
                self.receiver_thread = threading.Thread(target=self._receive_loop, daemon=True)
                self.receiver_thread.start()
                
                self.streaming = True
                print("Streaming started")
                return True
                
            except Exception as e:
                print(f"Start streaming failed: {e}")
                return False
    
    def stop(self) -> bool:
        """
        Stop streaming camera data.
        
        Returns:
            True if streaming stopped successfully, False otherwise
        """
        with self._lock:
            if not self.streaming:
                return False
                
            try:
                # Send STOP command
                self._send_command("STOP")
                
                # Signal receiver thread to stop
                self._stop_event.set()
                self.streaming = False
                
                # Read the OK response
                if self.socket:
                    self.socket.settimeout(1.0)
                    response = self.socket.recv(1024).decode().strip()
                    if response == "OK":
                        print("Streaming stopped")
                    
                return True
                
            except Exception as e:
                print(f"Stop streaming failed: {e}")
                return False
    
    def _send_command(self, command: str):
        """Send a command to the server (caller must hold lock)."""
        if self.socket:
            self.socket.send(f"{command}\n".encode())
    
    def _receive_loop(self):
        """Background thread that receives and decodes H.264 stream."""
        h264_buffer = b""
        
        if self.socket:
            self.socket.settimeout(0.1)  # Non-blocking with short timeout
        
        while not self._stop_event.is_set() and self.streaming:
            try:
                # Receive data
                data = self.socket.recv(65536)  # Large buffer for video data
                if not data:
                    break
                    
                h264_buffer += data
                
                # Parse H.264 NAL units (Annex B format with start codes)
                # Start codes are: 0x00 0x00 0x00 0x01 or 0x00 0x00 0x01
                while len(h264_buffer) > 4:
                    # Find start code
                    start_code_4 = h264_buffer.find(b'\x00\x00\x00\x01')
                    start_code_3 = h264_buffer.find(b'\x00\x00\x01')
                    
                    if start_code_4 == -1 and start_code_3 == -1:
                        # No start code found, need more data
                        break
                    
                    # Determine which start code we found first
                    if start_code_4 != -1 and (start_code_3 == -1 or start_code_4 < start_code_3):
                        start_pos = start_code_4
                        start_code_len = 4
                    else:
                        start_pos = start_code_3
                        start_code_len = 3
                    
                    # Find next start code to determine NAL unit length
                    search_start = start_pos + start_code_len
                    next_start_4 = h264_buffer.find(b'\x00\x00\x00\x01', search_start)
                    next_start_3 = h264_buffer.find(b'\x00\x00\x01', search_start)
                    
                    if next_start_4 == -1 and next_start_3 == -1:
                        # No next start code yet, need more data
                        break
                    
                    # Determine next start code position
                    if next_start_4 != -1 and (next_start_3 == -1 or next_start_4 < next_start_3):
                        next_pos = next_start_4
                    else:
                        next_pos = next_start_3
                    
                    # Extract NAL unit
                    nal_unit = h264_buffer[start_pos:next_pos]
                    h264_buffer = h264_buffer[next_pos:]
                    
                    # Decode NAL unit
                    try:
                        packet = av.Packet(nal_unit)
                        frames = self.decoder.decode(packet)
                        
                        for av_frame in frames:
                            # Convert to numpy array (BGR format for OpenCV)
                            frame = av_frame.to_ndarray(format='bgr24')
                            
                            # Add to queue (non-blocking)
                            try:
                                self.frame_queue.put_nowait(frame)
                            except queue.Full:
                                # Drop oldest frame if queue is full
                                try:
                                    self.frame_queue.get_nowait()
                                    self.frame_queue.put_nowait(frame)
                                except queue.Empty:
                                    pass
                            
                            # Call registered callbacks
                            for callback in self.callbacks:
                                try:
                                    callback(frame)
                                except Exception as e:
                                    print(f"Callback error: {e}")
                                    
                    except Exception as e:
                        # Ignore decode errors (e.g., waiting for I-frame after drop)
                        pass
                            
            except socket.timeout:
                continue
            except Exception as e:
                if self.streaming:
                    print(f"Receive error: {e}")
                break
    
    def get_frame(self, timeout: Optional[float] = None) -> Optional[np.ndarray]:
        """
        Get the next frame from the queue.
        
        Args:
            timeout: Maximum time to wait for frame (None = non-blocking)
            
        Returns:
            NumPy array with frame (H, W, 3) in BGR format or None if no frame available
        """
        try:
            if timeout is None:
                return self.frame_queue.get_nowait()
            else:
                return self.frame_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def register_callback(self, callback: Callable[[np.ndarray], None]):
        """
        Register a callback function to be called when new frames arrive.
        
        Args:
            callback: Function that takes a numpy array (frame) as argument
        """
        self.callbacks.append(callback)
    
    def clear_callbacks(self):
        """Remove all registered callbacks."""
        self.callbacks.clear()
    
    def is_connected(self) -> bool:
        """Check if client is connected."""
        return self.connected
    
    def is_streaming(self) -> bool:
        """Check if data is being streamed."""
        return self.streaming
    
    def get_queue_size(self) -> int:
        """Get current number of frames in the queue."""
        return self.frame_queue.qsize()
    
    def get_resolution(self) -> Tuple[int, int]:
        """Get configured resolution (width, height)."""
        return (self.width, self.height)
    
    def get_fps(self) -> int:
        """Get configured FPS."""
        return self.fps


if __name__ == "__main__":
    # Simple test
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python client.py <ip_address>")
        sys.exit(1)
    
    client = CameraClient()
    
    if client.connect(sys.argv[1]):
        client.config(fps=30, width=640, height=480)
        client.start()
        
        # Read 10 frames
        for i in range(10):
            frame = client.get_frame(timeout=2.0)
            if frame is not None:
                print(f"Frame {i+1}: shape={frame.shape}, dtype={frame.dtype}")
            else:
                print("No frame received")
        
        client.stop()
        time.sleep(0.5)
        client.disconnect()
