#!/bin/bash
echo "Video Analyzer GUI - Starting..."
echo

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    if ! command -v python &> /dev/null; then
        echo "ERROR: Python is not installed"
        echo "Please install Python 3.7+"
        exit 1
    else
        PYTHON_CMD="python"
    fi
else
    PYTHON_CMD="python3"
fi

# Check Python version
$PYTHON_CMD -c "import sys; assert sys.version_info >= (3, 7)" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "ERROR: Python 3.7+ is required"
    exit 1
fi

# Install dependencies
echo "Installing/checking dependencies..."
$PYTHON_CMD -m pip install -r requirements.txt --quiet

# Start the application
echo "Starting Video Analyzer GUI..."
$PYTHON_CMD video_analyzer_gui.py
