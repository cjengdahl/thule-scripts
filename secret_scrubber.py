'''
This script traverses a directory (recursively) using the thule walker and
scans all .txt and .md files for sensitive information (credentials, private
keys, SSNs, etc). By default it is a dry run that only reports what it finds.
With --redact, each finding is replaced in place with [REDACTED].

Findings are masked in the output. There is no undo for --redact, so review
the dry run first and have a backup.

For more information on thule, see:
https://github.com/cjengdahl/thule

Prereq:
    pip install thule

(created by Claude)
'''

import os
import re
import sys
from thule import Actions, Walker

REPLACEMENT = "[REDACTED]"
EXTENSIONS = {".txt", ".md"}

# (name, pattern) - if a pattern has a group named "value", only that group is
# redacted, otherwise the entire match is
PATTERNS = [
    # credentials
    ("private key", re.compile(
        r'-----BEGIN (?P<kind>[A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?)-----(?:(?!-----BEGIN).)*?-----END (?P=kind)-----', re.DOTALL)),
    ("aws access key id", re.compile(r'\b(?:AKIA|ASIA)[0-9A-Z]{16}\b')),
    ("github token", re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{22,})')),
    ("gitlab token", re.compile(r'\bglpat-[\w-]{20,}')),
    ("slack token", re.compile(r'\b(?:xox[abeoprs]|xapp)-[A-Za-z0-9-]{10,}')),
    ("slack webhook", re.compile(r'https://hooks\.slack\.com/services/[\w/]+')),
    ("google api key", re.compile(r'\bAIza[\w-]{35}')),
    ("stripe key", re.compile(r'\b[rs]k_(?:live|test)_[A-Za-z0-9]{16,}')),
    ("openai/anthropic key", re.compile(r'\bsk-[\w-]{20,}')),
    ("npm token", re.compile(r'\bnpm_[A-Za-z0-9]{36}\b')),
    ("json web token", re.compile(r'\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}')),
    ("authorization header", re.compile(
        r'\b(?:bearer|basic)\s+(?P<value>[\w.~+/-]{20,}=*)', re.IGNORECASE)),
    ("password in url", re.compile(r'://[^\s:/@]*:(?P<value>[^\s/@]+)@')),
    # e.g. password: foo, API_KEY="foo", "client_secret": "foo", **Token:** foo
    # placeholders like <password>, ${PASSWORD} and {{ password }} are ignored
    ("secret assignment", re.compile(
        r'''(?:password|passwd|pwd|passphrase|secret|token|api[_-]?key|access[_-]?key|private[_-]?key)'''
        r'''(?:[_-][\w-]{1,40})?["'`*]*\s*(?::=|=>|={1,3}|:)["'`*]*[ \t]*["'`*]*'''
        r'''(?P<value>(?!["'`*\s<]|\$\{|\{\{)(?:(?<=")[^"\n]{6,}|(?<=')[^'\n]{6,}|[^\s`]{6,}))''',
        re.IGNORECASE)),

    # personal information
    ("social security number", re.compile(r'(?<![\w-])(?!000|666|9)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?![\w-])')),
    ("credit card number", re.compile(
        r'(?<![\w-])(?:(?:4\d{3}|5[1-5]\d{2}|2[2-7]\d{2}|6011|65\d{2})(?P<sep>[ -]?)\d{4}(?P=sep)\d{4}(?P=sep)\d{4}'
        r'|3[47]\d{2}[ -]?\d{6}[ -]?\d{5})(?![\w-])')),
    ("phone number", re.compile(
        r'(?<![\w.-])(?:\+?1[ .-]?)?(?:\(\d{3}\) ?|\d{3}[ .-])\d{3}[ .-]\d{4}(?![\w-])')),
    # git@ is ignored, since it is how ssh clone urls start
    ("email address", re.compile(r'(?<![\w.+-])(?!git@)[\w.+-]{1,64}@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}')),
]


class SecretScrubber(Actions):

    def __init__(self, root_dir, redact=False):
        self.root_dir = root_dir
        self.redact = redact
        self.scanned = 0
        self.flagged = 0
        self.findings = 0
        self.failed = 0

    def in_hidden_dir(self, dir_path):
        """Walker can miss hidden directories that are siblings, so check here too."""
        rel_path = os.path.relpath(dir_path, self.root_dir)
        return any(part.startswith(".") and part != "." for part in rel_path.split(os.sep))

    def find_secrets(self, content):
        """Return sorted (start, end, name) spans, with overlapping matches merged."""
        spans = []
        for name, pattern in PATTERNS:
            group = "value" if "value" in pattern.groupindex else 0
            for match in pattern.finditer(content):
                # already redacted by a previous run
                if REPLACEMENT not in match.group(group):
                    spans.append((match.start(group), match.end(group), name))

        merged = []
        for start, end, name in sorted(spans, key=lambda s: (s[0], -s[1])):
            if merged and start < merged[-1][1]:
                prev_start, prev_end, prev_name = merged[-1]
                merged[-1] = (prev_start, max(prev_end, end), prev_name)
            else:
                merged.append((start, end, name))
        return merged

    def replace_secrets(self, content, spans):
        pieces = []
        position = 0
        for start, end, _ in spans:
            pieces += [content[position:start], REPLACEMENT]
            position = end
        pieces.append(content[position:])
        return "".join(pieces)

    def scrub_file(self, dir_path, file_name):
        if os.path.splitext(file_name)[1].lower() not in EXTENSIONS:
            return
        if self.in_hidden_dir(dir_path):
            return

        file_path = os.path.join(dir_path, file_name)
        rel_path = os.path.relpath(file_path)

        # a symlink may point outside of the root dir
        if os.path.islink(file_path):
            print(f"[SKIPPED] {rel_path}: symlink")
            return

        try:
            # work with bytes, so that line endings are preserved
            with open(file_path, "rb") as f:
                raw = f.read()
            if b"\0" in raw:
                raise ValueError("binary or UTF-16 content is not supported")
            try:
                encoding = "utf-8"
                content = raw.decode(encoding)
            except UnicodeDecodeError:
                # latin-1 maps every byte, so the file survives the round trip
                encoding = "latin-1"
                content = raw.decode(encoding)

            self.scanned += 1
            spans = self.find_secrets(content)
            if not spans:
                return

            if self.redact:
                scrubbed = self.replace_secrets(content, spans).encode(encoding)
                with open(file_path, "wb") as f:
                    f.write(scrubbed)

            self.flagged += 1
            self.findings += len(spans)
            label = "REDACTED" if self.redact else "DRY RUN"
            for start, end, name in spans:
                line_number = content.count("\n", 0, start) + 1
                # never print the full secret, just enough to recognize it
                preview = f"{content[start:start + 2]}*** ({end - start} chars)"
                print(f"[{label}] {rel_path}:{line_number} {name}: {preview}")
        except Exception as e:
            print(f"[ERROR] Failed scrubbing {rel_path}: {e}")
            self.failed += 1

    def print_summary_final(self):
        action = "redacted" if self.redact else "found"
        print(f"\nCompleted: {self.findings} findings {action} in {self.flagged} files "
              f"({self.scanned} files scanned, {self.failed} failures).")
        if self.findings and not self.redact:
            print("No files were changed. Run again with --redact to replace the findings.")


if __name__ == "__main__":

    cwd = os.getcwd()
    args = sys.argv[1:]
    redact = "--redact" in args
    if redact:
        args.remove("--redact")

    if len(args) != 1 or args[0].startswith("-"):
        print("usage: python secret_scrubber.py <relative path to root dir> [--redact]")
        sys.exit(1)

    abs_path = os.path.normpath(os.path.join(cwd, args[0]))
    if not os.path.isdir(abs_path):
        print(f"not a directory: {abs_path}")
        sys.exit(1)

    print(f"{'' if redact else 'Dry run: '}scanning {abs_path}...\n")

    scrubber = SecretScrubber(abs_path, redact=redact)
    walker = Walker()
    walker.accept(abs_path, scrubber)
