import os
import sys
from thule import Walker, Actions

class Tree(Actions):

    def print_directory(self, dir_path):
        print('dir_path: {}'.format(dir_path))

    def print_file(self, dir_path, file_name):
        print('  -- {}'.format(file_name))

if __name__ == "__main__":

    cwd = os.getcwd()
    if len(sys.argv) != 2:
    print("usage: python tree.py <relative path to root dir>")
    exit(1)

    rel_path = sys.argv[2]
    abs_path = os.path.join(cwd, rel_path)

    walker = Walker()
    walker.accept(abs_path, Tree())
