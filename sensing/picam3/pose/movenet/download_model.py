#!/usr/bin/env python3
"""
Download MoveNet Lightning INT8 model for Raspberry Pi Zero 2W
This is the fastest and most memory-efficient variant
"""

import urllib.request
import os
import sys

# Model URLs from TensorFlow Hub
MODELS = {
    "lightning_int8": {
        "url": "https://tfhub.dev/google/lite-model/movenet/singlepose/lightning/tflite/int8/4?lite-format=tflite",
        "filename": "movenet_lightning_int8.tflite",
        "input_size": 192,
        "description": "Fastest, smallest - recommended for Pi Zero 2W"
    },
    "lightning_f16": {
        "url": "https://tfhub.dev/google/lite-model/movenet/singlepose/lightning/tflite/float16/4?lite-format=tflite",
        "filename": "movenet_lightning_f16.tflite",
        "input_size": 192,
        "description": "Fast, slightly more accurate than INT8"
    },
    "thunder_int8": {
        "url": "https://tfhub.dev/google/lite-model/movenet/singlepose/thunder/tflite/int8/4?lite-format=tflite",
        "filename": "movenet_thunder_int8.tflite",
        "input_size": 256,
        "description": "More accurate but slower"
    },
    "thunder_f16": {
        "url": "https://tfhub.dev/google/lite-model/movenet/singlepose/thunder/tflite/float16/4?lite-format=tflite",
        "filename": "movenet_thunder_f16.tflite",
        "input_size": 256,
        "description": "Most accurate, slowest - may be too heavy for Pi Zero 2W"
    }
}


def download_model(model_key: str = "lightning_int8", force: bool = False) -> str:
    """
    Download a MoveNet model
    
    Args:
        model_key: One of lightning_int8, lightning_f16, thunder_int8, thunder_f16
        force: Re-download even if file exists
        
    Returns:
        Path to the downloaded model file
    """
    if model_key not in MODELS:
        print(f"Unknown model: {model_key}")
        print(f"Available models: {list(MODELS.keys())}")
        sys.exit(1)
    
    model_info = MODELS[model_key]
    filename = model_info["filename"]
    url = model_info["url"]
    
    if os.path.exists(filename) and not force:
        print(f"Model already exists: {filename}")
        return filename
    
    print(f"Downloading {model_key}...")
    print(f"  Description: {model_info['description']}")
    print(f"  Input size: {model_info['input_size']}x{model_info['input_size']}")
    print(f"  URL: {url}")
    
    try:
        # Download with progress
        def show_progress(block_num, block_size, total_size):
            downloaded = block_num * block_size
            if total_size > 0:
                percent = min(100, downloaded * 100 / total_size)
                print(f"\r  Progress: {percent:.1f}% ({downloaded // 1024} KB)", end="", flush=True)
        
        urllib.request.urlretrieve(url, filename, show_progress)
        print(f"\n  Saved to: {filename}")
        
        # Verify file size
        size = os.path.getsize(filename)
        print(f"  File size: {size / 1024:.1f} KB")
        
        return filename
        
    except Exception as e:
        print(f"\nError downloading model: {e}")
        print("\nAlternative: Download manually from:")
        print(f"  {url}")
        print(f"  Save as: {filename}")
        sys.exit(1)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Download MoveNet models")
    parser.add_argument(
        "--model", 
        choices=list(MODELS.keys()),
        default="lightning_int8",
        help="Model variant to download (default: lightning_int8)"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Download all model variants"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download even if file exists"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available models"
    )
    
    args = parser.parse_args()
    
    if args.list:
        print("Available MoveNet models:\n")
        for key, info in MODELS.items():
            print(f"  {key}:")
            print(f"    File: {info['filename']}")
            print(f"    Input: {info['input_size']}x{info['input_size']}")
            print(f"    Description: {info['description']}")
            print()
        return
    
    if args.all:
        for model_key in MODELS:
            download_model(model_key, args.force)
            print()
    else:
        download_model(args.model, args.force)
    
    print("\nDone! You can now run:")
    print("  python movenet_pose.py <image.jpg>")
    print("  python camera_demo.py")


if __name__ == "__main__":
    main()
