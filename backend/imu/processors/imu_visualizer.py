"""IMU signal visualizer: generates PNG plots of 12-channel IMU timeseries.

This is the IMU equivalent of saving a video for the camera — it provides a
visual snapshot of what the IMU data looked like during a recording window.
"""

import numpy as np
from typing import List, Dict, Any


# Channel groups for the 4-row subplot layout
CHANNEL_GROUPS = [
    {
        'title': 'Accelerometer (m/s²)',
        'channels': ['ax', 'ay', 'az'],
        'labels': ['X', 'Y', 'Z'],
        'colors': ['#e74c3c', '#2ecc71', '#3498db'],  # red, green, blue
    },
    {
        'title': 'Gyroscope (rad/s)',
        'channels': ['gx', 'gy', 'gz'],
        'labels': ['X', 'Y', 'Z'],
        'colors': ['#e67e22', '#1abc9c', '#9b59b6'],  # orange, teal, purple
    },
    {
        'title': 'Rotation (degrees)',
        'channels': ['r', 'p', 'y'],
        'labels': ['Roll', 'Pitch', 'Yaw'],
        'colors': ['#f39c12', '#27ae60', '#2980b9'],  # gold, green, blue
    },
    {
        'title': 'Magnetometer (raw)',
        'channels': ['mx', 'my', 'mz'],
        'labels': ['X', 'Y', 'Z'],
        'colors': ['#c0392b', '#16a085', '#8e44ad'],  # dark red, dark teal, dark purple
    },
]


def generate_imu_plot(samples: List[Dict[str, Any]], output_path: str) -> bool:
    """
    Generate a PNG image showing all 12 IMU timeseries in a 4-row subplot layout.

    Each row contains one sensor group (Accel, Gyro, Rotation, Mag) with 3 lines
    (X, Y, Z or Roll, Pitch, Yaw).

    Args:
        samples: List of IMU sample dicts, each containing keys
                 ax, ay, az, gx, gy, gz, r, p, y, mx, my, mz
        output_path: Path to save the output PNG file

    Returns:
        True if the plot was saved successfully, False otherwise
    """
    try:
        import matplotlib
        matplotlib.use('Agg')  # Non-interactive backend for headless rendering
        import matplotlib.pyplot as plt

        num_samples = len(samples)
        if num_samples == 0:
            print("No samples to plot")
            return False

        x_axis = list(range(num_samples))

        fig, axes = plt.subplots(4, 1, figsize=(12, 8), sharex=True)
        fig.suptitle(f'IMU Signal Recording ({num_samples} samples)', fontsize=14, fontweight='bold')

        for ax, group in zip(axes, CHANNEL_GROUPS):
            for channel, label, color in zip(group['channels'], group['labels'], group['colors']):
                values = [s.get(channel, 0) for s in samples]
                ax.plot(x_axis, values, label=label, color=color, linewidth=0.8, alpha=0.9)

            ax.set_ylabel(group['title'], fontsize=9)
            ax.legend(loc='upper right', fontsize=8, ncol=3)
            ax.grid(True, alpha=0.3)
            ax.tick_params(labelsize=8)

        axes[-1].set_xlabel('Sample', fontsize=10)

        plt.tight_layout()
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close(fig)

        return True

    except Exception as e:
        print(f"Error generating IMU plot: {e}")
        return False
