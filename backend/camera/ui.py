"""Dear PyGui-based UI for real-time camera frame visualization."""

import sys
from pathlib import Path

# Add backend directory to path for proper imports
backend_dir = Path(__file__).parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import argparse
import dearpygui.dearpygui as dpg
import threading
import time
import numpy as np
import cv2
import csv
from typing import Optional
from datetime import datetime

from camera.client import CameraClient
from camera.processor import discover_processors, get_processors, clear_all_history

# Gesture constants
GESTURE_LABELS = ["standing", "jumping_jack", "squat", "lunge", "arms_overhead"]
SAMPLE_DURATION = 4.0  # seconds
COUNTDOWN_DURATION = 3  # seconds before recording/prediction starts


class CameraVisualizerApp:
    """Main application class for camera frame visualization."""

    def __init__(self, light_mode: bool = False):
        self.client = CameraClient(buffer_size=10)  # Small buffer for low latency
        self.running = False
        self.update_thread: Optional[threading.Thread] = None

        # Theme mode (set at startup, not changeable at runtime)
        self.light_mode = light_mode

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

        # Theme references
        self.dark_theme = None
        self.light_theme = None

        # Theme-adaptive colors
        self.display_text_color = (30, 30, 30) if self.light_mode else (255, 255, 100)

        # Gesture recording state
        self.recording_state = "idle"  # idle, countdown, recording
        self.recording_start_time = 0
        self.countdown_start_time = 0
        self.recorded_keypoints = []
        self.recorded_frames = []
        self.recording_timestamps = []

        # Gesture prediction state
        self.predict_state = "idle"  # idle, countdown, recording
        self.predict_start_time = 0
        self.predict_countdown_start = 0
        self.predict_keypoints = []
        
    def setup_ui(self):
        """Create the Dear PyGui UI."""
        dpg.create_context()
        dpg.create_viewport(title="Camera Visualizer", width=1400, height=900)
        
        # Scale up the global font for better readability
        dpg.set_global_font_scale(1.3)
        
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
                
                # Scrollbar
                dpg.add_theme_color(dpg.mvThemeCol_ScrollbarBg, (240, 240, 240), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrab, (180, 180, 180), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrabHovered, (160, 160, 160), category=dpg.mvThemeCat_Core)
                dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrabActive, (140, 140, 140), category=dpg.mvThemeCat_Core)
            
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

            # Gesture Tools Section (Recording & Prediction side by side)
            with dpg.collapsing_header(label="Gesture Tools", default_open=False):
                with dpg.group(horizontal=True):
                    # Left: Recording
                    with dpg.child_window(width=350, height=180):
                        dpg.add_text("Data Recording", color=(150, 200, 255))
                        with dpg.group(horizontal=True):
                            dpg.add_text("Gesture:")
                            dpg.add_combo(GESTURE_LABELS, default_value=GESTURE_LABELS[0],
                                          tag="gesture_label", width=120)
                        with dpg.group(horizontal=True):
                            dpg.add_text("Output:")
                            dpg.add_input_text(tag="gesture_output_dir",
                                               default_value="./gesture_data", width=180)
                        dpg.add_button(label="Start Recording", tag="btn_record",
                                       callback=self.on_start_recording)
                        dpg.add_progress_bar(tag="recording_progress", default_value=0.0, width=300)
                        dpg.add_text("Ready to record", tag="recording_status")

                    # Right: Prediction
                    with dpg.child_window(width=350, height=180):
                        dpg.add_text("Prediction", color=(150, 255, 150))
                        with dpg.group(horizontal=True):
                            dpg.add_text("Model:")
                            dpg.add_input_text(tag="model_path", default_value="./gesture_model.joblib", width=200)
                        dpg.add_button(label="Predict Gesture", tag="btn_predict", callback=self.on_start_predict)
                        dpg.add_progress_bar(tag="predict_progress", default_value=0.0, width=300)
                        dpg.add_text("Ready to predict", tag="predict_status")
                        dpg.add_text("", tag="predict_result", color=(0, 255, 0))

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
                        
                        # Display text for processor output values (updated in render loop)
                        dpg.add_text("", tag=f"proc{idx}_display", color=self.display_text_color)
                        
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

        # Delete old textures
        for idx in range(10):  # Delete up to 10 old textures
            try:
                if dpg.does_item_exist(f"proc{idx}_texture"):
                    dpg.delete_item(f"proc{idx}_texture")
            except:
                pass

        # Rebuild the UI section
        children = dpg.get_item_children("processed_frames_container", slot=1)
        if children:
            for child in children:
                dpg.delete_item(child)

        # Rebuild the panes
        self.build_processed_panes()

        print(f"Loaded {len(self.processors)} processor(s)")

    def on_start_recording(self):
        """Start gesture recording with countdown."""
        if not self.running:
            dpg.set_value("recording_status", "Error: Start streaming first!")
            return

        if self.recording_state != "idle":
            return

        self.recording_state = "countdown"
        self.countdown_start_time = time.time()
        self.recorded_keypoints = []
        self.recorded_frames = []
        self.recording_timestamps = []
        dpg.configure_item("btn_record", enabled=False)

    def _get_pose_processor(self):
        """Find a processor that provides keypoints, return (index, processor)."""
        for idx, proc in enumerate(self.processors):
            if proc.keypoints is not None:
                return idx, proc
        return -1, None

    def _save_recording(self):
        """Save recorded data to files."""
        label = dpg.get_value("gesture_label")
        output_dir = Path(dpg.get_value("gesture_output_dir"))
        label_dir = output_dir / label
        label_dir.mkdir(parents=True, exist_ok=True)

        # Find next sample number
        existing = list(label_dir.glob(f"{label}_*_keypoints.csv"))
        sample_num = len(existing) + 1
        base_name = f"{label}_{sample_num:03d}"

        # Save keypoints CSV
        csv_path = label_dir / f"{base_name}_keypoints.csv"
        with open(csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            # Header: frame_idx, timestamp_ms, person_idx, kp0_x, kp0_y, kp0_conf, ...
            header = ['frame_idx', 'timestamp_ms', 'person_idx']
            for i in range(17):
                header.extend([f'kp{i}_x', f'kp{i}_y', f'kp{i}_conf'])
            writer.writerow(header)

            for frame_idx, (timestamp, kpts_list) in enumerate(zip(self.recording_timestamps, self.recorded_keypoints)):
                for person_idx, kpts in enumerate(kpts_list):
                    row = [frame_idx, int(timestamp * 1000), person_idx]
                    for kpt in kpts:
                        row.extend([float(kpt[0]), float(kpt[1]), float(kpt[2])])
                    writer.writerow(row)

        # Save video
        if self.recorded_frames:
            video_path = label_dir / f"{base_name}_video.mp4"
            h, w = self.recorded_frames[0].shape[:2]
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(str(video_path), fourcc, 15, (w, h))
            for frame in self.recorded_frames:
                out.write(frame)
            out.release()

        # Update metadata
        metadata_path = output_dir / "metadata.csv"
        write_header = not metadata_path.exists()
        with open(metadata_path, 'a', newline='') as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(['sample_name', 'label', 'num_frames', 'timestamp'])
            writer.writerow([base_name, label, len(self.recorded_frames),
                             datetime.now().isoformat()])

        return base_name

    def _update_recording_state(self):
        """Update recording state machine (called from render loop)."""
        if self.recording_state == "countdown":
            elapsed = time.time() - self.countdown_start_time
            remaining = COUNTDOWN_DURATION - elapsed
            if remaining > 0:
                dpg.set_value("recording_status", f"Get ready... {int(remaining) + 1}")
                dpg.set_value("recording_progress", elapsed / COUNTDOWN_DURATION * 0.1)
            else:
                self.recording_state = "recording"
                self.recording_start_time = time.time()

        elif self.recording_state == "recording":
            elapsed = time.time() - self.recording_start_time
            progress = min(elapsed / SAMPLE_DURATION, 1.0)
            dpg.set_value("recording_status", f"Recording... {elapsed:.1f}s / {SAMPLE_DURATION}s")
            dpg.set_value("recording_progress", 0.1 + progress * 0.9)

            # Collect data from pose processor
            proc_idx, proc = self._get_pose_processor()
            if proc and proc.keypoints:
                self.recorded_keypoints.append(proc.keypoints)
                self.recording_timestamps.append(elapsed)
                # Save processed frame with keypoint overlay
                if proc_idx < len(self.processed_frames):
                    self.recorded_frames.append(self.processed_frames[proc_idx].copy())

            if elapsed >= SAMPLE_DURATION:
                sample_name = self._save_recording()
                dpg.set_value("recording_status", f"Saved: {sample_name}")
                dpg.set_value("recording_progress", 1.0)
                self.recording_state = "idle"
                dpg.configure_item("btn_record", enabled=True)

    def on_start_predict(self):
        """Start gesture prediction with countdown."""
        if not self.running:
            dpg.set_value("predict_status", "Error: Start streaming first!")
            return
        if self.predict_state != "idle":
            return

        self.predict_state = "countdown"
        self.predict_countdown_start = time.time()
        self.predict_keypoints = []
        dpg.set_value("predict_result", "")
        dpg.configure_item("btn_predict", enabled=False)

    def _update_predict_state(self):
        """Update prediction state machine."""
        if self.predict_state == "countdown":
            elapsed = time.time() - self.predict_countdown_start
            remaining = COUNTDOWN_DURATION - elapsed
            if remaining > 0:
                dpg.set_value("predict_status", f"Get ready... {int(remaining) + 1}")
                dpg.set_value("predict_progress", elapsed / COUNTDOWN_DURATION * 0.1)
            else:
                self.predict_state = "recording"
                self.predict_start_time = time.time()

        elif self.predict_state == "recording":
            elapsed = time.time() - self.predict_start_time
            progress = min(elapsed / SAMPLE_DURATION, 1.0)
            dpg.set_value("predict_status", f"Recording... {elapsed:.1f}s / {SAMPLE_DURATION}s")
            dpg.set_value("predict_progress", 0.1 + progress * 0.8)

            # Collect keypoints
            _, proc = self._get_pose_processor()
            if proc and proc.keypoints and len(proc.keypoints) > 0:
                self.predict_keypoints.append(proc.keypoints[0])

            if elapsed >= SAMPLE_DURATION:
                self._run_prediction()

    def _run_prediction(self):
        """Run prediction on collected keypoints."""
        dpg.set_value("predict_status", "Predicting...")
        dpg.set_value("predict_progress", 0.95)

        model_path = Path(dpg.get_value("model_path"))
        if not model_path.exists():
            dpg.set_value("predict_status", f"Model not found: {model_path}")
            dpg.set_value("predict_result", "")
        elif len(self.predict_keypoints) < 10:
            dpg.set_value("predict_status", "Not enough keypoints detected")
            dpg.set_value("predict_result", "")
        else:
            import joblib
            from camera.processors.gesture_classifier import extract_features
            model = joblib.load(model_path)
            features = np.array(extract_features(self.predict_keypoints)).reshape(1, -1)
            prediction = model.predict(features)[0]
            confidence = max(model.predict_proba(features)[0]) if hasattr(model, 'predict_proba') else 1.0
            dpg.set_value("predict_status", "Done!")
            dpg.set_value("predict_result", f"Prediction: {prediction} ({confidence:.0%})")

        dpg.set_value("predict_progress", 1.0)
        self.predict_state = "idle"
        dpg.configure_item("btn_predict", enabled=True)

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
            # Update state machines
            if self.recording_state != "idle":
                self._update_recording_state()
            if self.predict_state != "idle":
                self._update_predict_state()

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
                        
                        # Update display values from processor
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
    parser = argparse.ArgumentParser(description="Camera Visualizer")
    parser.add_argument("--light", action="store_true", 
                        help="Start in light mode (better for projectors/presentations)")
    args = parser.parse_args()
    
    app = CameraVisualizerApp(light_mode=args.light)
    app.run()


if __name__ == "__main__":
    main()

