"""Example processor: Simple moving average filter.

This is a reference implementation to show students how to create their own processors.
"""

from typing import Dict, Any, List

# Import register_processor
# When loaded dynamically, it's injected by the loader
# When run as part of package, import normally
try:
    register_processor  # Check if already injected
except NameError:
    try:
        from processor import register_processor
    except ImportError:
        from ..processor import register_processor


@register_processor(
    "Moving Average For Accelerometer (Example)",
    "Smooths the accelerometer signal using a simple moving average over the last N samples"
)
def moving_average_filter(data: Dict[str, Any], history: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Apply a simple moving average filter to smooth IMU data.
    
    This function demonstrates:
    1. How to use the @register_processor decorator
    2. How to access historical data
    3. How to return processed data in the correct format
    
    Args:
        data: Current IMU data sample with fields:
              - ts: timestamp (ms)
              - r, p, y: roll, pitch, yaw (degrees)
              - ax, ay, az: accelerometer (raw values)
              - gx, gy, gz: gyroscope (raw values)
              - mx, my, mz: magnetometer (raw values)
              - t: temperature (°C)
        history: List of previous samples (most recent last)
        
    Returns:
        Processed data dictionary with same fields as input
    """
    # Configuration
    window_size = 10  # Number of samples to average
    
    # If we don't have enough history yet, just return the current data
    if len(history) < window_size:
        return data.copy()
    
    # Get the last window_size samples
    recent_samples = history[-window_size:]
    
    # Create a new dictionary for the smoothed data
    smoothed = data.copy()  # Start with current data
    
    # Fields to smooth (numeric values)
    numeric_fields = ['r', 'p', 'y', 'ax', 'ay', 'az', 'gx', 'gy', 'gz', 'mx', 'my', 'mz', 't']
    
    # Apply moving average to each numeric field
    for field in numeric_fields:
        if field in data:
            # Calculate average over the window
            values = [sample.get(field, 0) for sample in recent_samples]
            smoothed[field] = sum(values) / len(values)
    
    return smoothed


# ============================================================================
# STUDENT ASSIGNMENT: Create your own processors below!
# ============================================================================
# 
# Tips for students:
# 1. Copy the structure above
# 2. Give your processor a unique name
# 3. Process the data using the 'history' list if needed
# 4. Return a dictionary with the same keys as the input
# 5. Test with small changes first!
#
# Example starter code:
#
# @register_processor("My Filter", "Description of what it does")
# def my_custom_filter(data, history):
#     # Your processing code here
#     processed = data.copy()
#     
#     # Example: Scale accelerometer values
#     processed['ax'] = data['ax'] * 0.9
#     processed['ay'] = data['ay'] * 0.9
#     processed['az'] = data['az'] * 0.9
#     
#     return processed

