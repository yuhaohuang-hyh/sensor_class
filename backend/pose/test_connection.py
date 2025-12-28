"""Simple test script to verify pose server connection."""

import sys
import time
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from pose.client import PoseClient


def test_connection(ip: str, port: int = 8766, duration: int = 15):
    """
    Test connection to pose server and print received data.
    
    Args:
        ip: Server IP address
        port: Server port
        duration: How long to receive data (seconds)
    """
    print("=" * 60)
    print("Pose Server Connection Test")
    print("=" * 60)
    
    client = PoseClient()
    
    # Connect
    print(f"\n1. Connecting to {ip}:{port}...")
    if not client.connect(ip, port):
        print("✗ Connection failed!")
        return False
    print("✓ Connected successfully")
    
    # Start streaming
    print("\n2. Starting pose stream...")
    if not client.start():
        print("✗ Failed to start streaming!")
        client.disconnect()
        return False
    print("✓ Streaming started")
    
    # Receive data
    print(f"\n3. Receiving pose data for {duration} seconds...")
    print("-" * 60)
    
    start_time = time.time()
    sample_count = 0
    no_data_count = 0
    
    while time.time() - start_time < duration:
        data = client.get_data(timeout=0.1)
        
        if data:
            sample_count += 1
            keypoints = data.get('kp', [])
            timestamp = data.get('ts', 0)
            
            if sample_count == 1:
                print(f"✓ First sample received!")
            
            if sample_count % 10 == 0:  # Print every 10th sample
                print(f"Sample {sample_count}: {len(keypoints)} keypoints detected")
                for kp in keypoints[:3]:  # Show first 3 keypoints
                    print(f"  KP {kp['i']:2d}: x={kp['x']:.3f}, y={kp['y']:.3f}, conf={kp['c']:.2f}")
        else:
            no_data_count += 1
            if no_data_count % 50 == 0:  # Print every 5 seconds
                print(f"[Debug] Still waiting for data... ({no_data_count} timeouts)")
    
    print("-" * 60)
    print(f"✓ Received {sample_count} samples in {duration} seconds")
    print(f"  Average rate: {sample_count/duration:.1f} samples/sec")
    
    # Stop streaming
    print("\n4. Stopping stream...")
    if client.stop():
        print("✓ Streaming stopped")
    
    # Disconnect
    print("\n5. Disconnecting...")
    if client.disconnect():
        print("✓ Disconnected")
    
    print("\n" + "=" * 60)
    print("Test completed successfully!")
    print("=" * 60)
    
    return True


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_connection.py <ip_address> [port] [duration]")
        print("\nExample:")
        print("  python test_connection.py 10.12.194.1")
        print("  python test_connection.py 10.12.194.1 8766 10")
        sys.exit(1)
    
    ip = sys.argv[1]
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8766
    duration = int(sys.argv[3]) if len(sys.argv) > 3 else 15
    
    try:
        test_connection(ip, port, duration)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

