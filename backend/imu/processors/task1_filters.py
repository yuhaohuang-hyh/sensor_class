"""
Peak Detection Methods - Design Choices

Median Filter (Window=5 & Window=9):
    Uses MAGNITUDE-BASED peak detection (sqrt(ax² + ay² + az²)).
    
    Median filters preserve more signal detail compared to low-pass filters,
    which means small fluctuations remain in the output. When detecting peaks
    on a single axis (e.g., Z-axis), device orientation significantly affects
    results - lateral movements may be misinterpreted as vertical peaks.
    
    so i use magnitude (the Euclidean norm of the acceleration vector), 
    peak detection becomes orientation-independent.

Low Pass Filter (3Hz):
    Uses FIXED THRESHOLD and DIRECTION-BASED peak detection on the Z-axis.
    
    The low-pass filter with 3Hz cutoff removes high-frequency noise and 
    produces a very smooth signal. And for now it looks good in using methods
    like fixed threshold and direction-based detection.

"""
from typing import Dict, Any, List

import numpy as np
from scipy import signal
from collections import deque


# Import register_processor
# When loaded dynamically, it's injected by the loader
# When run as part of package, import normally
try:
    register_processor  # Check if already injected
except NameError:
    from imu.processor import register_processor

# ============================================================================

# ============================Median Filter (Window=5)=========================
@register_processor(
    "Task 3 - Median Filter (Window=5)",
    "Median filtering with zero crossing and peak detection (magnitude-based)"
)
def median_filter_5_two_methods(data: Dict[str, Any], history: List[Dict[str, Any]], state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Median filter (window=5) with:
    - Zero crossing detection (on Z axis)
    - Direction-based peak detection (on magnitude)
    """
    window_size = 5
    
    state['count'] = state.get('count', 0) + 1
    
    if 'zero_crossings' not in state:
        state['zero_crossings'] = 0
        state['last_z'] = None
        
        state['peaks'] = 0
        state['last_mag'] = None
        state['last_direction'] = None
        state['last_peak_sample'] = 0
        state['MIN_HEIGHT'] = 10.0      
        state['DIRECTION_THRESHOLD'] = 0.3
        state['MIN_PEAK_INTERVAL'] = 30
    
    if len(history) < window_size:
        return {
            'x': data.get('ax', 0),
            'y': data.get('ay', 0),
            'z': data.get('az', 0),
            'display': {
                'Samples': state['count'],
                'Window': window_size,
                'Zero Z': 0,
                'Peaks': 0
            }
        }
    
    recent = history[-window_size:]
    ax_median = np.median([s.get('ax', 0) for s in recent])
    ay_median = np.median([s.get('ay', 0) for s in recent])
    az_median = np.median([s.get('az', 0) for s in recent])
    
    # magnitude
    magnitude = np.sqrt(ax_median**2 + ay_median**2 + az_median**2)
    
    # Zero crossing detection 
    if state['last_z'] is not None:
        if state['last_z'] < 0 and az_median >= 0:
            state['zero_crossings'] += 1
        print(f"Zero crossing detected! last_z={state['last_z']:.2f}, current={az_median:.2f}")
    state['last_z'] = az_median
    
    # Direction-based peak detection 
    if state['last_mag'] is not None:
        current_direction = None
        
        if magnitude > state['last_mag'] + state['DIRECTION_THRESHOLD']:
            current_direction = 1
        elif magnitude < state['last_mag'] - state['DIRECTION_THRESHOLD']:
            current_direction = -1
        else:
            current_direction = 0
        
        if state['last_direction'] == 1 and current_direction == -1:
            peak_height = state['last_mag']
            samples_since_last = state['count'] - state['last_peak_sample']
            
            if peak_height > state['MIN_HEIGHT'] and samples_since_last > state['MIN_PEAK_INTERVAL']:
                state['peaks'] += 1
                state['last_peak_sample'] = state['count']
        
        if current_direction != 0:
            state['last_direction'] = current_direction
    
    state['last_mag'] = magnitude
    
    return {
        'x': ax_median,
        'y': ay_median,
        'z': az_median,
        'display': {
            'Samples': state['count'],
            'Window': window_size,
            'Zero Z': state['zero_crossings'],
            'Peaks': state['peaks']
        }
    }

# ============================Median Filter (Window=9)=========================

@register_processor(
    "Task 3 - Median Filter (Window=9)",
    "Median filtering with zero crossing and peak detection methods"
)
def median_filter_9_peak_detection(data: Dict[str, Any], history: List[Dict[str, Any]], state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Median filter (window=9) with:
    - Zero crossing detection
    - Direction-based peak detection (with debounce)
    """
    window_size = 9
    
    state['count'] = state.get('count', 0) + 1
    
    if 'zero_crossings' not in state:
        state['zero_crossings'] = 0
        state['last_z'] = None
        
        state['peaks'] = 0
        state['last_mag'] = None
        state['last_direction'] = None
        state['last_peak_sample'] = 0
        state['MIN_HEIGHT'] = 10.0      
        state['DIRECTION_THRESHOLD'] = 0.3
        state['MIN_PEAK_INTERVAL'] = 30
    
    if len(history) < window_size:
        return {
            'x': data.get('ax', 0),
            'y': data.get('ay', 0),
            'z': data.get('az', 0),
            'display': {
                'Samples': state['count'],
                'Window': window_size,
                'Zero Z': 0,
                'Peaks': 0
            }
        }
    
    recent = history[-window_size:]
    ax_median = np.median([s.get('ax', 0) for s in recent])
    ay_median = np.median([s.get('ay', 0) for s in recent])
    az_median = np.median([s.get('az', 0) for s in recent])
    
    # magnitude
    magnitude = np.sqrt(ax_median**2 + ay_median**2 + az_median**2)
    
    # Zero crossing detection 
    if state['last_z'] is not None:
        if state['last_z'] < 0 and az_median >= 0:
            state['zero_crossings'] += 1
    state['last_z'] = az_median
    
    # Direction-based peak detection 
    if state['last_mag'] is not None:
        current_direction = None
        
        if magnitude > state['last_mag'] + state['DIRECTION_THRESHOLD']:
            current_direction = 1
        elif magnitude < state['last_mag'] - state['DIRECTION_THRESHOLD']:
            current_direction = -1
        else:
            current_direction = 0
        
        if state['last_direction'] == 1 and current_direction == -1:
            peak_height = state['last_mag']
            samples_since_last = state['count'] - state['last_peak_sample']
            
            if peak_height > state['MIN_HEIGHT'] and samples_since_last > state['MIN_PEAK_INTERVAL']:
                state['peaks'] += 1
                state['last_peak_sample'] = state['count']
        
        if current_direction != 0:
            state['last_direction'] = current_direction
    
    state['last_mag'] = magnitude
    
    return {
        'x': ax_median,
        'y': ay_median,
        'z': az_median,
        'display': {
            'Samples': state['count'],
            'Window': window_size,
            'Zero Z': state['zero_crossings'],
            'Peaks': state['peaks']
        }
    }

    


# ============================Low Pass Filter (3Hz)=========================

@register_processor(
    "Task 3 - Low Pass Filter (3Hz)",
    "Low pass filtering with zero crossing and two peak detection methods"
)
def lowpass_filter_3hz_two_methods(data: Dict[str, Any], history: List[Dict[str, Any]], state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Low pass filter (3Hz cutoff) with:
    - Zero crossing detection
    - Method 1: Fixed threshold peak detection
    - Method 2: Direction-based peak detection
    """
    # Track sample count
    state['count'] = state.get('count', 0) + 1
    
    # Initialize all counters and storage
    if 'zero_crossings' not in state:
        state['zero_crossings'] = 0
        state['last_z'] = None
        state['peaks_fixed'] = 0
        state['last_3_values'] = deque(maxlen=3)
        state['FIXED_THRESHOLD'] = 11
        state['peaks_direction'] = 0
        state['last_value'] = None
        state['last_direction'] = None
        state['MIN_HEIGHT'] = 11.0
    
    # Initialize filter on first call
    if 'filter_initialized' not in state:
        
        sampling_rate = 270
        cutoff_freq = 3.0
        
        # Design Butterworth low-pass filter
        nyquist = sampling_rate / 2.0
        normalized_cutoff = cutoff_freq / nyquist
        b, a = signal.butter(2, normalized_cutoff, btype='low')
        
        # Store filter coefficients
        state['b'] = b
        state['a'] = a
        
        # Initialize filter states for each axis
        state['zi_x'] = signal.lfilter_zi(b, a)
        state['zi_y'] = signal.lfilter_zi(b, a)
        state['zi_z'] = signal.lfilter_zi(b, a)
        
        state['filter_initialized'] = True
    
    # Get current accelerometer values
    ax = data.get('ax', 0)
    ay = data.get('ay', 0)
    az = data.get('az', 0)
    
    # Apply low-pass filter to each axis
    ax_filtered, state['zi_x'] = signal.lfilter(
        state['b'], state['a'], [ax], zi=state['zi_x']
    )
    ay_filtered, state['zi_y'] = signal.lfilter(
        state['b'], state['a'], [ay], zi=state['zi_y']
    )
    az_filtered, state['zi_z'] = signal.lfilter(
        state['b'], state['a'], [az], zi=state['zi_z']
    )
    
    # Extract scalar values
    ax_filtered = ax_filtered[0]
    ay_filtered = ay_filtered[0]
    az_filtered = az_filtered[0]
    
    # Zero crossing detection
    if state['last_z'] is not None:
        if state['last_z'] < 0 and az_filtered >= 0:
            state['zero_crossings'] += 1
    
    state['last_z'] = az_filtered
    
    # Method 1: Fixed Threshold
    state['last_3_values'].append(az_filtered)
    
    if len(state['last_3_values']) == 3:
        values = list(state['last_3_values'])
        prev = values[0]
        curr = values[1]
        next_val = values[2]
        
        if (prev < curr > next_val) and (curr >= state['FIXED_THRESHOLD']):
            state['peaks_fixed'] += 1
    
    # Method 2: Direction-based
    if state['last_value'] is not None:
        current_direction = None
        
        if az_filtered > state['last_value'] + 0.1:
            current_direction = 1
        elif az_filtered < state['last_value'] - 0.1:
            current_direction = -1
        else:
            current_direction = 0
        
        if state['last_direction'] == 1 and current_direction == -1:
            if state['last_value'] > state['MIN_HEIGHT']:
                state['peaks_direction'] += 1
        
        if current_direction != 0:
            state['last_direction'] = current_direction
    
    state['last_value'] = az_filtered
    
    return {
        'x': ax_filtered,
        'y': ay_filtered,
        'z': az_filtered,
        'display': {
            'Samples': state['count'],
            'Cutoff': '3 Hz',
            'Zero Z': state['zero_crossings'],
            'Peaks(Fix)': state['peaks_fixed'],
            'Peaks(Dir)': state['peaks_direction']
        }
    }