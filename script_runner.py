'''
Script runner invokes a shell script,
passing a single arg, another file, to be operated on.

See examples scripts in "scripts" subdirectory
'''

import os
import sys
import subprocess
from thule import Actions, Walker


class ScriptRunner(Actions):

  def __init__(self, script_path):
      self.script_path = script_path

  def print_directory(self, dir_path):
    print(f"processing files in {dir_path}")

  def run_script_on_file(self, dir_path, file_name):
      pass
      if not file_name.startswith("."):
          file_path = os.path.join(dir_path, file_name)
          print(f"  processing {file_path}")
          subprocess.run([self.script_path, file_path])

if __name__ == "__main__":

  cwd = os.getcwd()
  if len(sys.argv) != 3:
    print("usage: python script_runner.py <relative path to script> <relative path to root dir>")
    exit(1)

  script_rel_path = sys.argv[1]
  script_abs_path = os.path.join(cwd, script_rel_path)

  rel_path = sys.argv[2]
  abs_path = os.path.join(cwd, rel_path)

  print("running script runner")
  print(f"  script: {script_abs_path}")
  print(f"  root dir: {abs_path}")
  script_runner = ScriptRunner(script_abs_path)
  walker = Walker()
  walker.accept(abs_path, script_runner)
