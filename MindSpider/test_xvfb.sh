#!/bin/bash
if ! command -v xvfb-run &> /dev/null
then
    echo "xvfb-run could not be found"
    sudo apt-get install -y xvfb
fi
