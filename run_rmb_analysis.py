#!/usr/bin/env python3
"""
简单脚本运行人民币升值分析
"""

import subprocess
import time
import os
import sys

def run_analysis():
    print("开始人民币升值对A股影响分析...")
    
    # 激活conda环境
    conda_path = "/home/zfyi/miniconda3/etc/profile.d/conda.sh"
    python_path = "/home/zfyi/miniconda3/envs/bitafish/bin/python"
    
    # 首先启动app.py
    print("启动BettaFish Flask应用...")
    app_process = subprocess.Popen(
        [python_path, "app.py"],
        cwd="/home/zfyi/project/BettaFish",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )
    
    # 等待应用启动
    time.sleep(10)
    
    # 检查应用是否运行
    try:
        import requests
        response = requests.get("http://127.0.0.1:5000/api/status", timeout=5)
        if response.status_code == 200:
            print("Flask应用已启动")
        else:
            print(f"Flask应用启动失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"检查Flask应用时出错: {e}")
        return False
    
    # 启动系统
    print("启动系统组件...")
    try:
        response = requests.post("http://127.0.0.1:5000/api/system/start", json={}, timeout=30)
        if response.status_code == 200:
            print("系统组件已启动")
        else:
            print(f"系统组件启动失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"启动系统组件时出错: {e}")
        return False
    
    # 触发搜索
    query = "最近一段时间人民币升值，对A股哪些板块和股票有利"
    print(f"触发搜索: {query}")
    try:
        response = requests.post("http://127.0.0.1:5000/api/search", 
                                json={"query": query}, 
                                timeout=30)
        if response.status_code == 200:
            print("搜索已触发")
            print(f"响应: {response.json()}")
        else:
            print(f"搜索触发失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"触发搜索时出错: {e}")
        return False
    
    print("分析已启动，请等待引擎完成分析...")
    print("注意：完整分析可能需要60-120分钟")
    
    return True

if __name__ == "__main__":
    success = run_analysis()
    if success:
        print("分析流程已成功启动")
        print("请等待一段时间后检查 final_reports/ 目录中的报告")
    else:
        print("分析流程启动失败")
        sys.exit(1)