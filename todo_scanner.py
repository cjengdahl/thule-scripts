'''
This script traverses a directory (recursively) using the thule walker and
scans all files for TODO/FIXME/HACK/XXX/BUG comments. It supports multiple
comment styles (//, #, --, /* */) and generates a prioritized report showing
the file, line number, and text for each item found.

For more information on thule, see:
https://github.com/cjengdahl/thule

Prereq:
    pip install thule

(created by Claude)
'''
import os
import sys
import re
from collections import defaultdict
from thule import Actions, Walker


class TodoScanner(Actions):
    def __init__(self):
        self.todos = defaultdict(list)
        self.file_count = 0
        self.todo_count = 0
        
        # patterns for different comment styles
        self.patterns = [
            # single-line comments: //, #, --
            re.compile(r'(?://|#|--)\s*(todo|fixme|hack|xxx|bug)(?:\s*:\s*|\s+)(.+)', re.IGNORECASE),
            # multi-line comments: /* ... */
            re.compile(r'/\*+\s*(todo|fixme|hack|xxx|bug)(?:\s*:\s*|\s+)(.+?)\*/', re.IGNORECASE),
        ]
    
    def scan_file(self, dir_path, file_name):
        # skip binary files and common non-code files
        skip_extensions = {'.pyc', '.so', '.a', '.o', '.exe', '.dll', '.dylib', 
                          '.png', '.jpg', '.jpeg', '.gif', '.pdf', '.zip', '.tar', '.gz'}
        skip_dirs = {'node_modules', '.git', '__pycache__', 'vendor', 'venv', '.venv'}
        
        # check if in skip directory
        if any(skip in dir_path for skip in skip_dirs):
            return
            
        file_ext = os.path.splitext(file_name)[1]
        if file_ext in skip_extensions:
            return
        
        file_path = os.path.join(dir_path, file_name)
        rel_path = os.path.relpath(file_path)
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                line_number = 0
                
                for line in content.split('\n'):
                    line_number += 1
                    for pattern in self.patterns:
                        matches = pattern.finditer(line)
                        for match in matches:
                            marker = match.group(1).upper()
                            text = match.group(2).strip()
                            
                            self.todos[marker].append({
                                'file': rel_path,
                                'line': line_number,
                                'text': text
                            })
                            self.todo_count += 1
            
            if any(pattern.search(content) for pattern in self.patterns):
                self.file_count += 1
                
        except Exception as e:
            # silently skip files that can't be read
            pass
    
    def print_report_final(self):
        if self.todo_count == 0:
            print("\nno todo/fixme items found")
            return
        
        print(f"\n{'='*80}")
        print(f"todo/fixme report")
        print(f"{'='*80}\n")
        
        # sort markers by priority
        priority_order = ['FIXME', 'BUG', 'XXX', 'TODO', 'HACK']
        markers = sorted(self.todos.keys(), 
                        key=lambda x: priority_order.index(x) if x in priority_order else 99)
        
        for marker in markers:
            items = self.todos[marker]
            print(f"\n{marker} ({len(items)} items)")
            print("-" * 80)
            
            for item in items:
                print(f"  {item['file']}:{item['line']}")
                print(f"    → {item['text']}")
        
        print(f"\n{'='*80}")
        print(f"summary: {self.todo_count} items found in {self.file_count} files")
        print(f"{'='*80}\n")


if __name__ == "__main__":
    cwd = os.getcwd()
    
    if len(sys.argv) > 2:
        print("usage: python todo_scanner.py <relative path to root dir>")
        print("       python todo_scanner.py     (scans current directory)")
        exit(1)
    
    if len(sys.argv) == 2:
        rel_path = sys.argv[1]
        abs_path = os.path.join(cwd, rel_path)
    else:
        abs_path = cwd
    
    print(f"scanning {abs_path}...\n")
    
    scanner = TodoScanner()
    walker = Walker()
    walker.accept(abs_path, scanner)
