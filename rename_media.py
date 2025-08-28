'''
This script traverses a directory (recursively) using the thule walker and
renames all image and video files to their creation timestamps. For photos,
the EXIF DateTimeOriginal tag is used when available; otherwise, the file's
modification time is used. For videos, the file modification time is used.

For more information on thule, see:
https://github.com/cjengdahl/thule

Prereq:
    pip install thule pillow

(created by ChatGPT)
'''

import os
from datetime import datetime
from thule import Actions, Walker
from PIL import Image
from PIL.ExifTags import TAGS


class RenameByCreatedAt(Actions):
    def __init__(self, dry_run=False):
        self.dry_run = dry_run
        self.processed = 0
        self.failed = 0

        self.image_exts = {".jpg", ".jpeg", ".png", ".tiff", ".heic"}
        self.video_exts = {".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".m4v"}

    def get_image_timestamp(self, path):
        """Try to read EXIF DateTimeOriginal; fallback to file mtime."""
        try:
            img = Image.open(path)
            exif = img._getexif()
            if exif:
                for tag, value in exif.items():
                    if TAGS.get(tag) == "DateTimeOriginal":
                        return datetime.strptime(value, "%Y:%m:%d %H:%M:%S")
        except Exception:
            pass
        return datetime.fromtimestamp(os.path.getmtime(path))

    def get_video_timestamp(self, path):
        """Use file mtime for videos (simpler than ffprobe)."""
        return datetime.fromtimestamp(os.path.getmtime(path))

    def convert_file(self, dir_path, file_name):
        ext = os.path.splitext(file_name)[1].lower()
        if ext not in (self.image_exts | self.video_exts):
            return

        src_path = os.path.join(dir_path, file_name)

        try:
            if ext in self.image_exts:
                dt = self.get_image_timestamp(src_path)
            else:
                dt = self.get_video_timestamp(src_path)

            base_name = dt.strftime("%Y%m%d_%H%M%S")
            new_name = f"{base_name}{ext}"
            dest_path = os.path.join(dir_path, new_name)

            # Handle collisions
            counter = 1
            while os.path.exists(dest_path):
                new_name = f"{base_name}_{counter}{ext}"
                dest_path = os.path.join(dir_path, new_name)
                counter += 1

            if self.dry_run:
                print(f"[DRY RUN] {src_path} -> {dest_path}")
            else:
                os.rename(src_path, dest_path)
                print(f"Renamed: {src_path} -> {dest_path}")

            self.processed += 1
        except Exception as e:
            print(f"[ERROR] Failed renaming {src_path}: {e}")
            self.failed += 1

    def total_final(self):
        print(f"\nCompleted: {self.processed} files processed, {self.failed} failures.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) not in (2, 3):
        print("Usage: python rename_media.py <target_directory> [--dry-run]")
        sys.exit(1)

    target_dir = sys.argv[1]
    dry_run = (len(sys.argv) == 3 and sys.argv[2] == "--dry-run")

    renamer = RenameByCreatedAt(dry_run=dry_run)
    walker = Walker()
    print(f"{'Dry run: ' if dry_run else ''}Starting renaming process in '{target_dir}'...\n")
    walker.accept(target_dir, renamer)

