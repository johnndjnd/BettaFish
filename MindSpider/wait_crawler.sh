#!/bin/bash
echo "Waiting for main.py to complete..."
while pgrep -f "python main.py" > /dev/null; do
    sleep 5
done
echo "Crawler finished."
