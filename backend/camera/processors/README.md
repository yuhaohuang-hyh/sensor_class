> **[← Back to Main README](../../../README.md)**

# Camera Vision Processors

This directory contains vision processing modules for real-time camera frame analysis. Processors are automatically discovered and loaded by the UI.

## How It Works

1. **Create a Python file** in this directory (e.g., `my_processor.py`)
2. **Import the decorator**: `from camera.processor import register_processor`
3. **Define your processing function** with the `@register_processor` decorator
4. **Click "Refresh Processors"** in the UI to load it

## Processor Template

```python
"""My custom vision processor."""

import cv2
import numpy as np
from camera.processor import register_processor


@register_processor(
    name="My Processor",
    description="What this processor does"
)
def my_processor(frame: np.ndarray, history: list) -> np.ndarray:
    """
    Process a camera frame.
    
    Args:
        frame: Input frame (H, W, 3) in BGR format, dtype uint8
        history: List for storing state between frames
        
    Returns:
        Processed frame (H, W, 3) in BGR format, dtype uint8
    """
    # Your processing code here
    processed = frame.copy()
    
    # Example: convert to grayscale and back to BGR
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    processed = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    
    return processed
```

## Function Signature

Your processor function must have this signature:

```python
def processor_function(frame: np.ndarray, history: list) -> np.ndarray:
```

### Parameters

- **frame**: Input camera frame
  - Shape: `(height, width, 3)`
  - Format: BGR (OpenCV format)
  - Type: `numpy.ndarray` with `dtype=uint8`
  - Values: 0-255

- **history**: Persistent state list
  - Use to store state between frames
  - Example: previous frames for motion detection, running averages, etc.
  - Empty list `[]` on first call

### Returns

- **processed_frame**: Your processed result
  - Must be same format as input (BGR, uint8)
  - Can be different size (will be auto-resized for display)
  - Return `None` if processing fails (original frame will be shown)

## Using the History Parameter

The `history` list allows you to maintain state between frames:

```python
@register_processor("Motion Detection", "Highlights moving objects")
def motion_detector(frame: np.ndarray, history: list) -> np.ndarray:
    # Store previous frame
    if len(history) == 0:
        history.append(frame.copy())
        return frame
    
    # Get previous frame
    prev_frame = history[0]
    
    # Compute difference
    diff = cv2.absdiff(frame, prev_frame)
    
    # Update history
    history[0] = frame.copy()
    
    return diff
```

## Example Processors

### 1. Edge Detection (Included)

```python
@register_processor("Canny Edge Detection", "Detects edges using Canny")
def edge_detection(frame: np.ndarray, history: list) -> np.ndarray:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 1.4)
    edges = cv2.Canny(blurred, 50, 150)
    return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
```

## Multiple Processors

You can register multiple processors in a single file:

```python
from ..processor import register_processor

@register_processor("Processor 1", "First processor")
def processor1(frame, history):
    return frame

@register_processor("Processor 2", "Second processor")
def processor2(frame, history):
    return frame

@register_processor("Processor 3", "Third processor")
def processor3(frame, history):
    return frame
```

## Tips

1. **Keep it fast**: Processors run in real-time. Heavy processing will drop frames.
2. **Use history wisely**: Don't store too much data (can cause memory issues).
3. **Handle errors**: Wrap risky code in try/except to prevent crashes.
4. **Test incrementally**: Start simple, add complexity gradually.
5. **Use OpenCV**: It's already imported and optimized for vision tasks.
