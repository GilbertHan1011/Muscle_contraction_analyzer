# Muscle contraction analyzer

This software enable detect contraction from neuromuscle organoid video.

## Requirements
- Python 3.7 or higher
- Internet connection (for first-time dependency installation)

## Usage
![interface](img/image.png)

This software enable detect contraction from neuromuscle organoid video.

Parameter: 

Threshold value : This value sets the grayscale intensity (0-255) used to distinguish the neuromuscular tissue from its background. It defines the boundary for contraction analysis.

Change threshold: This defines the smallest movement amplitude that will be registered as a contraction. It helps filter out minor jitters and background noise, ensuring only significant movements are detected.

Min segment length : This specifies the minimum length of a contiguous edge segment that must move in unison to be identified as a valid contraction. This setting prevents small, isolated movements from being incorrectly flagged.

Comparison frame delay: This sets the number of frames between the current frame and the reference frame used for movement analysis. For example, a delay of 5 means the current frame is compared to the frame that occurred 5 frames prior to detect displacement.

Highlight persistence : This controls the duration (e.g., in milliseconds or frames) that the visual highlight for a detected contraction remains on-screen after the movement has concluded.

## How to Run

### Windows:
1. Double-click `run_video_analyzer.bat`
2. If you don't have Python installed, download it from: https://www.python.org/downloads/
3. Make sure to check "Add Python to PATH" during installation

### Linux/Mac:
1. Open terminal in this folder
2. Run: `./run_video_analyzer.sh`
3. Or run: `chmod +x run_video_analyzer.sh && ./run_video_analyzer.sh`

### Manual Run (any platform):
1. Install dependencies: `pip install -r requirements.txt`
2. Run: `python video_analyzer_gui.py`

## Features
- Cross-platform video margin analysis
- Adjustable analysis parameters
- GUI interface with real-time feedback
- Test video generation
- File selection dialogs


