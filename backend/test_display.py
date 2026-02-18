#!/usr/bin/env python3
"""Test script for Whisplay DisplayClient connection."""

from whisplay.display_client import DisplayClient

if __name__ == "__main__":
    print("Testing Whisplay Display connection to 10.12.194.1...")
    
    try:
        with DisplayClient("10.12.194.1") as disp:
            disp.write([
                "Hello!", 
                "Whisplay Test"
            ], font_size=30, fg=0xFFFF, bg=0x0000)
        print("✓ Display test successful!")
    except Exception as e:
        print(f"✗ Display test failed: {e}")
