#!/bin/bash

echo "╔═══════════════════════════════════════════════════════════╗"
echo "║         SWIFT Sentinel - Operations Dashboard              ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

if ! command -v python3 &> /dev/null; then
    echo "Error: python3 is not installed"
    exit 1
fi

if ! python3 -c "import streamlit" 2>/dev/null; then
    echo "Installing required dependencies..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "Error: Failed to install dependencies"
        exit 1
    fi
fi

echo "Starting SWIFT Sentinel Dashboard..."
echo ""
echo "The dashboard will open in your browser at:"
echo "  http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python3 -m streamlit run swift_sentinel.py