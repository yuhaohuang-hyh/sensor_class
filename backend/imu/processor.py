"""Decorator-based processor framework for signal processing."""

import sys
import os
import inspect
import importlib.util
from pathlib import Path
from typing import Dict, Any, List, Callable, Optional, Union
from collections import deque

# Add backend directory to path for proper imports
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))


# Global registry of processors
_processors = []


class ProcessorInfo:
    """Information about a registered processor."""
    
    def __init__(self, name: str, func: Callable, description: str = ""):
        self.name = name
        self.func = func
        self.description = description
        self.enabled = True
        self.history = deque(maxlen=500)  # Rolling buffer for history
        self.state: Dict[str, Any] = {}  # Persistent state across calls
        self.display: Dict[str, str] = {}  # Display values for UI (auto-converted to strings)
        
        # Check if function accepts 'state' parameter
        sig = inspect.signature(func)
        self.accepts_state = 'state' in sig.parameters
        
    def process(self, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Process a data sample.
        
        Args:
            data: Current IMU data sample
            
        Returns:
            Processed data or None if processing failed
        """
        if not self.enabled:
            return None
            
        try:
            # Add current data to history
            self.history.append(data.copy())
            
            # Call the processor function with data, history, and optionally state
            if self.accepts_state:
                result = self.func(data, list(self.history), self.state)
            else:
                result = self.func(data, list(self.history))
            
            # Extract display dict if present, convert all values to strings
            if result and 'display' in result:
                display_data = result.pop('display')
                if isinstance(display_data, dict):
                    # Convert all values to strings for display
                    self.display = {k: str(v) for k, v in display_data.items()}
            
            return result
        except Exception as e:
            print(f"Error in processor '{self.name}': {e}")
            return None
    
    def clear_history(self):
        """Clear the history buffer and reset state."""
        self.history.clear()
        self.state.clear()
        self.display.clear()


def register_processor(name: str, description: str = ""):
    """
    Decorator to register a signal processing function.
    
    The decorated function should have the signature:
        def processor(data: dict, history: list, state: dict) -> dict
    
    The returned dict MUST contain 'x', 'y', 'z' keys with the values to plot.
    Optionally include a 'display' dict with key-value pairs to show in UI.
    
    Args:
        name: Display name for the processor
        description: Optional description of what the processor does
        
    Example:
        @register_processor("Sample Counter", "Counts samples and displays count")
        def sample_counter(data, history, state):
            state['count'] = state.get('count', 0) + 1
            return {
                'x': data['ax'], 'y': data['ay'], 'z': data['az'],
                'display': {'Samples': state['count']}
            }
    """
    def decorator(func: Callable):
        processor = ProcessorInfo(name, func, description)
        _processors.append(processor)
        return func
    return decorator


def get_processors() -> List[ProcessorInfo]:
    """
    Get list of all registered processors.
    
    Returns:
        List of ProcessorInfo objects
    """
    return _processors


def clear_processors():
    """Clear all registered processors."""
    _processors.clear()


def discover_processors(processors_dir: str = None):
    """
    Auto-discover and load processor files from the processors directory.
    
    Args:
        processors_dir: Path to processors directory (defaults to ./processors)
    """
    if processors_dir is None:
        # Default to processors/ subdirectory relative to this file
        current_dir = os.path.dirname(os.path.abspath(__file__))
        processors_dir = os.path.join(current_dir, "processors")
    
    if not os.path.exists(processors_dir):
        print(f"Processors directory not found: {processors_dir}")
        return
    
    # Get all .py files in processors directory
    for filename in os.listdir(processors_dir):
        if filename.startswith('_') or not filename.endswith('.py'):
            continue
            
        filepath = os.path.join(processors_dir, filename)
        module_name = f"imu_processors_{filename[:-3]}"  # Unique module name
        
        try:
            # Load the module with proper parent context
            spec = importlib.util.spec_from_file_location(module_name, filepath)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                
                # Inject the register_processor function into the module's namespace
                # This ensures it can be imported regardless of the import statement used
                module.register_processor = register_processor
                
                # Add to sys.modules before execution
                import sys
                sys.modules[module_name] = module
                
                # Execute the module
                spec.loader.exec_module(module)
                print(f"✓ Loaded processor module: {filename}")
        except Exception as e:
            print(f"✗ Error loading processor {filename}: {e}")
            import traceback
            traceback.print_exc()


def get_processor_by_name(name: str) -> Optional[ProcessorInfo]:
    """
    Get a processor by its name.
    
    Args:
        name: Processor name
        
    Returns:
        ProcessorInfo object or None if not found
    """
    for processor in _processors:
        if processor.name == name:
            return processor
    return None


def enable_processor(name: str):
    """Enable a processor by name."""
    processor = get_processor_by_name(name)
    if processor:
        processor.enabled = True


def disable_processor(name: str):
    """Disable a processor by name."""
    processor = get_processor_by_name(name)
    if processor:
        processor.enabled = False


def clear_all_history():
    """Clear history buffers for all processors."""
    for processor in _processors:
        processor.clear_history()


# Example usage and testing
if __name__ == "__main__":
    # Example processor registration
    @register_processor("Test Processor", "A simple test processor")
    def test_processor(data: Dict[str, Any], history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Example processor that just passes through data."""
        return data
    
    # Test the processor
    test_data = {
        'ts': 12345,
        'r': 1.0, 'p': 2.0, 'y': 3.0,
        'ax': 100, 'ay': 200, 'az': 300,
        'gx': 10, 'gy': 20, 'gz': 30,
        'mx': 1, 'my': 2, 'mz': 3,
        't': 25.5
    }
    
    processors = get_processors()
    print(f"Found {len(processors)} processor(s)")
    
    for proc in processors:
        print(f"  - {proc.name}: {proc.description}")
        result = proc.process(test_data)
        print(f"    Result: {result}")

