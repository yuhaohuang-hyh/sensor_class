#!/bin/bash
# Script to check and start Whisplay servers on Raspberry Pi
# Run this ON THE RASPBERRY PI via SSH

echo "=== Whisplay Server Startup Script ==="
echo ""
echo "Step 1: Checking if servers are already running..."
echo "----------------------------------------------"

# Check if processes are running
DISPLAY_PID=$(pgrep -f "display_server.py")
AUDIO_PID=$(pgrep -f "audio_server.py")

if [ -n "$DISPLAY_PID" ]; then
    echo "✓ Display server is running (PID: $DISPLAY_PID)"
else
    echo "✗ Display server is NOT running"
fi

if [ -n "$AUDIO_PID" ]; then
    echo "✓ Audio server is running (PID: $AUDIO_PID)"
else
    echo "✗ Audio server is NOT running"
fi

echo ""
echo "Step 2: Checking ports..."
echo "----------------------------------------------"
netstat -tuln | grep -E "(8767|8768)" || echo "No servers listening on ports 8767 or 8768"

echo ""
echo "Step 3: Finding server scripts..."
echo "----------------------------------------------"
DISPLAY_SERVER=$(find ~ -name "display_server.py" 2>/dev/null | head -1)
AUDIO_SERVER=$(find ~ -name "audio_server.py" 2>/dev/null | head -1)

if [ -n "$DISPLAY_SERVER" ]; then
    echo "✓ Found display_server.py at: $DISPLAY_SERVER"
    WHISPLAY_DIR=$(dirname "$DISPLAY_SERVER")
else
    echo "✗ Display server script not found"
fi

if [ -n "$AUDIO_SERVER" ]; then
    echo "✓ Found audio_server.py at: $AUDIO_SERVER"
else
    echo "✗ Audio server script not found"
fi

echo ""
echo "Step 4: Starting servers (if not running)..."
echo "----------------------------------------------"

if [ -z "$DISPLAY_PID" ] && [ -n "$DISPLAY_SERVER" ]; then
    cd "$WHISPLAY_DIR"
    echo "Starting display server..."
    nohup python3 display_server.py > /tmp/display_server.log 2>&1 &
    echo "✓ Display server started (check /tmp/display_server.log for logs)"
fi

if [ -z "$AUDIO_PID" ] && [ -n "$AUDIO_SERVER" ]; then
    cd "$WHISPLAY_DIR"
    echo "Starting audio server..."
    nohup python3 audio_server.py > /tmp/audio_server.log 2>&1 &
    echo "✓ Audio server started (check /tmp/audio_server.log for logs)"
fi

echo ""
echo "Step 5: Verifying servers are now running..."
echo "----------------------------------------------"
sleep 2
netstat -tuln | grep -E "(8767|8768)"

echo ""
echo "=== Done! ==="
echo "You can now test the connection from your Mac."
