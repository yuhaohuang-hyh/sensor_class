#!/usr/bin/env python3
"""Debug script for Whisplay DisplayClient connection."""

import socket
import json

HOST = "10.12.194.1"
PORT = 8767

print(f"Testing connection to {HOST}:{PORT}...")

# Test 1: Can we connect?
try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5.0)
    print(f"1. Attempting TCP connection...")
    sock.connect((HOST, PORT))
    print(f"   ✓ TCP connection established!")
    
    # Test 2: Can we read the welcome message?
    print(f"2. Reading welcome message...")
    buffer = ""
    while "\n" not in buffer:
        data = sock.recv(4096)
        if not data:
            print(f"   ✗ Server closed connection")
            break
        buffer += data.decode()
        print(f"   Received: {repr(data.decode())}")
    
    if "\n" in buffer:
        line, _ = buffer.split("\n", 1)
        welcome = json.loads(line)
        print(f"   ✓ Welcome message: {welcome}")
    
    # Test 3: Can we send a WRITE command?
    print(f"3. Sending WRITE command...")
    cmd = {"cmd": "WRITE", "lines": ["Hello!", "Test"], "font_size": 30, "fg": 0xFFFF, "bg": 0x0000}
    msg = json.dumps(cmd) + "\n"
    sock.sendall(msg.encode())
    print(f"   Sent: {cmd}")
    
    # Test 4: Can we read the response?
    print(f"4. Reading response...")
    buffer = ""
    while "\n" not in buffer:
        data = sock.recv(4096)
        if not data:
            print(f"   ✗ Server closed connection")
            break
        buffer += data.decode()
        print(f"   Received: {repr(data.decode())}")
    
    if "\n" in buffer:
        line, _ = buffer.split("\n", 1)
        response = json.loads(line)
        print(f"   ✓ Response: {response}")
    
    # Cleanup
    print(f"5. Disconnecting...")
    cmd = {"cmd": "DISCONNECT"}
    msg = json.dumps(cmd) + "\n"
    sock.sendall(msg.encode())
    sock.close()
    print(f"   ✓ Disconnected")
    
except socket.timeout as e:
    print(f"   ✗ Timeout: {e}")
except ConnectionRefusedError as e:
    print(f"   ✗ Connection refused: {e}")
    print(f"   → Is the display server running on the Raspberry Pi?")
except Exception as e:
    print(f"   ✗ Error: {e}")
    import traceback
    traceback.print_exc()
