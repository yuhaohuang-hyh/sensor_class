"""Dear PyGui-based UI for real-time camera frame visualization."""

import sys
from pathlib import Path

# Add backend directory to path for proper imports
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import dearpygui.dearpygui as dpg
import threading
import time
import numpy as np
import cv2
from typing import Optional

from camera.client import CameraClient
from camera.processor import discover_processors, get_processors, clear_all_history


class CameraVisualizerApp:
    """Main application class for camera frame visualization."""
    
    def __init__(self):
        self.client = CameraClient(buffer_size=10)  # Small buffer for low latency
        self.running = False
        self.update_thread: Optional[threading.Thread] = None
        
        # Current frames
        self.current_frame: Optional[np.ndarray] = None
        self.processed_frames = []  # One per processor
        
        # Texture data for DearPyGUI (need to keep references)
        self.raw_texture_data = None
        self.processed_texture_data = []
        
        # Display size
        self.display_width = 640
        self.display_height = 480
        
        # Discover and load processors
        discover_processors()
        self.processors = get_processors()
        
        # FPS tracking
        self.fps_counter = 0
        self.fps_last_time = time.time()
        self.fps_display = 0.0
        
    def setup_ui(self):
        """Create the Dear PyGui UI."""
        dpg.create_context()
        dpg.create_viewport(title="Camera Visualizer", width=1400, height=900)
        
        # Scale up the global font for better readability
        dpg.set_global_font_scale(1.3)
        
        # Create a global theme for disabled button styling
        with dpg.theme() as disabled_theme:
            with dpg.theme_component(dpg.mvButton, enabled_state=False):
                dpg.add_theme_color(dpg.mvThemeCol_Button, (80, 80, 80), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (80, 80, 80), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (80, 80, 80), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_Text, (128, 128, 128), category=dpg.mvThemeCat_Core)
        dpg.bind_theme(disabled_theme)
        with dpg.window(label="Camera Visualizer", tag="main_window", no_close=True):
            # Control bar
            with dpg.group(horizontal=True):
                dpg.add_text("Server IP:")
                dpg.add_input_text(tag="ip_input", default_value="10.12.194.1", width=150)
                dpg.add_text("Port:")
                dpg.add_input_text(tag="port_input", default_value="8554", width=80)
                
                dpg.add_button(label="Connect", tag="btn_connect", callback=self.on_connect)
                dpg.add_button(label="Start", tag="btn_start", callback=self.on_start, enabled=False)
                dpg.add_button(label="Stop", tag="btn_stop", callback=self.on_stop, enabled=False)
                dpg.add_button(label="Disconnect", tag="btn_disconnect", callback=self.on_disconnect, enabled=False)
                
                dpg.add_separator()
                dpg.add_button(label="Refresh Processors", tag="btn_refresh", callback=self.on_refresh_processors)
                
                dpg.add_text("●", tag="status_indicator", color=(128, 128, 128))
                dpg.add_text("Disconnected", tag="status_text")
                dpg.add_text("0.0 fps", tag="fps_text")
            
            dpg.add_separator()
            
            # Info text about fixed configuration
            dpg.add_text("Camera: 640x480 @ 15fps (fixed)", color=(150, 150, 150))
            
            dpg.add_separator()
            
            # Raw Camera Feed
            with dpg.collapsing_header(label="Raw Camera Feed", default_open=True):
                # Create texture for raw frame
                # Initialize with blank image
                blank_image = np.zeros((self.display_height, self.display_width, 4), dtype=np.float32)
                self.raw_texture_data = blank_image.flatten()
                
                with dpg.texture_registry():
                    dpg.add_raw_texture(width=self.display_width, height=self.display_height,
                                      default_value=self.raw_texture_data, format=dpg.mvFormat_Float_rgba,
                                      tag="raw_texture")
                
                dpg.add_image("raw_texture", width=self.display_width, height=self.display_height)
            
            dpg.add_separator()
            
            # Processed Frames Container
            with dpg.group(tag="processed_frames_container"):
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
            # Clear history
            clear_all_history()
            
            # Reset FPS counter
            self.fps_counter = 0
            self.fps_last_time = time.time()
            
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
    
    def build_processed_panes(self):
        """Build the processed frames panes UI section."""
        with dpg.collapsing_header(label="Processed Frames", default_open=True, 
                                  parent="processed_frames_container"):
            if len(self.processors) == 0:
                dpg.add_text("No processors loaded. Add .py files to the processors/ folder and click 'Refresh Processors'!", 
                           color=(255, 200, 0))
            else:
                # Create textures for each processor
                self.processed_texture_data = []
                
                with dpg.texture_registry():
                    for idx, proc in enumerate(self.processors):
                        blank_image = np.zeros((self.display_height, self.display_width, 4), dtype=np.float32)
                        texture_data = blank_image.flatten()
                        self.processed_texture_data.append(texture_data)
                        
                        dpg.add_raw_texture(width=self.display_width, height=self.display_height,
                                          default_value=texture_data, format=dpg.mvFormat_Float_rgba,
                                          tag=f"proc{idx}_texture")
                
                # Create a pane for each processor
                for idx, proc in enumerate(self.processors):
                    with dpg.collapsing_header(label=f"Pane {idx+1}: {proc.name}", default_open=(idx == 0)):
                        if proc.description:
                            dpg.add_text(f"Description: {proc.description}", color=(150, 150, 255))
                        
                        dpg.add_image(f"proc{idx}_texture", width=self.display_width, 
                                    height=self.display_height)
            
            # Placeholder panes if we have less than 3 processors
            remaining_panes = max(0, 3 - len(self.processors))
            for i in range(remaining_panes):
                pane_num = len(self.processors) + i + 1
                with dpg.collapsing_header(label=f"Pane {pane_num}: (Empty)", default_open=False):
                    dpg.add_text("Add a processor to enable this pane!", color=(128, 128, 128))
                    dpg.add_text("Create a .py file in backend/camera/processors/ with a @register_processor decorated function.")
    
    def on_refresh_processors(self):
        """Refresh/reload all processors from the processors directory."""
        from camera.processor import clear_processors, discover_processors, get_processors
        
        print("Refreshing processors...")
        
        # Clear existing processors
        clear_processors()
        
        # Rediscover processors
        discover_processors()
        
        # Update processor list
        self.processors = get_processors()
        
        # Rebuild the UI section
        children = dpg.get_item_children("processed_frames_container", slot=1)
        if children:
            for child in children:
                dpg.delete_item(child)
        
        # Rebuild the panes
        self.build_processed_panes()
        
        print(f"Loaded {len(self.processors)} processor(s)")
    
    def frame_to_texture(self, frame: np.ndarray) -> np.ndarray:
        """
        Convert BGR frame to RGBA texture data for DearPyGUI.
        
        Args:
            frame: Input frame (H, W, 3) in BGR format, dtype uint8
            
        Returns:
            Flattened RGBA float32 array normalized to [0, 1]
        """
        # Convert BGR to RGB
        rgb_frame = frame[:, :, ::-1].copy()
        
        # Add alpha channel (fully opaque)
        h, w = rgb_frame.shape[:2]
        rgba_frame = np.ones((h, w, 4), dtype=np.uint8) * 255
        rgba_frame[:, :, :3] = rgb_frame
        
        # Convert to float32 and normalize to [0, 1]
        rgba_float = rgba_frame.astype(np.float32) / 255.0
        
        return rgba_float.flatten()
    
    def update_loop(self):
        """Background thread that fetches frames and processes them."""
        while self.running:
            frame = self.client.get_frame(timeout=0.01)
            
            if frame is not None:
                self.current_frame = frame
                self.fps_counter += 1
                
                # Update FPS every second
                current_time = time.time()
                if current_time - self.fps_last_time >= 1.0:
                    self.fps_display = self.fps_counter / (current_time - self.fps_last_time)
                    self.fps_counter = 0
                    self.fps_last_time = current_time
                
                # Process frame through each processor
                self.processed_frames = []
                for proc in self.processors:
                    processed = proc.process(frame)
                    if processed is not None:
                        self.processed_frames.append(processed)
                    else:
                        # Use original frame if processing failed
                        self.processed_frames.append(frame)
    
    def render_loop(self):
        """Main render loop."""
        while dpg.is_dearpygui_running():
            # Update textures if we have frames
            if self.running:
                # Update FPS display
                dpg.set_value("fps_text", f"{self.fps_display:.1f} fps")
                
                # Update raw frame texture
                if self.current_frame is not None:
                    # Always resize to exact display dimensions to ensure size match
                    resized = cv2.resize(self.current_frame, 
                                       (self.display_width, self.display_height),
                                       interpolation=cv2.INTER_LINEAR)
                    texture_data = self.frame_to_texture(resized)
                    dpg.set_value("raw_texture", texture_data)
                
                # Update processed frame textures
                for idx, proc_frame in enumerate(self.processed_frames):
                    if idx < len(self.processors):
                        # Always resize to exact display dimensions to ensure size match
                        resized = cv2.resize(proc_frame, 
                                           (self.display_width, self.display_height),
                                           interpolation=cv2.INTER_LINEAR)
                        texture_data = self.frame_to_texture(resized)
                        dpg.set_value(f"proc{idx}_texture", texture_data)
            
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
    app = CameraVisualizerApp()
    app.run()


if __name__ == "__main__":
    main()

