'''
This script moves unused log files generated dlg to the recycling bin.

For more information on dlg, see:
https://github.com/cjengdahl/daily-log-generator

Prereq: pip install send2trash
'''

import os
import sys
from thule import Actions, Walker
from send2trash import send2trash

MAX_HEADER_EXAMPLE = "# Wednesday, September 30th, 2026 "
MAX_HEADER_SIZE_BYTES = len(MAX_HEADER_EXAMPLE.encode('utf-8'))

class RecycleDailyLogs(Actions):

  def print_directory(self, dir_path):
    print(f"processing logs in {dir_path}")

  def recycle_file(self, dir_path, file_name):
    if file_name.endswith(".md"):
        full_path = os.path.join(dir_path, file_name)
        file_size_bytes = os.path.getsize(full_path)
        try:
            if file_size_bytes <= MAX_HEADER_SIZE_BYTES:
                print(f"  removing {file_name}....", end="", flush=True)
                send2trash(full_path)
                print("[done]")
        except Exception:
            print("[failed]")

if __name__ == "__main__":

  cwd = os.getcwd()
  if len(sys.argv) > 2:
    print("usage: python recycle_empyt_daily_logs.py <relative path to dlg root dir>")
    exit(1)

  rel_path = sys.argv[1]
  abs_path = os.path.join(cwd, rel_path)

  converter = RecycleDailyLogs()
  walker = Walker()
  walker.accept(abs_path, converter)
