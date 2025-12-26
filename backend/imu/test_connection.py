"""Simple CLI test script for IMU server connection."""

import sys
import time
from .client import IMUClient


def test_connection(ip: str, port: int = 8765, num_samples: int = 10):
    """
    Test connection to IMU server and print sample data.
    
    Args:
        ip: Server IP address
        port: Server port number
        num_samples: Number of samples to print
    """
    print(f"Testing connection to {ip}:{port}...")
    
    client = IMUClient()
    
    # Connect
    if not client.connect(ip, port):
        print("❌ Connection failed")
        return False
    
    print("✓ Connected successfully")
    
    # Start streaming
    if not client.start():
        print("❌ Failed to start streaming")
        client.disconnect()
        return False
    
    print("✓ Streaming started")
    print(f"\nReceiving {num_samples} samples...\n")
    
    # Read samples
    samples_received = 0
    start_time = time.time()
    
    for i in range(num_samples):
        data = client.get_data(timeout=2.0)
        
        if data:
            samples_received += 1
            print(f"Sample {i+1}:")
            print(f"  Timestamp: {data.get('ts', 'N/A')}")
            print(f"  Roll:  {data.get('r', 0):7.2f}°")
            print(f"  Pitch: {data.get('p', 0):7.2f}°")
            print(f"  Yaw:   {data.get('y', 0):7.2f}°")
            print(f"  Accel: X={data.get('ax', 0):6d}, Y={data.get('ay', 0):6d}, Z={data.get('az', 0):6d}")
            print(f"  Gyro:  X={data.get('gx', 0):6d}, Y={data.get('gy', 0):6d}, Z={data.get('gz', 0):6d}")
            print(f"  Mag:   X={data.get('mx', 0):6d}, Y={data.get('my', 0):6d}, Z={data.get('mz', 0):6d}")
            print(f"  Temp:  {data.get('t', 0):.2f}°C")
            print()
        else:
            print(f"⚠️  Timeout waiting for sample {i+1}")
    
    elapsed = time.time() - start_time
    
    # Stop streaming
    if not client.stop():
        print("⚠️  Failed to stop streaming cleanly")
    else:
        print("✓ Streaming stopped")
    
    # Disconnect
    time.sleep(0.5)
    if not client.disconnect():
        print("⚠️  Failed to disconnect cleanly")
    else:
        print("✓ Disconnected")
    
    # Summary
    print(f"\n{'='*60}")
    print(f"Test Summary:")
    print(f"  Samples requested: {num_samples}")
    print(f"  Samples received:  {samples_received}")
    print(f"  Time elapsed:      {elapsed:.2f}s")
    if samples_received > 0:
        print(f"  Average rate:      {samples_received/elapsed:.1f} Hz")
    print(f"{'='*60}")
    
    return samples_received == num_samples


def main():
    """Main entry point for the test script."""
    if len(sys.argv) < 2:
        print("Usage: python -m imu.test_connection <ip_address> [port] [num_samples]")
        print("\nExample:")
        print("  python -m imu.test_connection 10.12.194.1")
        print("  python -m imu.test_connection 10.12.194.1 8765 20")
        sys.exit(1)
    
    ip = sys.argv[1]
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
    num_samples = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    
    try:
        success = test_connection(ip, port, num_samples)
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

