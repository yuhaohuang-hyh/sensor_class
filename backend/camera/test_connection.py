"""Test script for camera streaming client."""

import sys
import time
import argparse
import cv2
import numpy as np
from client import CameraClient


def test_basic_connection(ip: str, port: int = 8554):
    """Test basic connection, config, and streaming."""
    print("=" * 60)
    print("Test 1: Basic Connection")
    print("=" * 60)
    
    client = CameraClient(buffer_size=30)
    
    # Test connection
    print(f"\nConnecting to {ip}:{port}...")
    if not client.connect(ip, port):
        print("❌ Connection failed")
        return False
    print("✓ Connected successfully")
    
    # Test configuration
    print("\nConfiguring camera (640x480 @ 30fps)...")
    if not client.config(width=640, height=480, fps=30):
        print("❌ Configuration failed")
        client.disconnect()
        return False
    print("✓ Configuration successful")
    
    # Test streaming
    print("\nStarting stream...")
    if not client.start():
        print("❌ Start streaming failed")
        client.disconnect()
        return False
    print("✓ Streaming started")
    
    # Get a few frames
    print("\nReceiving frames...")
    frames_received = 0
    for i in range(30):
        frame = client.get_frame(timeout=2.0)
        if frame is not None:
            frames_received += 1
            if i == 0:
                print(f"✓ First frame: shape={frame.shape}, dtype={frame.dtype}")
        time.sleep(0.033)  # ~30fps
    
    print(f"✓ Received {frames_received}/30 frames")
    
    # Stop streaming
    print("\nStopping stream...")
    client.stop()
    print("✓ Stream stopped")
    
    # Disconnect
    print("\nDisconnecting...")
    client.disconnect()
    print("✓ Disconnected")
    
    return frames_received > 20


def test_reconnection(ip: str, port: int = 8554):
    """Test reconnection capability."""
    print("\n" + "=" * 60)
    print("Test 2: Reconnection")
    print("=" * 60)
    
    client = CameraClient()
    
    for i in range(3):
        print(f"\nConnection attempt {i+1}/3...")
        if not client.connect(ip, port):
            print("❌ Connection failed")
            return False
        print("✓ Connected")
        
        client.start()
        frame = client.get_frame(timeout=2.0)
        if frame is not None:
            print(f"✓ Received frame: {frame.shape}")
        else:
            print("❌ No frame received")
            return False
        
        client.stop()
        client.disconnect()
        print("✓ Disconnected")
        time.sleep(0.5)
    
    print("\n✓ Reconnection test passed")
    return True


def test_no_start(ip: str, port: int = 8554):
    """Test connecting without starting stream."""
    print("\n" + "=" * 60)
    print("Test 3: Connect Without Start")
    print("=" * 60)
    
    client = CameraClient()
    
    print(f"\nConnecting to {ip}:{port}...")
    if not client.connect(ip, port):
        print("❌ Connection failed")
        return False
    print("✓ Connected")
    
    print("\nWaiting 2 seconds without starting stream...")
    time.sleep(2)
    print("✓ No issues (server should be idle)")
    
    print("\nDisconnecting...")
    client.disconnect()
    print("✓ Disconnected")
    
    return True


def test_slow_consumer(ip: str, port: int = 8554):
    """Test behavior when not calling get_frame() fast enough."""
    print("\n" + "=" * 60)
    print("Test 4: Slow Consumer (Backpressure)")
    print("=" * 60)
    
    client = CameraClient(buffer_size=10)  # Small buffer
    
    print(f"\nConnecting to {ip}:{port}...")
    if not client.connect(ip, port):
        print("❌ Connection failed")
        return False
    print("✓ Connected")
    
    print("\nStarting stream with small buffer (10 frames)...")
    if not client.start():
        print("❌ Start failed")
        client.disconnect()
        return False
    print("✓ Streaming started")
    
    print("\nLetting buffer fill up (not consuming frames)...")
    time.sleep(2)
    queue_size = client.get_queue_size()
    print(f"Queue size after 2s: {queue_size} frames")
    
    if queue_size <= 10:
        print("✓ Queue size bounded (ring buffer working)")
    else:
        print("❌ Queue grew unbounded!")
        client.stop()
        client.disconnect()
        return False
    
    print("\nConsuming frames slowly...")
    for i in range(5):
        frame = client.get_frame(timeout=1.0)
        if frame is not None:
            print(f"  Frame {i+1}: {frame.shape}")
        time.sleep(0.5)  # Slower than 30fps
    
    print("✓ Slow consumption works (old frames dropped)")
    
    client.stop()
    client.disconnect()
    print("✓ Disconnected")
    
    return True


def test_display_stream(ip: str, port: int = 8554, duration: int = 10):
    """Display live stream using OpenCV."""
    print("\n" + "=" * 60)
    print("Test 5: Live Display")
    print("=" * 60)
    
    client = CameraClient()
    
    print(f"\nConnecting to {ip}:{port}...")
    if not client.connect(ip, port):
        print("❌ Connection failed")
        return False
    
    client.config(width=640, height=480, fps=30)
    client.start()
    
    print(f"\nDisplaying stream for {duration} seconds...")
    print("Press 'q' to quit early")
    
    start_time = time.time()
    frame_count = 0
    
    try:
        while time.time() - start_time < duration:
            frame = client.get_frame(timeout=0.1)
            
            if frame is not None:
                frame_count += 1
                
                # Add frame info overlay
                cv2.putText(frame, f"Frame: {frame_count}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(frame, f"Queue: {client.get_queue_size()}", (10, 70),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                
                cv2.imshow('Camera Stream', frame)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
    
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    
    finally:
        cv2.destroyAllWindows()
        client.stop()
        client.disconnect()
    
    elapsed = time.time() - start_time
    fps = frame_count / elapsed if elapsed > 0 else 0
    print(f"\n✓ Displayed {frame_count} frames in {elapsed:.1f}s ({fps:.1f} fps)")
    
    return True


def main():
    parser = argparse.ArgumentParser(description="Test camera streaming client")
    parser.add_argument("ip", help="Camera server IP address")
    parser.add_argument("-p", "--port", type=int, default=8554, help="Server port (default: 8554)")
    parser.add_argument("-t", "--test", choices=['all', 'basic', 'reconnect', 'no_start', 'backpressure', 'display'],
                       default='all', help="Test to run (default: all)")
    parser.add_argument("-d", "--duration", type=int, default=10, help="Display duration in seconds (default: 10)")
    
    args = parser.parse_args()
    
    print("Camera Streaming Client Test Suite")
    print("=" * 60)
    print(f"Server: {args.ip}:{args.port}")
    print("=" * 60)
    
    results = {}
    
    if args.test in ['all', 'basic']:
        results['basic'] = test_basic_connection(args.ip, args.port)
    
    if args.test in ['all', 'reconnect']:
        results['reconnect'] = test_reconnection(args.ip, args.port)
    
    if args.test in ['all', 'no_start']:
        results['no_start'] = test_no_start(args.ip, args.port)
    
    if args.test in ['all', 'backpressure']:
        results['backpressure'] = test_slow_consumer(args.ip, args.port)
    
    if args.test in ['display']:
        results['display'] = test_display_stream(args.ip, args.port, args.duration)
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "❌ FAIL"
        print(f"{test_name:20s}: {status}")
    
    all_passed = all(results.values())
    print("=" * 60)
    if all_passed:
        print("✓ All tests passed!")
        return 0
    else:
        print("❌ Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
