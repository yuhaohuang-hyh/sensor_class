"""Dear PyGui-based UI for real-time IMU data visualization."""

import sys
from pathlib import Path

# Add backend directory to path for proper imports
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import dearpygui.dearpygui as dpg
from collections import deque
import threading
import time
from typing import Dict, Any, Optional

from imu.client import IMUClient
from imu.processor import discover_processors, get_processors, clear_all_history


class IMUVisualizerApp:
    """Main application class for IMU data visualization."""
    
    def __init__(self):
        self.client = IMUClient()
        self.running = False
        self.update_thread: Optional[threading.Thread] = None
        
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
        
        # Accelerometer scaling factor: raw values ~1000 = 1g, so multiply by 9.81/1000
        self.accel_scale = 9.81 / 1000.0
        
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
        
    def setup_ui(self):
        """Create the Dear PyGui UI."""
        dpg.create_context()
        dpg.create_viewport(title="IMU Data Visualizer", width=1400, height=900)
        
        # Scale up the global font for better readability
        dpg.set_global_font_scale(1.3)  # 30% larger text
        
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
                        dpg.set_axis_limits_auto("accel_y_axis")
                        
                        dpg.add_line_series([], [], label="X", parent="accel_y_axis", tag="accel_x_line")
                        dpg.add_line_series([], [], label="Y", parent="accel_y_axis", tag="accel_y_line")
                        dpg.add_line_series([], [], label="Z", parent="accel_y_axis", tag="accel_z_line")
                    
                    # Gyroscope plot
                    with dpg.plot(label="Gyroscope (raw)", tag="gyro_plot"):
                        dpg.add_plot_legend()
                        dpg.add_plot_axis(dpg.mvXAxis, label="Sample", tag="gyro_x_axis")
                        dpg.add_plot_axis(dpg.mvYAxis, label="Value", tag="gyro_y_axis")
                        dpg.set_axis_limits_auto("gyro_x_axis")
                        dpg.set_axis_limits_auto("gyro_y_axis")
                        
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
    
    def on_stop(self):
        """Handle stop button click."""
        self.running = False
        if self.update_thread:
            self.update_thread.join(timeout=2.0)
        
        if self.client.stop():
            dpg.set_value("status_text", "Stopped")
            dpg.configure_item("status_indicator", color=(255, 255, 0))
            dpg.configure_item("btn_start", enabled=True)
            dpg.configure_item("btn_stop", enabled=False)
    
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
                
                self.gyro_x.append(data.get('gx', 0))
                self.gyro_y.append(data.get('gy', 0))
                self.gyro_z.append(data.get('gz', 0))
                
                self.angles_r.append(data.get('r', 0))
                self.angles_p.append(data.get('p', 0))
                self.angles_y.append(data.get('y', 0))
                
                self.mag_x.append(data.get('mx', 0))
                self.mag_y.append(data.get('my', 0))
                self.mag_z.append(data.get('mz', 0))
                
                # Process data through each processor
                for idx, proc in enumerate(self.processors):
                    processed = proc.process(data)
                    if processed:
                        # For simplicity, show accelerometer from processed data
                        self.processed_buffers[idx]['time'].append(self.sample_count)
                        self.processed_buffers[idx]['x'].append(processed.get('ax', 0))
                        self.processed_buffers[idx]['y'].append(processed.get('ay', 0))
                        self.processed_buffers[idx]['z'].append(processed.get('az', 0))
    
    def render_loop(self):
        """Main render loop."""
        while dpg.is_dearpygui_running():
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
                
                # Update processed signal plots
                for idx, buf in enumerate(self.processed_buffers):
                    if len(buf['time']) > 0:
                        proc_time = list(buf['time'])
                        dpg.set_value(f"proc{idx}_x_line", [proc_time, list(buf['x'])])
                        dpg.set_value(f"proc{idx}_y_line", [proc_time, list(buf['y'])])
                        dpg.set_value(f"proc{idx}_z_line", [proc_time, list(buf['z'])])
                        dpg.fit_axis_data(f"proc{idx}_x_axis")
                        dpg.fit_axis_data(f"proc{idx}_y_axis")
            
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
    app = IMUVisualizerApp()
    app.run()


if __name__ == "__main__":
    main()

