
import os
import cv2
import numpy as np
import matplotlib.pyplot as plt
from collections import deque
import csv
from datetime import datetime

def create_test_video(filename="test_video.mp4"):
    """
    Generates a sample grayscale MP4 video with a black shape that
    moves and pulsates (changes size). This is used if the specified
    video file doesn't exist.
    """
    if os.path.exists(filename):
        print(f"Test video '{filename}' already exists. Skipping creation.")
        return

    print(f"Creating a sample video named '{filename}'...")
    width, height = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(filename, fourcc, 20.0, (width, height), isColor=False)

    if not out.isOpened():
        print("Error: Could not open video writer. Check if 'mp4v' codec is supported.")
        return

    for i in range(100):
        frame = np.ones((height, width), dtype=np.uint8) * 255
        center_x = int(width / 2 + 100 * np.cos(i * 2 * np.pi / 50))
        center_y = int(height / 2 + 100 * np.sin(i * 2 * np.pi / 50))
        
        pulsation = 20 * np.sin(i * 2 * np.pi / 25)
        radius = int(50 + pulsation)
        
        cv2.circle(frame, (center_x, center_y), radius, (0, 0, 0), -1)
        out.write(frame)

    print("Sample video created successfully.")
    out.release()


def analyze_video_margin(video_path, output_video_path="output_video.mp4",
                           threshold_value=180, change_threshold=1, min_segment_length=20,
                           comparison_frame_delay=5, highlight_persistence=5, csv_output_path=None):
    """
    Analyzes a video to find continuous segments of local change in the margin,
    filters them by length, and calculates the total magnitude of the most significant segment.

    Args:
        video_path (str): The path to the input video file.
        output_video_path (str): Path to save the processed output video.
        threshold_value (int): Pixel brightness cutoff (0-255) to isolate the black area.
        change_threshold (float): Minimum distance (in pixels) for a point to be considered part
                                  of a changing segment.
        min_segment_length (int): The minimum physical length (in pixels) for a segment of
                                  change to be considered significant.
        comparison_frame_delay (int): The number of frames to look back for comparison.
                                      Compares the current frame to the one `N` frames ago.
        highlight_persistence (int): The number of frames a highlight line should remain visible.
        csv_output_path (str): Path to save the analysis results as CSV. If None, auto-generates.

    Returns:
        str: Path to the generated CSV file
    """
    if not os.path.exists(video_path):
        print(f"Video file not found at '{video_path}'.")
        create_test_video(video_path)
        if not os.path.exists(video_path):
            print("Failed to create the test video. Exiting.")
            return

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Error: Could not open video file: {video_path}")
        return

    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_video_path, fourcc, fps, (frame_width, frame_height))

    contour_history = deque(maxlen=comparison_frame_delay)
    segment_magnitudes = []
    frame_count = 0

    # Buffer frames to allow retroactive highlighting
    frame_buffer = deque(maxlen=comparison_frame_delay + highlight_persistence)
    highlight_info = {}  # Store which frames should be highlighted

    # Prepare CSV output
    if csv_output_path is None:
        video_name = os.path.splitext(os.path.basename(video_path))[0]
        csv_output_path = f"{video_name}_analysis_results.csv"

    # CSV data collection
    csv_data = []
    analysis_metadata = {
        'video_path': video_path,
        'output_video_path': output_video_path,
        'threshold_value': threshold_value,
        'change_threshold': change_threshold,
        'min_segment_length': min_segment_length,
        'comparison_frame_delay': comparison_frame_delay,
        'highlight_persistence': highlight_persistence,
        'analysis_timestamp': datetime.now().isoformat(),
        'frame_width': frame_width,
        'frame_height': frame_height,
        'fps': fps
    }

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame

        # --- Step 1: Isolate the black region ---
        blurred_frame = cv2.GaussianBlur(gray_frame, (5, 5), 0)
        _, thresh = cv2.threshold(blurred_frame, threshold_value, 255, cv2.THRESH_BINARY_INV)

        # --- Step 2: Smooth the shape using Morphological Operations ---
        kernel = np.ones((5, 5), np.uint8)
        opened_thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel, iterations=2)
        smoothed_thresh = cv2.morphologyEx(opened_thresh, cv2.MORPH_CLOSE, kernel, iterations=2)

        # --- Step 3: Find the contour of the smoothed shape ---
        contours, _ = cv2.findContours(smoothed_thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Store frame with basic contour info for buffering
        frame_info = {
            'frame': frame.copy(),
            'frame_number': frame_count,
            'contour': None,
            'processed': False
        }

        if contours:
            current_contour = max(contours, key=cv2.contourArea)
            frame_info['contour'] = current_contour

            # --- Step 4: Find and Measure Change (only if history buffer is full) ---
            if len(contour_history) == comparison_frame_delay:
                previous_contour = contour_history[0]
                comparison_frame_number = frame_count - comparison_frame_delay

                all_displacements = [abs(cv2.pointPolygonTest(previous_contour, (float(pt[0][0]), float(pt[0][1])), True)) for pt in current_contour]

                segments = []
                current_segment = []
                current_sum = 0
                for i, dist in enumerate(all_displacements):
                    if dist > change_threshold:
                        current_segment.append(current_contour[i])
                        current_sum += dist
                    else:
                        if current_segment:
                            segments.append({'points': current_segment, 'sum': current_sum})
                            current_segment = []
                            current_sum = 0
                if current_segment:
                    segments.append({'points': current_segment, 'sum': current_sum})

                valid_segments = []
                for segment in segments:
                    segment_points = np.array(segment['points'])
                    if len(segment_points) > 1:
                        length = cv2.arcLength(segment_points, False)
                        if length > min_segment_length:
                            segment['length'] = length
                            valid_segments.append(segment)

                display_magnitude = 0
                segment_length = 0
                num_segments = len(valid_segments)

                if valid_segments:
                    largest_segment = max(valid_segments, key=lambda s: s['sum'])
                    segment_magnitude = largest_segment['sum']
                    segment_length = largest_segment['length']
                    segment_magnitudes.append(segment_magnitude)
                    display_magnitude = segment_magnitude
                    print(f"Frame {frame_count} (vs Frame {comparison_frame_number}): Largest segment change sum = {segment_magnitude:.2f}, Length = {segment_length:.2f}px")

                    # Mark the comparison frame (earlier frame) for highlighting
                    for persistence_offset in range(highlight_persistence + 1):
                        highlight_frame_num = comparison_frame_number + persistence_offset
                        if highlight_frame_num not in highlight_info:
                            highlight_info[highlight_frame_num] = []
                        highlight_info[highlight_frame_num].append({
                            'points': np.array(largest_segment['points']),
                            'detected_at': frame_count
                        })
                else:
                    segment_magnitudes.append(0)

                # Collect data for CSV
                csv_row = {
                    'frame_number': frame_count,
                    'comparison_frame': comparison_frame_number,
                    'timestamp_seconds': frame_count / fps,
                    'change_magnitude': display_magnitude,
                    'segment_length_pixels': segment_length,
                    'num_valid_segments': num_segments,
                    'contour_area': cv2.contourArea(current_contour),
                    'contour_perimeter': cv2.arcLength(current_contour, True)
                }
                csv_data.append(csv_row)

            contour_history.append(current_contour)

        # Add current frame to buffer
        frame_buffer.append(frame_info)

        # Process and write buffered frames that are ready
        while frame_buffer and not frame_buffer[0]['processed']:
            buffered_frame_info = frame_buffer[0]
            buffered_frame = buffered_frame_info['frame'].copy()
            buffered_frame_number = buffered_frame_info['frame_number']

            # Can we process this frame? (need to wait for potential future detections)
            frames_ahead_needed = comparison_frame_delay
            if frame_count - buffered_frame_number >= frames_ahead_needed:
                # Draw contour if exists
                if buffered_frame_info['contour'] is not None:
                    cv2.drawContours(buffered_frame, [buffered_frame_info['contour']], -1, (0, 255, 0), 2)

                # Apply highlights if this frame should be highlighted
                if buffered_frame_number in highlight_info:
                    for highlight in highlight_info[buffered_frame_number]:
                        cv2.polylines(buffered_frame, [highlight['points']], isClosed=False, color=(255, 0, 255), thickness=4)

                # Add magnitude text for frames where detection occurred
                detection_frame = buffered_frame_number + comparison_frame_delay
                if detection_frame <= frame_count:
                    # Find the magnitude for this detection
                    csv_index = detection_frame - comparison_frame_delay - 1
                    if 0 <= csv_index < len(csv_data):
                        magnitude = csv_data[csv_index]['change_magnitude']
                        magnitude_text = f"Change Magnitude: {magnitude:.2f}"
                        cv2.putText(buffered_frame, magnitude_text, (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2, cv2.LINE_AA)

                # Write the processed frame
                out.write(buffered_frame)
                buffered_frame_info['processed'] = True
                frame_buffer.popleft()
            else:
                break

    # Process remaining frames in buffer
    while frame_buffer:
        buffered_frame_info = frame_buffer.popleft()
        buffered_frame = buffered_frame_info['frame'].copy()
        buffered_frame_number = buffered_frame_info['frame_number']

        # Draw contour if exists
        if buffered_frame_info['contour'] is not None:
            cv2.drawContours(buffered_frame, [buffered_frame_info['contour']], -1, (0, 255, 0), 2)

        # Apply highlights if this frame should be highlighted
        if buffered_frame_number in highlight_info:
            for highlight in highlight_info[buffered_frame_number]:
                cv2.polylines(buffered_frame, [highlight['points']], isClosed=False, color=(255, 0, 255), thickness=4)

        out.write(buffered_frame)

    cap.release()
    out.release()
    print(f"\nProcessing complete. Output video saved to: {output_video_path}")

    # --- Step 6: Save CSV Results ---
    if csv_data:
        with open(csv_output_path, 'w', newline='', encoding='utf-8') as csvfile:
            # Write metadata as comments
            csvfile.write("# Video Analysis Results\n")
            for key, value in analysis_metadata.items():
                csvfile.write(f"# {key}: {value}\n")
            csvfile.write("#\n")

            # Write CSV data
            fieldnames = ['frame_number', 'comparison_frame', 'timestamp_seconds',
                         'change_magnitude', 'segment_length_pixels', 'num_valid_segments',
                         'contour_area', 'contour_perimeter']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv_data)

        print(f"Analysis data saved to: {csv_output_path}")

        # Calculate and save summary statistics
        if segment_magnitudes:
            total_frames_analyzed = len(csv_data)
            frames_with_change = sum(1 for row in csv_data if row['change_magnitude'] > 0)
            avg_magnitude = np.mean([row['change_magnitude'] for row in csv_data])
            max_magnitude = max([row['change_magnitude'] for row in csv_data])

            summary_path = csv_output_path.replace('.csv', '_summary.txt')
            with open(summary_path, 'w') as f:
                f.write(f"Video Analysis Summary\n")
                f.write(f"{'='*50}\n")
                f.write(f"Video: {video_path}\n")
                f.write(f"Analysis Date: {analysis_metadata['analysis_timestamp']}\n")
                f.write(f"Total Frames Analyzed: {total_frames_analyzed}\n")
                f.write(f"Frames with Detected Change: {frames_with_change}\n")
                f.write(f"Change Detection Rate: {frames_with_change/total_frames_analyzed*100:.1f}%\n")
                f.write(f"Average Change Magnitude: {avg_magnitude:.2f}\n")
                f.write(f"Maximum Change Magnitude: {max_magnitude:.2f}\n")
                f.write(f"Parameters Used:\n")
                for key, value in analysis_metadata.items():
                    if key.endswith('_threshold') or key.endswith('_value') or key.endswith('_length') or key.endswith('_delay'):
                        f.write(f"  {key}: {value}\n")

            print(f"Summary report saved to: {summary_path}")
    else:
        print("No data to save to CSV.")

    # --- Step 7: Plot the results ---
    if segment_magnitudes:
        plt.figure(figsize=(12, 6))
        start_frame = comparison_frame_delay + 1
        end_frame = len(segment_magnitudes) + comparison_frame_delay
        frame_numbers = range(start_frame, end_frame + 1)
        plt.plot(frame_numbers, segment_magnitudes, marker='.', linestyle='-')
        plt.title('Total Magnitude of Largest Local Change Segment Over Time')
        plt.xlabel('Frame Number')
        plt.ylabel('Sum of Displacements in Segment (pixels)')
        plt.grid(True)
        plt.show()
    else:
        print("No change was detected or no black areas were found.")

    return csv_output_path


def batch_analyze_videos(video_list, output_dir="batch_output", **analysis_params):
    """
    Analyze multiple videos in batch with the same parameters.

    Args:
        video_list (list): List of video file paths to analyze
        output_dir (str): Directory to save all outputs
        **analysis_params: Parameters to pass to analyze_video_margin

    Returns:
        list: List of CSV output paths for all processed videos
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    results = []
    failed_videos = []

    print(f"Starting batch analysis of {len(video_list)} videos...")
    print(f"Output directory: {output_dir}")
    print("="*60)

    for i, video_path in enumerate(video_list, 1):
        print(f"\nProcessing video {i}/{len(video_list)}: {os.path.basename(video_path)}")

        try:
            # Generate output paths
            video_name = os.path.splitext(os.path.basename(video_path))[0]
            output_video_path = os.path.join(output_dir, f"{video_name}_processed.mp4")
            csv_output_path = os.path.join(output_dir, f"{video_name}_results.csv")

            # Run analysis
            result_csv = analyze_video_margin(
                video_path=video_path,
                output_video_path=output_video_path,
                csv_output_path=csv_output_path,
                **analysis_params
            )

            results.append({
                'video_path': video_path,
                'output_video': output_video_path,
                'csv_file': result_csv,
                'status': 'success'
            })

        except Exception as e:
            error_msg = f"Failed to process {video_path}: {str(e)}"
            print(f"ERROR: {error_msg}")
            failed_videos.append({'video_path': video_path, 'error': error_msg})
            results.append({
                'video_path': video_path,
                'output_video': None,
                'csv_file': None,
                'status': 'failed',
                'error': error_msg
            })

    # Create batch summary report
    summary_path = os.path.join(output_dir, "batch_analysis_summary.txt")
    with open(summary_path, 'w') as f:
        f.write(f"Batch Video Analysis Summary\n")
        f.write(f"{'='*60}\n")
        f.write(f"Analysis Date: {datetime.now().isoformat()}\n")
        f.write(f"Total Videos: {len(video_list)}\n")
        f.write(f"Successfully Processed: {len(video_list) - len(failed_videos)}\n")
        f.write(f"Failed: {len(failed_videos)}\n")
        f.write(f"Success Rate: {(len(video_list) - len(failed_videos))/len(video_list)*100:.1f}%\n\n")

        f.write(f"Analysis Parameters:\n")
        for key, value in analysis_params.items():
            f.write(f"  {key}: {value}\n")
        f.write(f"\n")

        f.write(f"Processed Videos:\n")
        f.write(f"{'-'*40}\n")
        for result in results:
            status = "✓" if result['status'] == 'success' else "✗"
            f.write(f"{status} {os.path.basename(result['video_path'])}\n")
            if result['status'] == 'failed':
                f.write(f"   Error: {result['error']}\n")

        if failed_videos:
            f.write(f"\nFailed Videos:\n")
            f.write(f"{'-'*40}\n")
            for failed in failed_videos:
                f.write(f"• {os.path.basename(failed['video_path'])}: {failed['error']}\n")

    print(f"\n{'='*60}")
    print(f"Batch processing complete!")
    print(f"Successfully processed: {len(video_list) - len(failed_videos)}/{len(video_list)} videos")
    print(f"Summary report: {summary_path}")

    return results

