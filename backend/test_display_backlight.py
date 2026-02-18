#!/usr/bin/env python3
"""Test Whisplay Display with backlight enabled."""
import socket, json

HOST = "10.12.194.1"
PORT = 8767

def send(sock, cmd):
    sock.sendall((json.dumps(cmd) + "\n").encode())
    buf = ""
    while "\n" not in buf:
        buf += sock.recv(4096).decode()
    resp = json.loads(buf.split("\n")[0])
    print(f"  {cmd.get('cmd')}: {resp}")
    return resp

sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.settimeout(5.0)
sock.connect((HOST, PORT))

# Read welcome
buf = ""
while "\n" not in buf:
    buf += sock.recv(4096).decode()
print(f"Connected: {json.loads(buf.split(chr(10))[0])}")

# 1. Turn on backlight to 100%
print("\n1. Setting backlight to 100%...")
send(sock, {"cmd": "BACKLIGHT", "value": 100})

# 2. Fill screen red
print("2. Filling screen red...")
send(sock, {"cmd": "FILL", "color": 0xF800})

import time
time.sleep(1)

# 3. Write text
print("3. Writing text...")
send(sock, {"cmd": "WRITE", "lines": ["Hello!", "Display Test"], "font_size": 30, "fg": 0xFFFF, "bg": 0x0000})

# 4. Set LED green
print("4. Setting LED green...")
send(sock, {"cmd": "RGB", "r": 0, "g": 255, "b": 0})

print("\n✓ All commands sent! Check if Pi screen is showing text.")
print("Press Enter to disconnect...")
input()

sock.sendall((json.dumps({"cmd": "DISCONNECT"}) + "\n").encode())
sock.close()
print("Disconnected.")
