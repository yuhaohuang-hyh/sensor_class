#!/usr/bin/env python3
"""Test script for Whisplay AudioClient."""

from whisplay.audio_client import AudioClient

if __name__ == "__main__":
    print("Testing Whisplay Audio connection to 10.12.194.1...")
    
    try:
        with AudioClient("10.12.194.1") as audio:
            print("✓ Connected to audio server!")
            
            # Test simple speech
            message = "jumping jack, confidence 95 percent"
            print(f"Speaking: '{message}'...")
            audio.speak(message)
            
            print("✓ Audio test successful!")
    except Exception as e:
        print(f"✗ Audio test failed: {e}")
        import traceback
        traceback.print_exc()
