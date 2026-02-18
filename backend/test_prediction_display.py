#!/usr/bin/env python3
"""Quick test: simulate gesture prediction display"""
import socket
import json

def test_display():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5.0)
        sock.connect(("10.12.194.1", 8767))
        
        # Read welcome
        buf = ""
        while "\n" not in buf:
            buf += sock.recv(4096).decode()
        print(f"Connected: {buf.strip()}")
        
        # Send prediction display
        cmd = {"cmd": "WRITE", "lines": ["jumping jack", "Conf: 95%"],
               "font_size": 30, "fg": 0xFFFF, "bg": 0x0000}
        sock.sendall((json.dumps(cmd) + "\n").encode())
        print(f"Sent: {cmd}")
        
        # Read response
        buf = ""
        while "\n" not in buf:
            buf += sock.recv(4096).decode()
        resp = json.loads(buf.strip())
        print(f"Response: {resp}")
        
        # Disconnect
        sock.sendall((json.dumps({"cmd": "DISCONNECT"}) + "\n").encode())
        sock.close()
        print("✓ Test successful! Check Pi LCD.")
        
    except Exception as e:
        print(f"✗ Test failed: {e}")

if __name__ == "__main__":
    test_display()
