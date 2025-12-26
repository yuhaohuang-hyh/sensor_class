# IMU Signal Processors - Student Assignment

This directory contains signal processing functions that transform raw IMU data in real-time.

## How It Works

1. Each processor is a Python function decorated with `@register_processor`
2. The function receives current data and historical samples
3. The function returns processed data in the same format
4. Processors are automatically discovered and loaded by the UI

## Creating Your Own Processor

### Step 1: Create a new Python file

Create a new file in this directory, e.g., `my_filter.py`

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
def my_filter(data: Dict[str, Any], history: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Your filter description.
    
    Args:
        data: Current IMU sample
        history: List of previous samples (up to 500)
        
    Returns:
        Processed data dictionary
    """
    # Start with a copy of the input data
    processed = data.copy()
    
    # Your processing logic here
    # Example: Simple scaling
    processed['ax'] = data['ax'] * 0.9
    
    return processed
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

## Data Format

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
| `t` | float | Temperature (°C) |

## Example: Moving Average Filter

See `example_smooth.py` for a complete working example that:
- Uses the `@register_processor` decorator
- Accesses historical data
- Smooths the signal using a moving average
- Returns properly formatted data

## Tips

- **Start simple**: Get a basic processor working first, then add complexity
- **Use history**: The `history` list contains up to 500 previous samples
- **Handle missing data**: Use `data.get('field', default_value)` to avoid errors
- **Test incrementally**: Make small changes and test after each change
- **Print for debugging**: Use `print()` statements to see what's happening
- **Copy the example**: Start by copying `example_smooth.py` and modifying it

## Common Patterns

### Pattern 1: Process all axes the same way
```python
for axis in ['ax', 'ay', 'az']:
    processed[axis] = some_function(data[axis])
```

### Pattern 2: Use a sliding window
```python
window_size = 20
if len(history) >= window_size:
    recent = history[-window_size:]
    # Process recent samples
```

### Pattern 3: Exponential smoothing
```python
alpha = 0.3  # Smoothing factor (0-1)
if len(history) > 0:
    prev = history[-1]
    processed['ax'] = alpha * data['ax'] + (1 - alpha) * prev['ax']
```

### Pattern 4: Calculate derivative
```python
if len(history) > 0:
    prev = history[-1]
    dt = (data['ts'] - prev['ts']) / 1000.0  # Convert ms to seconds
    processed['vx'] = (data['ax'] - prev['ax']) / dt  # Velocity
```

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

## Need Help?

1. Read through `example_smooth.py` - it's well-commented
2. Test the example first to see how it works
3. Make small modifications to the example
4. Check for error messages in the terminal where you ran the UI

Good luck with your signal processing assignment! 🚀

