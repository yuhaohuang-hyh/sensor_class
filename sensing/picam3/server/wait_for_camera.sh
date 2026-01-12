#!/bin/bash
# Wait for camera to be ready before starting camera_server
# This script retries until the camera responds successfully

MAX_ATTEMPTS=30
RETRY_DELAY=2

echo "Waiting for camera to be ready..."

for i in $(seq 1 $MAX_ATTEMPTS); do
    # Try to capture a single frame with rpicam-still
    # --immediate skips auto-focus delay, -t 1 is 1ms timeout
    if rpicam-still --immediate -t 1 -n -o /dev/null 2>/dev/null; then
        echo "Camera ready after $i attempt(s)"
        exit 0
    fi

    echo "Attempt $i/$MAX_ATTEMPTS: Camera not ready, waiting ${RETRY_DELAY}s..."
    sleep $RETRY_DELAY
done

echo "ERROR: Camera did not become ready after $MAX_ATTEMPTS attempts"
exit 1
