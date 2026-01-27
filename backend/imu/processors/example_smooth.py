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
    from imu.processor import register_processor


@register_processor(
    "Moving Average For Accelerometer (Example)",
    "Smooths the accelerometer signal using a simple moving average over the last N samples"
)
def moving_average_filter(data: Dict[str, Any], history: List[Dict[str, Any]], state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Apply a simple moving average filter to smooth IMU data.
    
    This function demonstrates:
    1. How to use the @register_processor decorator
    2. How to access historical data
    3. How to use persistent state across calls
    4. How to return display values for the UI
    
    Args:
        data: Current IMU data sample with fields:
              - ts: timestamp (ms)
              - r, p, y: roll, pitch, yaw (degrees)
              - ax, ay, az: accelerometer (raw values)
              - gx, gy, gz: gyroscope (raw values)
              - mx, my, mz: magnetometer (raw values)
        history: List of previous samples (most recent last)
        state: Persistent dict that survives across calls (resets on Start/Stop)
        
    Returns:
        Dict with 'x', 'y', 'z' keys for plotting, and 'display' dict for UI text
    """
    # Configuration
    window_size = 2  # Number of samples to average
    
    # Track sample count using state
    state['count'] = state.get('count', 0) + 1
    
    # Track high activity areas (Magnitude > 1.5g)
    # This shows how to use state to count events
    accel_mag = (data.get('ax', 0)**2 + data.get('ay', 0)**2 + data.get('az', 0)**2)**0.5
    if accel_mag > 1.5*10:
        state['activity_count'] = state.get('activity_count', 0) + 1
    
    # If we don't have enough history yet, return current values
    if len(history) < window_size:
        return {
            'x': data.get('ax', 0),
            'y': data.get('ay', 0),
            'z': data.get('az', 0),
            'display': {
                'Samples': state['count'],
                'Window': window_size, # fixed window size
                'High Activity Count': state.get('activity_count', 0)
            }
        }
    
    # Get the last window_size samples
    recent_samples = history[-window_size:]
    
    # Calculate smoothed accelerometer values
    ax_values = [sample.get('ax', 0) for sample in recent_samples]
    ay_values = [sample.get('ay', 0) for sample in recent_samples]
    az_values = [sample.get('az', 0) for sample in recent_samples]
    
    return {
        'x': sum(ax_values) / len(ax_values),
        'y': sum(ay_values) / len(ay_values),
        'z': sum(az_values) / len(az_values),
        'display': {
            'Samples': state['count'],
            'Window': window_size, # fixed window size
            'High Activity Count': state.get('activity_count', 0)
        }
    }

@register_processor(
    "Sampling Rate for the data",
    "Counts the number of samples received per second"
)
def sampling_rate(data: Dict[str, Any], history: List[Dict[str, Any]], state: Dict[str, Any]) -> Dict[str, Any]:
    """
    This function demonstrates:
    1. How to use the @register_processor decorator
    2. How to access historical data
    3. How to use persistent state across calls
    4. How to return display values for the UI
    
    Args:
        data: Current IMU data sample with fields:
              - ts: timestamp (ms)
              - r, p, y: roll, pitch, yaw (degrees)
              - ax, ay, az: accelerometer (raw values)
              - gx, gy, gz: gyroscope (raw values)
              - mx, my, mz: magnetometer (raw values)
        history: List of previous samples (most recent last)
        state: Persistent dict that survives across calls (resets on Start/Stop)
        
    Returns:
        Dict with 'x', 'y', 'z' keys for plotting, and 'display' dict for UI text
    """
     
    
    
    # get the average fps in last 5 seconds
    timestamps = [sample.get('ts', 0) for sample in history]
    return {
        'x': 0,
        'y': 0,
        'z': 0,
        'display': {
            'Sampling Rate': len(history)*1000 / ((data.get('ts', 0)) - min(timestamps)),
            'current timestamp': data.get('ts', 0)
        }
    }



# ============================================================================
# STUDENT ASSIGNMENT: Create your own processors!
# ============================================================================
# 
# Tips for students:
# 1. Copy the structure above
# 2. Give your processor a unique name
# 3. Add 'state' parameter to access persistent storage (resets on Start/Stop)
# 4. Return a dict with 'x', 'y', 'z' keys - YOU choose what values to put there!
# 5. Return a 'display' dict to show values in the UI
# 6. You can use any input fields (ax, ay, az, gx, gy, gz, mx, my, mz, r, p, y, t)
# 7. Test with small changes first!
#
# Example with state and display:
#
# @register_processor("Peak Detector", "Detects peaks in acceleration")
# def peak_detector(data, history, state):
#     ax = data.get('ax', 0)
#     
#     # Track max value seen
#     state['max_ax'] = max(state.get('max_ax', ax), ax)
#     state['min_ax'] = min(state.get('min_ax', ax), ax)
#     
#     return {
#         'x': ax,
#         'y': state['max_ax'],
#         'z': state['min_ax'],
#         'display': {
#             'Max': state['max_ax'],
#             'Min': state['min_ax'],
#             'Range': state['max_ax'] - state['min_ax']
#         }
#     }



# @register_processor(
#     "Tap Counter",
#     "Count no. of taps based on high accel magnitude"
# )
# def tap_counter(data: Dict[str, Any], history: List[Dict[str, Any]], state: Dict[str, Any]) -> Dict[str, Any]:
#     """
#     This function demonstrates:
#     1. How to use the @register_processor decorator
#     2. How to access historical data
#     3. How to use persistent state across calls
#     4. How to return display values for the UI
    
#     Args:
#         data: Current IMU data sample with fields:
#               - ts: timestamp (ms)
#               - r, p, y: roll, pitch, yaw (degrees)
#               - ax, ay, az: accelerometer (raw values)
#               - gx, gy, gz: gyroscope (raw values)
#               - mx, my, mz: magnetometer (raw values)
#         history: List of previous samples (most recent last)
#         state: Persistent dict that survives across calls (resets on Start/Stop)
        
#     Returns:
#         Dict with 'x', 'y', 'z' keys for plotting, and 'display' dict for UI text
#     """
#     # Track sample count using state
#     state['count'] = state.get('count', 0) + 1
    
#     # Check if any of the accelerometer values are above 1.5g
#     # This shows how to use state to count events
#     if data.get('ay', 0) > 1.2*10:
#         state['tap_count'] = state.get('tap_count', 0) + 1
    
#     return {
#         'x': data.get('ax', 0),
#         'y': data.get('ay', 0),
#         'z': data.get('az', 0),
#         'display': {
#             'Samples': state['count'],
#             'Tap Count': state.get('tap_count', 0)
#         }
#     }
