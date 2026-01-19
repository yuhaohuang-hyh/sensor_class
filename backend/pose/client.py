"""Thread-safe TCP client for pose data streaming."""

import socket
import threading
import json
import queue
import time
from typing import Optional, Callable, Dict, Any


class PoseClient:
    """Thread-safe TCP client for connecting to pose server and streaming keypoint data."""
    
    def __init__(self, buffer_size: int = 100):
        """
        Initialize the pose client.
        
        Args:
            buffer_size: Maximum number of pose samples to buffer in the queue
        """
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.streaming = False
        self.data_queue = queue.Queue(maxsize=buffer_size)
        self.receiver_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self.callbacks = []
        self.ip = None
        self.port = None
        
    def connect(self, ip: str, port: int = 8766, timeout: float = 5.0) -> bool:
        """
        Connect to the pose server.
        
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
        Disconnect from the pose server.
        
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
    
    def start(self) -> bool:
        """
        Start streaming pose data.
        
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
                while not self.data_queue.empty():
                    try:
                        self.data_queue.get_nowait()
                    except queue.Empty:
                        break
                
                # Send START command
                self._send_command("START")
                
                # Start receiver thread
                self._stop_event.clear()
                self.streaming = True
                self.receiver_thread = threading.Thread(target=self._receive_loop, daemon=True)
                self.receiver_thread.start()
                
                print("Streaming started")
                return True
                
            except Exception as e:
                print(f"Start streaming failed: {e}")
                return False
    
    def stop(self) -> bool:
        """
        Stop streaming pose data.
        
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
        """Background thread that receives and parses pose data."""
        buffer = ""
        bytes_received = 0
        samples_parsed = 0
        
        if self.socket:
            self.socket.settimeout(0.1)  # Non-blocking with short timeout
        
        print("[Client] Receiver thread started")
        
        while not self._stop_event.is_set() and self.streaming:
            try:
                data = self.socket.recv(4096).decode()
                if not data:
                    print("[Client] Connection closed by server")
                    break
                
                bytes_received += len(data)
                if bytes_received < 1000:  # Log first KB
                    print(f"[Client] Received {len(data)} bytes (total: {bytes_received})")
                    
                buffer += data
                
                # Process complete JSON lines
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    line = line.strip()
                    
                    if line and line.startswith('{'):
                        try:
                            parsed_data = json.loads(line)
                            samples_parsed += 1
                            
                            if samples_parsed == 1:
                                print(f"[Client] ✓ First sample parsed!")
                            
                            # Add to queue (non-blocking)
                            try:
                                self.data_queue.put_nowait(parsed_data)
                            except queue.Full:
                                # Drop oldest sample if queue is full
                                try:
                                    self.data_queue.get_nowait()
                                    self.data_queue.put_nowait(parsed_data)
                                except queue.Empty:
                                    pass
                            
                            # Call registered callbacks
                            for callback in self.callbacks:
                                try:
                                    callback(parsed_data)
                                except Exception as e:
                                    print(f"Callback error: {e}")
                                    
                        except json.JSONDecodeError as e:
                            print(f"[Client] JSON parse error: {e}, line: {line[:100]}")
                            
            except socket.timeout:
                continue
            except Exception as e:
                if self.streaming:
                    print(f"[Client] Receive error: {e}")
                break
        
        print(f"[Client] Receiver thread stopped (received {bytes_received} bytes, parsed {samples_parsed} samples)")
    
    def get_data(self, timeout: Optional[float] = None) -> Optional[Dict[str, Any]]:
        """
        Get the next pose data sample from the queue.
        
        Args:
            timeout: Maximum time to wait for data (None = non-blocking)
            
        Returns:
            Dictionary with pose keypoints or None if no data available
        """
        try:
            if timeout is None:
                return self.data_queue.get_nowait()
            else:
                return self.data_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def register_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """
        Register a callback function to be called when new data arrives.
        
        Args:
            callback: Function that takes a data dictionary as argument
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
        """Get current number of samples in the queue."""
        return self.data_queue.qsize()


if __name__ == "__main__":
    # Simple test
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python client.py <ip_address>")
        sys.exit(1)
    
    client = PoseClient()
    
    if client.connect(sys.argv[1]):
        client.start()
        
        # Read 10 samples
        for i in range(10):
            data = client.get_data(timeout=2.0)
            if data:
                print(f"Sample {i+1}: {len(data.get('kp', []))} keypoints detected")
                for kp in data.get('kp', []):
                    print(f"  Keypoint {kp['i']}: ({kp['x']:.3f}, {kp['y']:.3f}) conf={kp['c']:.2f}")
            else:
                print("No data received")
        
        client.stop()
        time.sleep(0.5)
        client.disconnect()

