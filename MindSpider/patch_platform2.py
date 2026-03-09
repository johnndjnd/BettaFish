import re
import sys
path = "/home/zfyi/project/BettaFish/MindSpider/DeepSentimentCrawling/platform_crawler.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

pattern = r'result = subprocess\.run\(\s*cmd,\s*cwd=self\.mediacrawler_path,\s*timeout=3600,\s*# 60分钟超时\s*stdout=subprocess\.PIPE,\s*stderr=subprocess\.PIPE,\s*text=True\s*\)\s*# 手动.*\s*if result\.stdout:\s*print\(result\.stdout\)\s*if result\.stderr:\s*print\(result\.stderr\)\s*end_time = datetime\.now\(\)\s*duration = \(end_time - start_time\)\.total_seconds\(\)\s*# 记录执行日志\s*output_lines = result\.stdout\.splitlines\(\) if result\.stdout else \[\]\s*error_lines = result\.stderr\.splitlines\(\) if result\.stderr else \[\]'

new_code = """process = subprocess.Popen(
                cmd,
                cwd=self.mediacrawler_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            output_lines = []
            for line in process.stdout:
                print(line, end='', flush=True)
                output_lines.append(line.rstrip())
                
            process.wait(timeout=3600)
            result_returncode = process.returncode

            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            error_lines = []"""

new_content, count = re.subn(pattern, new_code, content, count=1)
if count > 0:
    # Fix the reference to result.returncode below this block
    new_content = new_content.replace('result.returncode', 'result_returncode')
    with open(path, "w", encoding="utf-8") as f:
        f.write(new_content)
    print("MATCH REPLACED")
else:
    print("NO MATCH")
