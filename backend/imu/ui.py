"""Dear PyGui-based UI for real-time IMU data visualization."""

import sys
from pathlib import Path

# Add backend directory to path for proper imports
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import argparse
import dearpygui.dearpygui as dpg
import csv
from collections import deque
import threading
import time
from datetime import datetime
from typing import Dict, Any, Optional, TextIO

from imu.client import IMUClient
from imu.processor import discover_processors, get_processors, clear_all_history

# Gesture constants
GESTURE_LABELS = ["standing", "sitting", "walking", "waving", "typing", "jogging"]
SAMPLE_DURATION = 3.0  # seconds
COUNTDOWN_DURATION = 2  # seconds before recording/prediction starts


class IMUVisualizerApp:
    """Main application class for IMU data visualization."""
    
    def __init__(self, light_mode: bool = False):
        self.client = IMUClient()
        self.running = False
        self.update_thread: Optional[threading.Thread] = None
        
        # Theme mode (set at startup, not changeable at runtime)
        self.light_mode = light_mode
        
        # Data buffers for plotting (rolling window)
        self.buffer_size = 500
        self.time_buffer = deque(maxlen=self.buffer_size)
        
        # Raw signal buffers
        self.accel_x = deque(maxlen=self.buffer_size)
        self.accel_y = deque(maxlen=self.buffer_size)
        self.accel_z = deque(maxlen=self.buffer_size)
        
        self.gyro_x = deque(maxlen=self.buffer_size)
        self.gyro_y = deque(maxlen=self.buffer_size)
        self.gyro_z = deque(maxlen=self.buffer_size)
        
        self.angles_r = deque(maxlen=self.buffer_size)
        self.angles_p = deque(maxlen=self.buffer_size)
        self.angles_y = deque(maxlen=self.buffer_size)
        
        self.mag_x = deque(maxlen=self.buffer_size)
        self.mag_y = deque(maxlen=self.buffer_size)
        self.mag_z = deque(maxlen=self.buffer_size)
        
        # Processed buffers (one set per processor)
        self.processed_buffers = []
        
        # Display toggles
        self.show_accel = True
        self.show_gyro = True
        self.show_rotation = True
        self.show_mag = True
        
        # Accelerometer scaling: 16384 raw = 1g for typical ±2g range IMU
        self.accel_scale = 9.81 / 16384.0
        
        # Gyroscope scaling: 16.4 LSB/(°/s) at ±2000°/s, convert to rad/s
        # raw_dps = raw / 16.4, then convert to rad/s: raw_dps * π/180
        self.gyro_scale = (1.0 / 16.0) * (3.14159265 / 180.0)
        
        # Discover and load processors
        discover_processors()
        self.processors = get_processors()
        
        # Initialize processed buffers for each processor
        for _ in self.processors:
            self.processed_buffers.append({
                'time': deque(maxlen=self.buffer_size),
                'x': deque(maxlen=self.buffer_size),
                'y': deque(maxlen=self.buffer_size),
                'z': deque(maxlen=self.buffer_size),
            })
        
        # Sample counter for x-axis
        self.sample_count = 0
        
        # Angle smoothing state (to reduce noise and jumps)
        self.smoothed_angles = {'r': None, 'p': None, 'y': None}
        self.angle_alpha = 0.3  # Smoothing factor (0-1, lower = smoother)
        
        # Recording state
        self.is_recording = False
        self.csv_file: Optional[TextIO] = None
        self.csv_writer = None
        
        # Theme references (initialized in setup_ui)
        self.light_theme = None
        self.dark_theme = None
        
        # Theme-adaptive colors
        self.display_text_color = (30, 30, 30) if self.light_mode else (255, 255, 100)

        # Gesture recording state
        self.gesture_recording_state = "idle"  # idle, countdown, recording
        self.gesture_recording_start_time = 0
        self.gesture_countdown_start_time = 0
        self.gesture_recorded_samples = []

        # Gesture prediction state
        self.gesture_predict_state = "idle"  # idle, countdown, recording
        self.gesture_predict_start_time = 0
        self.gesture_predict_countdown_start = 0
        self.gesture_predict_samples = []

        # Latest scaled IMU sample (shared between update_loop and state machines)
        self.latest_scaled_data: Optional[Dict[str, Any]] = None
    
    def smooth_angle(self, current: float, axis: str) -> float:
        """Smooth angle using exponential filter with circular interpolation."""
        import math
        prev = self.smoothed_angles[axis]
        if prev is None:
            self.smoothed_angles[axis] = current
            return current
        
        # Compute the shortest angular difference (handles wrap-around)
        diff = current - prev
        # Normalize diff to [-180, 180]
        while diff > 180:
            diff -= 360
        while diff < -180:
            diff += 360
        
        # Apply exponential smoothing
        smoothed = prev + self.angle_alpha * diff
        
        # Normalize result to [-180, 180]
        while smoothed > 180:
            smoothed -= 360
        while smoothed < -180:
            smoothed += 360
        
        self.smoothed_angles[axis] = smoothed
        return smoothed
        
    def setup_ui(self):
        """Create the Dear PyGui UI."""
        dpg.create_context()
        dpg.create_viewport(title="IMU Data Visualizer", width=1400, height=900)
        
        # Scale up the global font for better readability
        dpg.set_global_font_scale(1.3)  # 30% larger text
        
        # Create dark theme (default styling with disabled button support)
        with dpg.theme() as self.dark_theme:
            with dpg.theme_component(dpg.mvButton, enabled_state=False):
                dpg.add_theme_color(dpg.mvThemeCol_Button, (80, 80, 80), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (80, 80, 80), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (80, 80, 80), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_Text, (128, 128, 128), category=dpg.mvThemeCat_Core)
        
        # Create light theme for presentations (high contrast on projectors)
        with dpg.theme() as self.light_theme:
            with dpg.theme_component(dpg.mvAll):
                # Window backgrounds - clean white/light gray
                dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (250, 250, 250), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ChildBg, (255, 255, 255), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_PopupBg, (255, 255, 255), category=dpg.mvThemeCat_Core)
                
                # Frame backgrounds (input fields, etc)
                dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (225, 225, 225), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_FrameBgHovered, (200, 200, 200), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_FrameBgActive, (180, 180, 180), category=dpg.mvThemeCat_Core)
                
                # Text - dark for contrast
                dpg.add_theme_color(dpg.mvThemeCol_Text, (15, 15, 15), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_TextDisabled, (120, 120, 120), category=dpg.mvThemeCat_Core)
                
                # Title bar
                dpg.add_theme_color(dpg.mvThemeCol_TitleBg, (220, 220, 220), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_TitleBgActive, (200, 200, 200), category=dpg.mvThemeCat_Core)
                
                # Buttons - blue accent
                dpg.add_theme_color(dpg.mvThemeCol_Button, (50, 120, 220), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (70, 140, 240), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (40, 100, 200), category=dpg.mvThemeCat_Core)
                
                # Headers (collapsing headers)
                dpg.add_theme_color(dpg.mvThemeCol_Header, (180, 200, 230), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, (160, 185, 220), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_HeaderActive, (140, 170, 210), category=dpg.mvThemeCat_Core)
                
                # Separator and borders
                dpg.add_theme_color(dpg.mvThemeCol_Separator, (180, 180, 180), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_Border, (180, 180, 180), category=dpg.mvThemeCat_Core)
                
                # Checkbox
                dpg.add_theme_color(dpg.mvThemeCol_CheckMark, (50, 120, 220), category=dpg.mvThemeCat_Core)
                
                # Scrollbar
                dpg.add_theme_color(dpg.mvThemeCol_ScrollbarBg, (240, 240, 240), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrab, (180, 180, 180), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrabHovered, (160, 160, 160), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrabActive, (140, 140, 140), category=dpg.mvThemeCat_Core)
            
            # Plot colors for light theme
            with dpg.theme_component(dpg.mvPlot):
                dpg.add_theme_color(dpg.mvPlotCol_FrameBg, (245, 245, 245), category=dpg.mvThemeCat_Plots)
                dpg.add_theme_color(dpg.mvPlotCol_PlotBg, (255, 255, 255), category=dpg.mvThemeCat_Plots)
                dpg.add_theme_color(dpg.mvPlotCol_PlotBorder, (100, 100, 100), category=dpg.mvThemeCat_Plots)
                dpg.add_theme_color(dpg.mvPlotCol_LegendBg, (240, 240, 240), category=dpg.mvThemeCat_Plots)
                dpg.add_theme_color(dpg.mvPlotCol_LegendText, (20, 20, 20), category=dpg.mvThemeCat_Plots)
                dpg.add_theme_color(dpg.mvPlotCol_LegendBorder, (150, 150, 150), category=dpg.mvThemeCat_Plots)
                dpg.add_theme_color(dpg.mvPlotCol_TitleText, (20, 20, 20), category=dpg.mvThemeCat_Plots)
                dpg.add_theme_color(dpg.mvPlotCol_InlayText, (30, 30, 30), category=dpg.mvThemeCat_Plots)
                dpg.add_theme_color(dpg.mvPlotCol_AxisText, (30, 30, 30), category=dpg.mvThemeCat_Plots)
                dpg.add_theme_color(dpg.mvPlotCol_AxisGrid, (200, 200, 200), category=dpg.mvThemeCat_Plots)
            
            # Disabled button in light theme
            with dpg.theme_component(dpg.mvButton, enabled_state=False):
                dpg.add_theme_color(dpg.mvThemeCol_Button, (200, 200, 200), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (200, 200, 200), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (200, 200, 200), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_Text, (140, 140, 140), category=dpg.mvThemeCat_Core)
        
        # Apply theme based on mode
        if self.light_mode:
            dpg.bind_theme(self.light_theme)
        else:
            dpg.bind_theme(self.dark_theme)
        
        with dpg.window(label="IMU Visualizer", tag="main_window", no_close=True):
            # Control bar
            with dpg.group(horizontal=True):
                dpg.add_text("Server IP:")
                dpg.add_input_text(tag="ip_input", default_value="10.12.194.1", width=150)
                dpg.add_text("Port:")
                dpg.add_input_text(tag="port_input", default_value="8765", width=80)
                
                dpg.add_button(label="Connect", tag="btn_connect", callback=self.on_connect)
                dpg.add_button(label="Start", tag="btn_start", callback=self.on_start, enabled=False)
                dpg.add_button(label="Stop", tag="btn_stop", callback=self.on_stop, enabled=False)
                dpg.add_button(label="Disconnect", tag="btn_disconnect", callback=self.on_disconnect, enabled=False)
                
                dpg.add_separator()
                dpg.add_button(label="Refresh Processors", tag="btn_refresh", callback=self.on_refresh_processors)
                
                dpg.add_text("●", tag="status_indicator", color=(128, 128, 128))
                dpg.add_text("Disconnected", tag="status_text")
            
            # Recording control bar
            with dpg.group(horizontal=True):
                dpg.add_text("File Path:")
                dpg.add_input_text(tag="filepath_input", default_value="", width=300, 
                                  callback=self.on_filepath_change)
                dpg.add_button(label="Record", tag="btn_record", callback=self.on_record, enabled=False)
                dpg.add_button(label="Stop Record", tag="btn_stop_record", callback=self.on_stop_record, enabled=False)
                dpg.add_text("", tag="record_status")
            
            dpg.add_separator()
            
            # Raw Signal Pane
            with dpg.collapsing_header(label="Raw Signals", default_open=True):
                with dpg.group(horizontal=True):
                    dpg.add_checkbox(label="Accelerometer", tag="toggle_accel", default_value=True, 
                                   callback=self.toggle_accel)
                    dpg.add_checkbox(label="Gyroscope", tag="toggle_gyro", default_value=True,
                                   callback=self.toggle_gyro)
                    dpg.add_checkbox(label="Rotation", tag="toggle_rotation", default_value=True,
                                   callback=self.toggle_rotation)
                    dpg.add_checkbox(label="Magnetometer", tag="toggle_mag", default_value=True,
                                   callback=self.toggle_mag)
                
                # Create plots for raw signals
                with dpg.subplots(2, 2, label="", width=-1, height=400, row_ratios=[1.0, 1.0], 
                                column_ratios=[1.0, 1.0], link_all_x=True, tag="raw_subplots"):
                    # Accelerometer plot
                    with dpg.plot(label="Accelerometer (m/s²)", tag="accel_plot"):
                        dpg.add_plot_legend()
                        dpg.add_plot_axis(dpg.mvXAxis, label="Sample", tag="accel_x_axis")
                        dpg.add_plot_axis(dpg.mvYAxis, label="Acceleration (m/s²)", tag="accel_y_axis")
                        dpg.set_axis_limits_auto("accel_x_axis")
                        dpg.set_axis_limits("accel_y_axis", -20, 20)  # ±2g
                        
                        dpg.add_line_series([], [], label="X", parent="accel_y_axis", tag="accel_x_line")
                        dpg.add_line_series([], [], label="Y", parent="accel_y_axis", tag="accel_y_line")
                        dpg.add_line_series([], [], label="Z", parent="accel_y_axis", tag="accel_z_line")
                    
                    # Gyroscope plot
                    with dpg.plot(label="Gyroscope (rad/s)", tag="gyro_plot"):
                        dpg.add_plot_legend()
                        dpg.add_plot_axis(dpg.mvXAxis, label="Sample", tag="gyro_x_axis")
                        dpg.add_plot_axis(dpg.mvYAxis, label="Angular Rate (rad/s)", tag="gyro_y_axis")
                        dpg.set_axis_limits_auto("gyro_x_axis")
                        dpg.set_axis_limits("gyro_y_axis", -35, 35)  # ~±2000°/s
                        
                        dpg.add_line_series([], [], label="X", parent="gyro_y_axis", tag="gyro_x_line")
                        dpg.add_line_series([], [], label="Y", parent="gyro_y_axis", tag="gyro_y_line")
                        dpg.add_line_series([], [], label="Z", parent="gyro_y_axis", tag="gyro_z_line")
                    
                    # Rotation plot
                    with dpg.plot(label="Rotation (Roll/Pitch/Yaw)", tag="rotation_plot"):
                        dpg.add_plot_legend()
                        dpg.add_plot_axis(dpg.mvXAxis, label="Sample", tag="rotation_x_axis")
                        dpg.add_plot_axis(dpg.mvYAxis, label="Degrees", tag="rotation_y_axis")
                        dpg.set_axis_limits_auto("rotation_x_axis")
                        dpg.set_axis_limits_auto("rotation_y_axis")
                        
                        dpg.add_line_series([], [], label="Roll", parent="rotation_y_axis", tag="rotation_r_line")
                        dpg.add_line_series([], [], label="Pitch", parent="rotation_y_axis", tag="rotation_p_line")
                        dpg.add_line_series([], [], label="Yaw", parent="rotation_y_axis", tag="rotation_y_line")
                    
                    # Magnetometer plot
                    with dpg.plot(label="Magnetometer (raw)", tag="mag_plot"):
                        dpg.add_plot_legend()
                        dpg.add_plot_axis(dpg.mvXAxis, label="Sample", tag="mag_x_axis")
                        dpg.add_plot_axis(dpg.mvYAxis, label="Value", tag="mag_y_axis")
                        dpg.set_axis_limits_auto("mag_x_axis")
                        dpg.set_axis_limits_auto("mag_y_axis")
                        
                        dpg.add_line_series([], [], label="X", parent="mag_y_axis", tag="mag_x_line")
                        dpg.add_line_series([], [], label="Y", parent="mag_y_axis", tag="mag_y_line")
                        dpg.add_line_series([], [], label="Z", parent="mag_y_axis", tag="mag_z_line")
            
            dpg.add_separator()

            # Gesture Tools Section (Recording & Prediction side by side)
            with dpg.collapsing_header(label="Gesture Tools", default_open=False):
                with dpg.group(horizontal=True):
                    # Left: Recording
                    with dpg.child_window(width=350, height=200):
                        dpg.add_text("Data Recording", color=(150, 200, 255))
                        with dpg.group(horizontal=True):
                            dpg.add_text("Gesture:")
                            dpg.add_combo(GESTURE_LABELS, default_value=GESTURE_LABELS[0],
                                          tag="gesture_label", width=120)
                        with dpg.group(horizontal=True):
                            dpg.add_text("Output:")
                            dpg.add_input_text(tag="gesture_output_dir",
                                               default_value="./gesture_data", width=180)
                        dpg.add_button(label="Start Recording", tag="btn_gesture_record",
                                       callback=self.on_start_gesture_recording)
                        dpg.add_progress_bar(tag="gesture_recording_progress", default_value=0.0, width=300)
                        dpg.add_text("Ready to record", tag="gesture_recording_status")

                    # Right: Prediction
                    with dpg.child_window(width=350, height=200):
                        dpg.add_text("Prediction", color=(150, 255, 150))
                        with dpg.group(horizontal=True):
                            dpg.add_text("Model:")
                            dpg.add_input_text(tag="gesture_model_path",
                                               default_value="./imu_gesture_model.joblib", width=200)
                        dpg.add_button(label="Predict Gesture", tag="btn_gesture_predict",
                                       callback=self.on_start_gesture_predict)
                        dpg.add_progress_bar(tag="gesture_predict_progress", default_value=0.0, width=300)
                        dpg.add_text("Ready to predict", tag="gesture_predict_status")
                        dpg.add_text("", tag="gesture_predict_result", color=(0, 255, 0))

            dpg.add_separator()
            
            # Processed Signal Panes (container that can be rebuilt)
            with dpg.group(tag="processed_signals_container"):
                self.build_processed_panes()
        
        dpg.setup_dearpygui()
        dpg.show_viewport()
        dpg.set_primary_window("main_window", True)
    
    def on_connect(self):
        """Handle connect button click."""
        ip = dpg.get_value("ip_input")
        port = int(dpg.get_value("port_input"))
        
        if self.client.connect(ip, port):
            dpg.set_value("status_text", f"Connected to {ip}:{port}")
            dpg.configure_item("status_indicator", color=(0, 255, 0))
            dpg.configure_item("btn_connect", enabled=False)
            dpg.configure_item("btn_start", enabled=True)
            dpg.configure_item("btn_disconnect", enabled=True)
        else:
            dpg.set_value("status_text", "Connection failed")
            dpg.configure_item("status_indicator", color=(255, 0, 0))
    
    def on_start(self):
        """Handle start button click."""
        if self.client.start():
            # Clear all buffers
            self.clear_buffers()
            clear_all_history()
            self.sample_count = 0
            
            # Start update thread
            self.running = True
            self.update_thread = threading.Thread(target=self.update_loop, daemon=True)
            self.update_thread.start()
            
            dpg.set_value("status_text", "Streaming...")
            dpg.configure_item("status_indicator", color=(0, 255, 255))
            dpg.configure_item("btn_start", enabled=False)
            dpg.configure_item("btn_stop", enabled=True)
            self.update_record_button_state()
    
    def on_stop(self):
        """Handle stop button click."""
        # Stop recording first if active
        if self.is_recording:
            self.on_stop_record()
        
        self.running = False
        if self.update_thread:
            self.update_thread.join(timeout=2.0)
        
        self.client.stop()  # Try to stop, but update UI regardless
        dpg.set_value("status_text", "Stopped")
        dpg.configure_item("status_indicator", color=(255, 255, 0))
        dpg.configure_item("btn_start", enabled=True)
        dpg.configure_item("btn_stop", enabled=False)
        dpg.configure_item("btn_record", enabled=False)
    
    def on_disconnect(self):
        """Handle disconnect button click."""
        if self.running:
            self.on_stop()
        
        if self.client.disconnect():
            dpg.set_value("status_text", "Disconnected")
            dpg.configure_item("status_indicator", color=(128, 128, 128))
            dpg.configure_item("btn_connect", enabled=True)
            dpg.configure_item("btn_start", enabled=False)
            dpg.configure_item("btn_stop", enabled=False)
            dpg.configure_item("btn_disconnect", enabled=False)
    
    def toggle_accel(self):
        """Toggle accelerometer plot visibility."""
        self.show_accel = dpg.get_value("toggle_accel")
        dpg.configure_item("accel_plot", show=self.show_accel)
    
    def toggle_gyro(self):
        """Toggle gyroscope plot visibility."""
        self.show_gyro = dpg.get_value("toggle_gyro")
        dpg.configure_item("gyro_plot", show=self.show_gyro)
    
    def toggle_rotation(self):
        """Toggle rotation plot visibility."""
        self.show_rotation = dpg.get_value("toggle_rotation")
        dpg.configure_item("rotation_plot", show=self.show_rotation)
    
    def toggle_mag(self):
        """Toggle magnetometer plot visibility."""
        self.show_mag = dpg.get_value("toggle_mag")
        dpg.configure_item("mag_plot", show=self.show_mag)
    
    def on_filepath_change(self, sender, app_data):
        """Handle filepath input change."""
        self.update_record_button_state()
    
    def update_record_button_state(self):
        """Update record button enabled state based on streaming and filepath."""
        filepath = dpg.get_value("filepath_input").strip()
        can_record = self.running and len(filepath) > 0 and not self.is_recording
        dpg.configure_item("btn_record", enabled=can_record)
    
    def on_record(self):
        """Handle record button click - start recording to CSV."""
        filepath = dpg.get_value("filepath_input").strip()
        if not filepath:
            return
        
        # Add .csv extension if not present
        if not filepath.lower().endswith('.csv'):
            filepath = filepath + '.csv'
        
        try:
            self.csv_file = open(filepath, 'w', newline='')
            self.csv_writer = csv.writer(self.csv_file)
            
            # Write header row
            header = ['timestamp', 'packet_ts', 'sample', 
                     'ax', 'ay', 'az',
                     'gx', 'gy', 'gz',
                     'roll', 'pitch', 'yaw',
                     'mx', 'my', 'mz']
            
            # Add processor output columns
            for idx, proc in enumerate(self.processors):
                header.extend([f'{proc.name}_x', f'{proc.name}_y', f'{proc.name}_z'])
            
            self.csv_writer.writerow(header)
            
            self.is_recording = True
            dpg.configure_item("btn_record", enabled=False)
            dpg.configure_item("btn_stop_record", enabled=True)
            dpg.configure_item("btn_refresh", enabled=False)  # Disable refresh during recording
            dpg.set_value("record_status", f"Recording to: {filepath}")
            dpg.configure_item("record_status", color=(0, 255, 0))
            
        except Exception as e:
            dpg.set_value("record_status", f"Error: {str(e)}")
            dpg.configure_item("record_status", color=(255, 0, 0))
    
    def on_stop_record(self):
        """Handle stop record button click - stop recording and close CSV."""
        self.is_recording = False
        
        if self.csv_file:
            try:
                self.csv_file.close()
            except:
                pass
            self.csv_file = None
            self.csv_writer = None
        
        dpg.configure_item("btn_stop_record", enabled=False)
        dpg.configure_item("btn_refresh", enabled=True)  # Re-enable refresh after recording
        self.update_record_button_state()
        dpg.set_value("record_status", "Recording stopped")
        dpg.configure_item("record_status", color=(255, 255, 0))
    
    def build_processed_panes(self):
        """Build the processed signal panes UI section."""
        with dpg.collapsing_header(label="Processed Signals", default_open=True, parent="processed_signals_container"):
            if len(self.processors) == 0:
                dpg.add_text("No processors loaded. Add .py files to the processors/ folder and click 'Refresh Processors'!", 
                           color=(255, 200, 0))
            else:
                # Create a pane for each processor
                for idx, proc in enumerate(self.processors):
                    with dpg.collapsing_header(label=f"Pane {idx+1}: {proc.name}", default_open=(idx == 0)):
                        if proc.description:
                            dpg.add_text(f"Description: {proc.description}", color=(150, 150, 255))
                        
                        # Display text for processor output values (updated in render loop)
                        dpg.add_text("", tag=f"proc{idx}_display", color=self.display_text_color)
                        
                        with dpg.plot(label=proc.name, width=-1, height=300):
                            dpg.add_plot_legend()
                            dpg.add_plot_axis(dpg.mvXAxis, label="Sample", tag=f"proc{idx}_x_axis")
                            dpg.add_plot_axis(dpg.mvYAxis, label="Value", tag=f"proc{idx}_y_axis")
                            dpg.set_axis_limits_auto(f"proc{idx}_x_axis")
                            dpg.set_axis_limits_auto(f"proc{idx}_y_axis")
                            
                            dpg.add_line_series([], [], label="X", parent=f"proc{idx}_y_axis", tag=f"proc{idx}_x_line")
                            dpg.add_line_series([], [], label="Y", parent=f"proc{idx}_y_axis", tag=f"proc{idx}_y_line")
                            dpg.add_line_series([], [], label="Z", parent=f"proc{idx}_y_axis", tag=f"proc{idx}_z_line")
            
            # Placeholder panes if we have less than 3 processors
            remaining_panes = max(0, 3 - len(self.processors))
            for i in range(remaining_panes):
                pane_num = len(self.processors) + i + 1
                with dpg.collapsing_header(label=f"Pane {pane_num}: (Empty)", default_open=False):
                    dpg.add_text("Add a processor to enable this pane!", color=(128, 128, 128))
                    dpg.add_text("Create a .py file in backend/imu/processors/ with a @register_processor decorated function.")
    
    def on_refresh_processors(self):
        """Refresh/reload all processors from the processors directory."""
        from imu.processor import clear_processors, discover_processors, get_processors
        
        print("Refreshing processors...")
        
        # Clear existing processors
        clear_processors()
        
        # Rediscover processors
        discover_processors()
        
        # Update processor list
        self.processors = get_processors()
        
        # Rebuild processed buffers
        self.processed_buffers = []
        for _ in self.processors:
            self.processed_buffers.append({
                'time': deque(maxlen=self.buffer_size),
                'x': deque(maxlen=self.buffer_size),
                'y': deque(maxlen=self.buffer_size),
                'z': deque(maxlen=self.buffer_size),
            })
        
        # Rebuild the UI section
        # Delete all children of the container
        children = dpg.get_item_children("processed_signals_container", slot=1)
        if children:
            for child in children:
                dpg.delete_item(child)
        
        # Rebuild the panes
        self.build_processed_panes()
        
        print(f"Loaded {len(self.processors)} processor(s)")
    
    def clear_buffers(self):
        """Clear all data buffers."""
        self.time_buffer.clear()
        self.accel_x.clear()
        self.accel_y.clear()
        self.accel_z.clear()
        self.gyro_x.clear()
        self.gyro_y.clear()
        self.gyro_z.clear()
        self.angles_r.clear()
        self.angles_p.clear()
        self.angles_y.clear()
        self.mag_x.clear()
        self.mag_y.clear()
        self.mag_z.clear()
        
        for buf in self.processed_buffers:
            buf['time'].clear()
            buf['x'].clear()
            buf['y'].clear()
            buf['z'].clear()
        
        # Reset angle smoothing state
        self.smoothed_angles = {'r': None, 'p': None, 'y': None}
    
    def update_loop(self):
        """Background thread that fetches data and updates buffers."""
        while self.running:
            data = self.client.get_data(timeout=0.01)
            
            if data:
                self.sample_count += 1
                self.time_buffer.append(self.sample_count)
                
                # Update raw signal buffers (scale accelerometer to m/s²)
                self.accel_x.append(data.get('ax', 0) * self.accel_scale)
                self.accel_y.append(data.get('ay', 0) * self.accel_scale)
                self.accel_z.append(data.get('az', 0) * self.accel_scale)
                
                self.gyro_x.append(data.get('gx', 0) * self.gyro_scale)
                self.gyro_y.append(data.get('gy', 0) * self.gyro_scale)
                self.gyro_z.append(data.get('gz', 0) * self.gyro_scale)
                
                # Smooth angles to reduce noise and handle wrap-around
                self.angles_r.append(self.smooth_angle(data.get('r', 0), 'r'))
                self.angles_p.append(self.smooth_angle(data.get('p', 0), 'p'))
                self.angles_y.append(self.smooth_angle(data.get('y', 0), 'y'))
                
                self.mag_x.append(data.get('mx', 0))
                self.mag_y.append(data.get('my', 0))
                self.mag_z.append(data.get('mz', 0))
                
                # Process data through each processor with scaled values
                scaled_data = {
                    'ts': data.get('ts', 0),
                    'ax': data.get('ax', 0) * self.accel_scale,
                    'ay': data.get('ay', 0) * self.accel_scale,
                    'az': data.get('az', 0) * self.accel_scale,
                    'gx': data.get('gx', 0) * self.gyro_scale,
                    'gy': data.get('gy', 0) * self.gyro_scale,
                    'gz': data.get('gz', 0) * self.gyro_scale,
                    'r': self.angles_r[-1] if self.angles_r else 0,
                    'p': self.angles_p[-1] if self.angles_p else 0,
                    'y': self.angles_y[-1] if self.angles_y else 0,
                    'mx': data.get('mx', 0),
                    'my': data.get('my', 0),
                    'mz': data.get('mz', 0),
                }
                for idx, proc in enumerate(self.processors):
                    processed = proc.process(scaled_data)
                    if processed:
                        # Processors return x, y, z directly - they choose what values to put there
                        self.processed_buffers[idx]['time'].append(self.sample_count)
                        self.processed_buffers[idx]['x'].append(processed.get('x', 0))
                        self.processed_buffers[idx]['y'].append(processed.get('y', 0))
                        self.processed_buffers[idx]['z'].append(processed.get('z', 0))
                
                # Write to CSV if recording
                if self.is_recording and self.csv_writer:
                    current_time = datetime.now().strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]  # ISO format with ms
                    row = [
                        current_time,
                        scaled_data['ts'],
                        self.sample_count,
                        self.accel_x[-1], self.accel_y[-1], self.accel_z[-1],
                        self.gyro_x[-1], self.gyro_y[-1], self.gyro_z[-1],
                        self.angles_r[-1], self.angles_p[-1], self.angles_y[-1],
                        self.mag_x[-1], self.mag_y[-1], self.mag_z[-1]
                    ]
                    
                    # Add processor outputs
                    for idx in range(len(self.processors)):
                        if len(self.processed_buffers[idx]['x']) > 0:
                            row.extend([
                                self.processed_buffers[idx]['x'][-1],
                                self.processed_buffers[idx]['y'][-1],
                                self.processed_buffers[idx]['z'][-1]
                            ])
                        else:
                            row.extend([0, 0, 0])
                    
                    try:
                        self.csv_writer.writerow(row)
                        self.csv_file.flush()  # Ensure data is written immediately
                    except Exception as e:
                        print(f"CSV write error: {e}")

                # Collect sample for gesture recording/prediction
                self.latest_scaled_data = scaled_data
    
    # --- Gesture recording methods ---

    def on_start_gesture_recording(self):
        """Start gesture recording with countdown."""
        if not self.running:
            dpg.set_value("gesture_recording_status", "Error: Start streaming first!")
            return

        if self.gesture_recording_state != "idle":
            return

        self.gesture_recording_state = "countdown"
        self.gesture_countdown_start_time = time.time()
        self.gesture_recorded_samples = []
        dpg.configure_item("btn_gesture_record", enabled=False)

    def _update_gesture_recording_state(self):
        """Update gesture recording state machine (called from render loop)."""
        if self.gesture_recording_state == "countdown":
            elapsed = time.time() - self.gesture_countdown_start_time
            remaining = COUNTDOWN_DURATION - elapsed
            if remaining > 0:
                dpg.set_value("gesture_recording_status", f"Get ready... {int(remaining) + 1}")
                dpg.set_value("gesture_recording_progress", elapsed / COUNTDOWN_DURATION * 0.1)
            else:
                self.gesture_recording_state = "recording"
                self.gesture_recording_start_time = time.time()

        elif self.gesture_recording_state == "recording":
            elapsed = time.time() - self.gesture_recording_start_time
            progress = min(elapsed / SAMPLE_DURATION, 1.0)
            dpg.set_value("gesture_recording_status", f"Recording... {elapsed:.1f}s / {SAMPLE_DURATION}s")
            dpg.set_value("gesture_recording_progress", 0.1 + progress * 0.9)

            # Collect latest IMU sample
            if self.latest_scaled_data is not None:
                self.gesture_recorded_samples.append(self.latest_scaled_data.copy())

            if elapsed >= SAMPLE_DURATION:
                sample_name = self._save_gesture_recording()
                dpg.set_value("gesture_recording_status", f"Saved: {sample_name}")
                dpg.set_value("gesture_recording_progress", 1.0)
                self.gesture_recording_state = "idle"
                dpg.configure_item("btn_gesture_record", enabled=True)

    def _save_gesture_recording(self) -> str:
        """Save recorded IMU data to CSV and generate visualization PNG."""
        from pathlib import Path

        label = dpg.get_value("gesture_label")
        output_dir = Path(dpg.get_value("gesture_output_dir"))
        label_dir = output_dir / label
        label_dir.mkdir(parents=True, exist_ok=True)

        # Find next sample number
        existing = list(label_dir.glob(f"{label}_*_imu.csv"))
        sample_num = len(existing) + 1
        base_name = f"{label}_{sample_num:03d}"

        # Save IMU CSV
        csv_path = label_dir / f"{base_name}_imu.csv"
        with open(csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            header = ['sample_idx', 'ax', 'ay', 'az', 'gx', 'gy', 'gz',
                      'roll', 'pitch', 'yaw', 'mx', 'my', 'mz']
            writer.writerow(header)

            for idx, sample in enumerate(self.gesture_recorded_samples):
                row = [
                    idx,
                    sample.get('ax', 0), sample.get('ay', 0), sample.get('az', 0),
                    sample.get('gx', 0), sample.get('gy', 0), sample.get('gz', 0),
                    sample.get('r', 0), sample.get('p', 0), sample.get('y', 0),
                    sample.get('mx', 0), sample.get('my', 0), sample.get('mz', 0),
                ]
                writer.writerow(row)

        # Generate visualization PNG
        try:
            from imu.processors.imu_visualizer import generate_imu_plot
            plot_path = label_dir / f"{base_name}_plot.png"
            generate_imu_plot(self.gesture_recorded_samples, str(plot_path))
        except Exception as e:
            print(f"Plot generation failed: {e}")

        # Update metadata
        metadata_path = output_dir / "metadata.csv"
        write_header = not metadata_path.exists()
        with open(metadata_path, 'a', newline='') as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(['sample_name', 'label', 'num_samples', 'timestamp'])
            writer.writerow([base_name, label, len(self.gesture_recorded_samples),
                             datetime.now().isoformat()])

        return base_name

    # --- Gesture prediction methods ---

    def on_start_gesture_predict(self):
        """Start gesture prediction with countdown."""
        if not self.running:
            dpg.set_value("gesture_predict_status", "Error: Start streaming first!")
            return
        if self.gesture_predict_state != "idle":
            return

        self.gesture_predict_state = "countdown"
        self.gesture_predict_countdown_start = time.time()
        self.gesture_predict_samples = []
        dpg.set_value("gesture_predict_result", "")
        dpg.configure_item("btn_gesture_predict", enabled=False)

    def _update_gesture_predict_state(self):
        """Update gesture prediction state machine."""
        if self.gesture_predict_state == "countdown":
            elapsed = time.time() - self.gesture_predict_countdown_start
            remaining = COUNTDOWN_DURATION - elapsed
            if remaining > 0:
                dpg.set_value("gesture_predict_status", f"Get ready... {int(remaining) + 1}")
                dpg.set_value("gesture_predict_progress", elapsed / COUNTDOWN_DURATION * 0.1)
            else:
                self.gesture_predict_state = "recording"
                self.gesture_predict_start_time = time.time()

        elif self.gesture_predict_state == "recording":
            elapsed = time.time() - self.gesture_predict_start_time
            progress = min(elapsed / SAMPLE_DURATION, 1.0)
            dpg.set_value("gesture_predict_status", f"Recording... {elapsed:.1f}s / {SAMPLE_DURATION}s")
            dpg.set_value("gesture_predict_progress", 0.1 + progress * 0.8)

            # Collect latest IMU sample
            if self.latest_scaled_data is not None:
                self.gesture_predict_samples.append(self.latest_scaled_data.copy())

            if elapsed >= SAMPLE_DURATION:
                self._run_gesture_prediction()

    def _run_gesture_prediction(self):
        """Run prediction on collected IMU samples."""
        dpg.set_value("gesture_predict_status", "Predicting...")
        dpg.set_value("gesture_predict_progress", 0.95)

        from imu.processors.gesture_classifier import predict_gesture

        model_path = dpg.get_value("gesture_model_path")
        prediction, confidence = predict_gesture(self.gesture_predict_samples, model_path)

        if prediction is None:
            dpg.set_value("gesture_predict_status", "Prediction failed")
            dpg.set_value("gesture_predict_result", "")
        else:
            dpg.set_value("gesture_predict_status", "Done!")
            dpg.set_value("gesture_predict_result", f"Prediction: {prediction} ({confidence:.0%})")

        dpg.set_value("gesture_predict_progress", 1.0)
        self.gesture_predict_state = "idle"
        dpg.configure_item("btn_gesture_predict", enabled=True)

    def render_loop(self):
        """Main render loop."""
        while dpg.is_dearpygui_running():
            # Update gesture state machines
            if self.gesture_recording_state != "idle":
                self._update_gesture_recording_state()
            if self.gesture_predict_state != "idle":
                self._update_gesture_predict_state()

            # Update plots
            if self.running and len(self.time_buffer) > 0:
                time_list = list(self.time_buffer)
                
                # Update raw signal plots
                if self.show_accel:
                    dpg.set_value("accel_x_line", [time_list, list(self.accel_x)])
                    dpg.set_value("accel_y_line", [time_list, list(self.accel_y)])
                    dpg.set_value("accel_z_line", [time_list, list(self.accel_z)])
                    dpg.fit_axis_data("accel_x_axis")
                    dpg.fit_axis_data("accel_y_axis")
                
                if self.show_gyro:
                    dpg.set_value("gyro_x_line", [time_list, list(self.gyro_x)])
                    dpg.set_value("gyro_y_line", [time_list, list(self.gyro_y)])
                    dpg.set_value("gyro_z_line", [time_list, list(self.gyro_z)])
                    dpg.fit_axis_data("gyro_x_axis")
                    dpg.fit_axis_data("gyro_y_axis")
                
                if self.show_rotation:
                    dpg.set_value("rotation_r_line", [time_list, list(self.angles_r)])
                    dpg.set_value("rotation_p_line", [time_list, list(self.angles_p)])
                    dpg.set_value("rotation_y_line", [time_list, list(self.angles_y)])
                    dpg.fit_axis_data("rotation_x_axis")
                    dpg.fit_axis_data("rotation_y_axis")
                
                if self.show_mag:
                    dpg.set_value("mag_x_line", [time_list, list(self.mag_x)])
                    dpg.set_value("mag_y_line", [time_list, list(self.mag_y)])
                    dpg.set_value("mag_z_line", [time_list, list(self.mag_z)])
                    dpg.fit_axis_data("mag_x_axis")
                    dpg.fit_axis_data("mag_y_axis")
                
                # Update processed signal plots and display values
                for idx, buf in enumerate(self.processed_buffers):
                    if len(buf['time']) > 0:
                        proc_time = list(buf['time'])
                        dpg.set_value(f"proc{idx}_x_line", [proc_time, list(buf['x'])])
                        dpg.set_value(f"proc{idx}_y_line", [proc_time, list(buf['y'])])
                        dpg.set_value(f"proc{idx}_z_line", [proc_time, list(buf['z'])])
                        dpg.fit_axis_data(f"proc{idx}_x_axis")
                        dpg.fit_axis_data(f"proc{idx}_y_axis")
                    
                    # Update display values from processor
                    if idx < len(self.processors):
                        proc = self.processors[idx]
                        if proc.display:
                            display_text = "  |  ".join(f"{k}: {v}" for k, v in proc.display.items())
                            dpg.set_value(f"proc{idx}_display", display_text)
                        else:
                            dpg.set_value(f"proc{idx}_display", "")
            
            dpg.render_dearpygui_frame()
            time.sleep(0.01)  # 100 FPS max, reduces CPU usage
        
        # Cleanup
        if self.client.is_streaming():
            self.client.stop()
        if self.client.is_connected():
            self.client.disconnect()
        
        dpg.destroy_context()
    
    def run(self):
        """Start the application."""
        self.setup_ui()
        self.render_loop()


def main():
    """Entry point for the UI application."""
    parser = argparse.ArgumentParser(description="IMU Data Visualizer")
    parser.add_argument("--light", action="store_true", 
                        help="Start in light mode (better for projectors/presentations)")
    args = parser.parse_args()
    
    app = IMUVisualizerApp(light_mode=args.light)
    app.run()


if __name__ == "__main__":
    main()

