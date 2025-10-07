#!/usr/bin/env python3
"""
Video Analyzer GUI - Cross-platform video margin analysis tool with batch processing
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import sys
import threading
import queue
from pathlib import Path

# Import the core functionality
sys.path.append(str(Path(__file__).parent / "script"))
from example import analyze_video_margin, create_test_video, batch_analyze_videos

class VideoAnalyzerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Video Margin Analyzer")
        self.root.geometry("800x700")

        # Processing state
        self.processing = False
        self.log_queue = queue.Queue()
        self.video_list = []  # List to store multiple videos
        self.batch_mode = False

        # Create main interface
        self.create_widgets()

        # Start log monitoring
        self.monitor_logs()

    def create_widgets(self):
        # Main container with padding
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # File selection section
        file_frame = ttk.LabelFrame(main_frame, text="File Selection", padding="5")
        file_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        file_frame.columnconfigure(1, weight=1)

        # Mode selection
        mode_frame = ttk.Frame(file_frame)
        mode_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 5))

        self.mode_var = tk.StringVar(value="single")
        ttk.Radiobutton(mode_frame, text="Single Video", variable=self.mode_var, value="single",
                       command=self.on_mode_change).pack(side=tk.LEFT, padx=(0, 20))
        ttk.Radiobutton(mode_frame, text="Batch Processing", variable=self.mode_var, value="batch",
                       command=self.on_mode_change).pack(side=tk.LEFT)

        # Input video(s)
        self.input_label = ttk.Label(file_frame, text="Input Video:")
        self.input_label.grid(row=1, column=0, sticky=tk.W, padx=(0, 5))

        self.input_var = tk.StringVar()
        self.input_entry = ttk.Entry(file_frame, textvariable=self.input_var)
        self.input_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(0, 5))

        self.browse_input_btn = ttk.Button(file_frame, text="Browse", command=self.browse_input)
        self.browse_input_btn.grid(row=1, column=2)

        # Video list display (for batch mode)
        self.video_list_frame = ttk.Frame(file_frame)
        self.video_list_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(5, 0))
        self.video_list_frame.columnconfigure(0, weight=1)

        self.video_listbox = tk.Listbox(self.video_list_frame, height=4)
        self.video_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E))

        video_list_scroll = ttk.Scrollbar(self.video_list_frame, orient=tk.VERTICAL, command=self.video_listbox.yview)
        video_list_scroll.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.video_listbox.configure(yscrollcommand=video_list_scroll.set)

        video_list_buttons = ttk.Frame(self.video_list_frame)
        video_list_buttons.grid(row=1, column=0, pady=(5, 0))
        ttk.Button(video_list_buttons, text="Remove Selected", command=self.remove_selected_video).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(video_list_buttons, text="Clear All", command=self.clear_video_list).pack(side=tk.LEFT)

        # Output directory/file
        self.output_label = ttk.Label(file_frame, text="Output Video:")
        self.output_label.grid(row=3, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))

        self.output_var = tk.StringVar(value="output_video.mp4")
        self.output_entry = ttk.Entry(file_frame, textvariable=self.output_var)
        self.output_entry.grid(row=3, column=1, sticky=(tk.W, tk.E), padx=(0, 5), pady=(5, 0))

        self.browse_output_btn = ttk.Button(file_frame, text="Browse", command=self.browse_output)
        self.browse_output_btn.grid(row=3, column=2, pady=(5, 0))

        # Initially hide batch mode widgets
        self.on_mode_change()

        # Parameters section
        params_frame = ttk.LabelFrame(main_frame, text="Analysis Parameters", padding="5")
        params_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        params_frame.columnconfigure(1, weight=1)

        # Threshold value
        ttk.Label(params_frame, text="Threshold Value (0-255):").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.threshold_var = tk.StringVar(value="180")
        threshold_frame = ttk.Frame(params_frame)
        threshold_frame.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 5))
        threshold_frame.columnconfigure(0, weight=1)

        ttk.Entry(threshold_frame, textvariable=self.threshold_var, width=10).grid(row=0, column=0, sticky=tk.W)
        ttk.Scale(threshold_frame, from_=0, to=255, orient=tk.HORIZONTAL,
                 variable=self.threshold_var, length=200).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0))

        # Change threshold
        ttk.Label(params_frame, text="Change Threshold (pixels):").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        self.change_threshold_var = tk.StringVar(value="1")
        change_frame = ttk.Frame(params_frame)
        change_frame.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(0, 5), pady=(5, 0))
        change_frame.columnconfigure(0, weight=1)

        ttk.Entry(change_frame, textvariable=self.change_threshold_var, width=10).grid(row=0, column=0, sticky=tk.W)
        ttk.Scale(change_frame, from_=0.1, to=10, orient=tk.HORIZONTAL,
                 variable=self.change_threshold_var, length=200).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0))

        # Minimum segment length
        ttk.Label(params_frame, text="Min Segment Length (pixels):").grid(row=2, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        self.min_segment_var = tk.StringVar(value="20")
        segment_frame = ttk.Frame(params_frame)
        segment_frame.grid(row=2, column=1, sticky=(tk.W, tk.E), padx=(0, 5), pady=(5, 0))
        segment_frame.columnconfigure(0, weight=1)

        ttk.Entry(segment_frame, textvariable=self.min_segment_var, width=10).grid(row=0, column=0, sticky=tk.W)
        ttk.Scale(segment_frame, from_=1, to=100, orient=tk.HORIZONTAL,
                 variable=self.min_segment_var, length=200).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0))

        # Comparison frame delay
        ttk.Label(params_frame, text="Comparison Frame Delay:").grid(row=3, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        self.frame_delay_var = tk.StringVar(value="5")
        delay_frame = ttk.Frame(params_frame)
        delay_frame.grid(row=3, column=1, sticky=(tk.W, tk.E), padx=(0, 5), pady=(5, 0))
        delay_frame.columnconfigure(0, weight=1)

        ttk.Entry(delay_frame, textvariable=self.frame_delay_var, width=10).grid(row=0, column=0, sticky=tk.W)
        ttk.Scale(delay_frame, from_=1, to=20, orient=tk.HORIZONTAL,
                 variable=self.frame_delay_var, length=200).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0))

        # Highlight persistence
        ttk.Label(params_frame, text="Highlight Persistence (frames):").grid(row=4, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        self.persistence_var = tk.StringVar(value="5")
        persistence_frame = ttk.Frame(params_frame)
        persistence_frame.grid(row=4, column=1, sticky=(tk.W, tk.E), padx=(0, 5), pady=(5, 0))
        persistence_frame.columnconfigure(0, weight=1)

        ttk.Entry(persistence_frame, textvariable=self.persistence_var, width=10).grid(row=0, column=0, sticky=tk.W)
        ttk.Scale(persistence_frame, from_=1, to=20, orient=tk.HORIZONTAL,
                 variable=self.persistence_var, length=200).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0))

        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, columnspan=2, pady=(0, 10))

        self.analyze_button = ttk.Button(button_frame, text="Analyze Video", command=self.start_analysis)
        self.analyze_button.pack(side=tk.LEFT, padx=(0, 10))

        ttk.Button(button_frame, text="Create Test Video", command=self.create_test_video).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Reset Parameters", command=self.reset_parameters).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Exit", command=self.root.quit).pack(side=tk.LEFT)

        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))

        # Log output
        log_frame = ttk.LabelFrame(main_frame, text="Output Log", padding="5")
        log_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, width=80)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Clear log button
        ttk.Button(log_frame, text="Clear Log", command=self.clear_log).grid(row=1, column=0, pady=(5, 0))

    def browse_input(self):
        if self.mode_var.get() == "single":
            filename = filedialog.askopenfilename(
                title="Select Input Video",
                filetypes=[("Video files", "*.mp4 *.avi *.mov *.mkv"), ("All files", "*.*")]
            )
            if filename:
                self.input_var.set(filename)
        else:  # batch mode
            filenames = filedialog.askopenfilenames(
                title="Select Input Videos",
                filetypes=[("Video files", "*.mp4 *.avi *.mov *.mkv"), ("All files", "*.*")]
            )
            if filenames:
                for filename in filenames:
                    if filename not in self.video_list:
                        self.video_list.append(filename)
                self.update_video_listbox()

    def browse_output(self):
        if self.mode_var.get() == "single":
            filename = filedialog.asksaveasfilename(
                title="Save Output Video As",
                defaultextension=".mp4",
                filetypes=[("MP4 files", "*.mp4"), ("AVI files", "*.avi"), ("All files", "*.*")]
            )
            if filename:
                self.output_var.set(filename)
        else:  # batch mode
            directory = filedialog.askdirectory(title="Select Output Directory")
            if directory:
                self.output_var.set(directory)

    def on_mode_change(self):
        """Handle switching between single and batch mode"""
        mode = self.mode_var.get()
        if mode == "single":
            self.input_label.config(text="Input Video:")
            self.output_label.config(text="Output Video:")
            self.output_var.set("output_video.mp4")
            self.video_list_frame.grid_remove()
            self.batch_mode = False
        else:  # batch mode
            self.input_label.config(text="Add Videos:")
            self.output_label.config(text="Output Directory:")
            self.output_var.set("batch_output")
            self.video_list_frame.grid()
            self.batch_mode = True

    def update_video_listbox(self):
        """Update the video list display"""
        self.video_listbox.delete(0, tk.END)
        for video in self.video_list:
            self.video_listbox.insert(tk.END, os.path.basename(video))

    def remove_selected_video(self):
        """Remove selected video from batch list"""
        selection = self.video_listbox.curselection()
        if selection:
            index = selection[0]
            del self.video_list[index]
            self.update_video_listbox()

    def clear_video_list(self):
        """Clear all videos from batch list"""
        self.video_list.clear()
        self.update_video_listbox()

    def reset_parameters(self):
        self.threshold_var.set("180")
        self.change_threshold_var.set("1")
        self.min_segment_var.set("20")
        self.frame_delay_var.set("5")
        self.persistence_var.set("5")
        self.log("Parameters reset to default values")

    def create_test_video(self):
        filename = filedialog.asksaveasfilename(
            title="Create Test Video",
            defaultextension=".mp4",
            filetypes=[("MP4 files", "*.mp4"), ("All files", "*.*")]
        )
        if filename:
            try:
                create_test_video(filename)
                self.log(f"Test video created: {filename}")
                if not self.input_var.get():
                    self.input_var.set(filename)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create test video: {str(e)}")
                self.log(f"Error creating test video: {str(e)}")

    def validate_parameters(self):
        try:
            threshold = int(float(self.threshold_var.get()))
            change_threshold = float(self.change_threshold_var.get())
            min_segment = int(float(self.min_segment_var.get()))
            frame_delay = int(float(self.frame_delay_var.get()))
            persistence = int(float(self.persistence_var.get()))

            if not (0 <= threshold <= 255):
                raise ValueError("Threshold must be between 0 and 255")
            if change_threshold <= 0:
                raise ValueError("Change threshold must be positive")
            if min_segment <= 0:
                raise ValueError("Minimum segment length must be positive")
            if frame_delay <= 0:
                raise ValueError("Frame delay must be positive")
            if persistence <= 0:
                raise ValueError("Highlight persistence must be positive")

            return threshold, change_threshold, min_segment, frame_delay, persistence
        except ValueError as e:
            raise ValueError(f"Invalid parameter: {str(e)}")

    def start_analysis(self):
        if self.processing:
            messagebox.showwarning("Warning", "Analysis is already in progress")
            return

        # Validate inputs based on mode
        if self.batch_mode:
            if not self.video_list:
                messagebox.showerror("Error", "Please add videos to the batch list")
                return
            if not self.output_var.get():
                messagebox.showerror("Error", "Please specify an output directory")
                return
        else:
            if not self.input_var.get():
                messagebox.showerror("Error", "Please select an input video file")
                return
            if not self.output_var.get():
                messagebox.showerror("Error", "Please specify an output video file")
                return

        try:
            params = self.validate_parameters()
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return

        # Start analysis in separate thread
        self.processing = True
        self.analyze_button.config(state='disabled')
        self.progress.start()

        if self.batch_mode:
            thread = threading.Thread(target=self.run_batch_analysis, args=params, daemon=True)
        else:
            thread = threading.Thread(target=self.run_single_analysis, args=params, daemon=True)
        thread.start()

    def run_single_analysis(self, threshold, change_threshold, min_segment, frame_delay, persistence):
        try:
            self.log("Starting video analysis...")
            self.log(f"Parameters: threshold={threshold}, change_threshold={change_threshold}, "
                    f"min_segment={min_segment}, frame_delay={frame_delay}, persistence={persistence}")

            # Redirect print statements to our log
            import io
            import contextlib

            log_capture = io.StringIO()
            with contextlib.redirect_stdout(log_capture):
                csv_path = analyze_video_margin(
                    video_path=self.input_var.get(),
                    output_video_path=self.output_var.get(),
                    threshold_value=threshold,
                    change_threshold=change_threshold,
                    min_segment_length=min_segment,
                    comparison_frame_delay=frame_delay,
                    highlight_persistence=persistence
                )

            # Get captured output
            output = log_capture.getvalue()
            if output:
                self.log_queue.put(output)

            self.log_queue.put("Analysis completed successfully!")
            self.log_queue.put(f"CSV results saved to: {csv_path}")

        except Exception as e:
            self.log_queue.put(f"Error during analysis: {str(e)}")
        finally:
            self.log_queue.put("ANALYSIS_FINISHED")

    def run_batch_analysis(self, threshold, change_threshold, min_segment, frame_delay, persistence):
        try:
            self.log("Starting batch video analysis...")
            self.log(f"Processing {len(self.video_list)} videos")
            self.log(f"Parameters: threshold={threshold}, change_threshold={change_threshold}, "
                    f"min_segment={min_segment}, frame_delay={frame_delay}, persistence={persistence}")

            # Redirect print statements to our log
            import io
            import contextlib

            log_capture = io.StringIO()
            with contextlib.redirect_stdout(log_capture):
                results = batch_analyze_videos(
                    video_list=self.video_list,
                    output_dir=self.output_var.get(),
                    threshold_value=threshold,
                    change_threshold=change_threshold,
                    min_segment_length=min_segment,
                    comparison_frame_delay=frame_delay,
                    highlight_persistence=persistence
                )

            # Get captured output
            output = log_capture.getvalue()
            if output:
                self.log_queue.put(output)

            # Report batch results
            successful = sum(1 for r in results if r['status'] == 'success')
            failed = len(results) - successful

            self.log_queue.put(f"Batch analysis completed!")
            self.log_queue.put(f"Successfully processed: {successful}/{len(results)} videos")

            if failed > 0:
                self.log_queue.put(f"Failed videos: {failed}")

            # List all generated CSV files
            csv_files = [r['csv_file'] for r in results if r['csv_file']]
            if csv_files:
                self.log_queue.put(f"CSV files generated: {len(csv_files)}")
                for csv_file in csv_files[:5]:  # Show first 5
                    self.log_queue.put(f"  - {os.path.basename(csv_file)}")
                if len(csv_files) > 5:
                    self.log_queue.put(f"  ... and {len(csv_files) - 5} more")

        except Exception as e:
            self.log_queue.put(f"Error during batch analysis: {str(e)}")
        finally:
            self.log_queue.put("ANALYSIS_FINISHED")

    def monitor_logs(self):
        try:
            while True:
                message = self.log_queue.get_nowait()
                if message == "ANALYSIS_FINISHED":
                    self.processing = False
                    self.analyze_button.config(state='normal')
                    self.progress.stop()
                else:
                    self.log(message)
        except queue.Empty:
            pass

        # Schedule next check
        self.root.after(100, self.monitor_logs)

    def log(self, message):
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()

    def clear_log(self):
        self.log_text.delete(1.0, tk.END)

def main():
    root = tk.Tk()
    app = VideoAnalyzerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()