#!/bin/bash
conda activate bitafish 2>/dev/null || source /home/zfyi/ Miniconda3/etc/profile.d/conda.sh 2>/dev/null || true
/home/zfyi/miniconda3/envs/bitafish/bin/python app.py > app_run.log 2>&1 &
echo "App restarted in background."
