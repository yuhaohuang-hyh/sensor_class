"""Vision processor system for camera frame processing."""

import sys
import importlib
import inspect
import os
from pathlib import Path
from typing import Callable, Optional, Any
import numpy as np

# Add backend directory to path for proper imports
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))


class VisionProcessor:
    """Wrapper class for a vision processing function."""

    def __init__(self, func: Callable, name: str, description: str = ""):
        """
        Initialize a vision processor.

        Args:
            func: Processing function that takes a frame (numpy array) and returns processed frame
            name: Name of the processor
            description: Optional description of what the processor does
        """
        self.func = func
        self.name = name
        self.description = description
        self.history = []  # Can store processing state if needed
        self.state = {}  # Persistent state across calls
        self.display = {}  # Display values for UI (auto-converted to strings)
        self.keypoints = None  # Raw keypoints from pose estimation (if available)

    def process(self, frame: np.ndarray) -> Optional[np.ndarray]:
        """
        Process a camera frame.

        Args:
            frame: Input frame as numpy array (H, W, 3) in BGR format

        Returns:
            Processed frame as numpy array or None if processing failed
        """
        try:
            result = self.func(frame, self.history, self.state)

            # If result is a tuple/dict with display info, extract it
            if isinstance(result, dict) and 'frame' in result:
                # Extract display dict if present, convert all values to strings
                if 'display' in result:
                    display_data = result['display']
                    if isinstance(display_data, dict):
                        # Convert all values to strings for display
                        self.display = {k: str(v) for k, v in display_data.items()}
                # Extract keypoints if present (for gesture recording)
                if 'keypoints' in result:
                    self.keypoints = result['keypoints']
                else:
                    self.keypoints = None
                return result['frame']
            else:
                # Legacy support: processor returns just the frame
                self.keypoints = None
                return result
        except Exception as e:
            print(f"Error in processor '{self.name}': {e}")
            return None
    
    def clear_history(self):
        """Clear the processing history and reset state."""
        self.history.clear()
        self.state.clear()
        self.display.clear()


# Global registry of processors
_processors = []


def register_processor(name: str, description: str = ""):
    """
    Decorator to register a vision processing function.
    
    Usage:
        @register_processor("Edge Detection", "Detects edges using Canny")
        def my_edge_detector(frame, history, state):
            # process frame
            # Optionally return dict with 'frame' and 'display' keys
            return processed_frame
            # OR
            return {'frame': processed_frame, 'display': {'key': 'value'}}
    
    Args:
        name: Name of the processor
        description: Optional description
    """
    def decorator(func: Callable) -> Callable:
        processor = VisionProcessor(func, name, description)
        _processors.append(processor)
        return func
    return decorator


def discover_processors():
    """
    Discover and load all processors from the processors/ directory.
    Looks for Python files with @register_processor decorated functions.
    """
    processors_dir = Path(__file__).parent / "processors"
    
    if not processors_dir.exists():
        print(f"Processors directory not found: {processors_dir}")
        return
    
    # Get all .py files in processors directory (except __init__.py)
    processor_files = [f for f in processors_dir.glob("*.py") 
                      if f.name != "__init__.py"]
    
    for file_path in processor_files:
        module_name = f"camera.processors.{file_path.stem}"
        
        try:
            # Import or reload the module
            if module_name in importlib.sys.modules:
                importlib.reload(importlib.sys.modules[module_name])
            else:
                importlib.import_module(module_name)
            
            print(f"Loaded processor module: {file_path.name}")
        except Exception as e:
            print(f"Failed to load {file_path.name}: {e}")


def get_processors():
    """Get list of all registered processors."""
    return _processors.copy()


def clear_processors():
    """Clear all registered processors."""
    _processors.clear()


def clear_all_history():
    """Clear history for all processors."""
    for proc in _processors:
        proc.clear_history()

