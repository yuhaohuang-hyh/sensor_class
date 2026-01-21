> **[← Back to Backend README](../../README.md)**

# IMU Signal Processors - Student Assignment

This directory contains signal processing functions that transform raw IMU data in real-time.

## How It Works

1. Each processor is a Python function decorated with `@register_processor`
2. The function receives current data, historical samples, and a persistent state dict
3. The function returns **`x`, `y`, `z` values** to be plotted
4. Optionally return a **`display`** dict to show values in the UI
5. Processors are automatically discovered and loaded by the UI

## Creating Your Own Processor

### Step 1: Create a new Python file

Create a new file in this directory, e.g., `my_filter.py`, or continue adding into `example_smooth.py`.

### Step 2: Import the decorator

```python
from typing import Dict, Any, List

# register_processor is automatically available when loaded by UI
# If you want to test the file standalone, add this:
try:
    register_processor  # Check if already available
except NameError:
    from processor import register_processor
```

### Step 3: Write your processor function

```python
@register_processor("My Custom Filter", "Description of what it does")
def my_filter(data: Dict[str, Any], history: List[Dict[str, Any]], state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Your filter description.
    
    Args:
        data: Current IMU sample
        history: List of previous samples (up to 500)
        state: Persistent dict that survives across calls (resets on Start/Stop)
        
    Returns:
        Dict with 'x', 'y', 'z' keys for plotting, and optional 'display' dict
    """
    # Use state to track values across calls
    state['count'] = state.get('count', 0) + 1
    
    # Return x, y, z for the plot, and display values for the UI
    return {
        'x': data.get('ax', 0) * 0.9,
        'y': data.get('ay', 0) * 0.9,
        'z': data.get('az', 0) * 0.9,
        'display': {
            'Sample Count': state['count'],
            'Status': 'Running'
        }
    }
```

### Step 4: Test your processor

1. Save your processor file
2. Run the UI application (if not already running):
   ```bash
   cd backend
   python -m imu.ui
   ```
3. Click the **"Refresh Processors"** button in the UI
4. Your processor will appear in one of the processed signal panes!

No need to restart the application - just click refresh!

## Output Format

Your processor must return a dictionary with **`x`, `y`, `z`** keys:

```python
return {
    'x': value_for_x_axis,  # Will be plotted as "X" line
    'y': value_for_y_axis,  # Will be plotted as "Y" line  
    'z': value_for_z_axis,  # Will be plotted as "Z" line
    'display': {            # Optional: shown in UI above the plot
        'Label': value      
    }
}
```

**You decide what values to put in x, y, z!** You can use:
- Accelerometer values: `data['ax']`, `data['ay']`, `data['az']`
- Gyroscope values: `data['gx']`, `data['gy']`, `data['gz']`
- Magnetometer values: `data['mx']`, `data['my']`, `data['mz']`
- Rotation angles: `data['r']`, `data['p']`, `data['y']`
- Any computed values you want!

## State (Persistent Storage)

The `state` parameter is a dictionary that persists across function calls:

```python
def my_filter(data, history, state):
    # Increment a counter each call
    state['count'] = state.get('count', 0) + 1
    
    # Track max value ever seen
    state['max_ax'] = max(state.get('max_ax', 0), data.get('ax', 0))
    
    # Activity Detection (Magnitude > 1.5g)
    accel_mag = (data['ax']**2 + data['ay']**2 + data['az']**2)**0.5
    if accel_mag > 1.5*10:
        state['high_activity_count'] = state.get('high_activity_count', 0) + 1
    
    return {
        'x': filter_output, 
        'y': raw_value, 
        'z': 0,
        'display': {
            'Filter': filter_output,
            'High Activity Count': state.get('high_activity_count', 0)
        }
    }
```

**Important**: State resets when you click **Stop** then **Start** in the UI.

## Display (UI Output)

Return a `display` dict to show values above the plot:

```python
return {
    'x': ..., 'y': ..., 'z': ...,
    'display': {
        'Samples': state['count'],
        'Max Value': state['max_ax'],
        'Status': 'Running'
    }
}
```

**Display notes**:
- All values are automatically converted to strings
- You can display any value - numbers, strings, even dicts for debugging!
- Multiple key-value pairs are shown separated by `|`

## Input Data Format

Each IMU data sample is a dictionary with these fields:

| Field | Type | Description |
|-------|------|-------------|
| `ts` | int | Timestamp in milliseconds |
| `r` | float | Roll angle (degrees) |
| `p` | float | Pitch angle (degrees) |
| `y` | float | Yaw angle (degrees) |
| `ax` | int | Accelerometer X-axis (raw) |
| `ay` | int | Accelerometer Y-axis (raw) |
| `az` | int | Accelerometer Z-axis (raw) |
| `gx` | int | Gyroscope X-axis (raw) |
| `gy` | int | Gyroscope Y-axis (raw) |
| `gz` | int | Gyroscope Z-axis (raw) |
| `mx` | int | Magnetometer X-axis (raw) |
| `my` | int | Magnetometer Y-axis (raw) |
| `mz` | int | Magnetometer Z-axis (raw) |

## Example: Moving Average Filter

See `example_smooth.py` for a complete working example that:
- Uses the `@register_processor` decorator
- Accesses historical data
- Uses `state` to count samples and track zero crossings
- Returns `display` values shown in the UI
- Smooths accelerometer values using a moving average

## Tips

- **Start simple**: Get a basic processor working first, then add complexity
- **Use history**: The `history` list contains up to 500 previous samples
- **Use state**: Track values across calls (counters, max/min, previous values)
- **Use display**: Show computed values in the UI for debugging and feedback
- **Handle missing data**: Use `data.get('field', default_value)` to avoid errors
- **Test incrementally**: Make small changes and test after each change
- **Print for debugging**: Use `print()` statements to see what's happening
- **Copy the example**: Start by copying `example_smooth.py` and modifying it


## Debugging

If your processor doesn't appear:
1. **Click the "Refresh Processors" button** in the UI
2. Check the terminal output for error messages
3. Make sure your file ends with `.py`
4. Don't start filename with underscore `_`
5. Verify the file is saved in `backend/imu/processors/` directory
6. Check for Python syntax errors in terminal

If your processor crashes:
1. Check the terminal for error messages
2. Add try-except blocks to catch errors
3. Use print statements to debug
4. Test with simple operations first

If the streaming does not start
1. Try to Stop and Start the streaming, sometimes it gets stuck.
2. If that does not work, disconnect and reconnect the IMU.

## Need Help?

1. Read through `example_smooth.py` - it's well-commented
2. Test the example first to see how it works
3. Make small modifications to the example
4. Check for error messages in the terminal where you ran the UI

>Good luck with your signal processing assignment. :)

