# Video Analyzer - Portable Application

This is a portable version of the Video Analyzer GUI that can run on Windows, Linux, and macOS.

## Requirements
- Python 3.7 or higher
- Internet connection (for first-time dependency installation)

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

## Troubleshooting
- If you get permission errors on Linux/Mac, run: `chmod +x run_video_analyzer.sh`
- If Python is not found, ensure it's installed and added to your system PATH
- For Windows, you may need to run as Administrator for the first time

Enjoy using Video Analyzer!
