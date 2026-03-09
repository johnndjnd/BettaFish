import sys
path = "/home/zfyi/project/BettaFish/MindSpider/DeepSentimentCrawling/platform_crawler.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

old_str = """            # 切换到MediaCrawler目录并执行
            result = subprocess.run(
                cmd,
                cwd=self.mediacrawler_path,
                timeout=3600,  # 60分钟超时
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # 手动输出捕获的日志到控制台(为了让用户看到进度)
            if result.stdout:
                print(result.stdout)
            if result.stderr:
                print(result.stderr)

            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # 记录执行日志
            output_lines = result.stdout.splitlines() if result.stdout else []
            error_lines = result.stderr.splitlines() if result.stderr else []"""

new_str = """            # 切换到MediaCrawler目录并执行
            process = subprocess.Popen(
                cmd,
                cwd=self.mediacrawler_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            output_lines = []
            
            # 实时捕获日志输出(为让用户立刻看扫码链接)
            for line in process.stdout:
                print(line, end='', flush=True)
                output_lines.append(line.rstrip())
                
            process.wait(timeout=3600)
            result_returncode = process.returncode

            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # 记录执行日志
            error_lines = [] # 已合并到stdout"""

if old_str in content:
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.replace(old_str, new_str))
    print("PATCH SUCCESS")
else:
    print("STRING NOT FOUND")
