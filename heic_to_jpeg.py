from thule import Actions, Walker
from PIL import Image # pip install Pillow
from pillow_heif import register_heif_opener # pip install pillow-heif
import os
import sys

class HEICtoJPEG(Actions):

  def __init__(self):
    self.num_processed = 0

  def print_directory(self, dir_path):
    print(f"processing files in {dir_path}")

  def convert_file(self, dir_path, file_name):

    # Convert each file to JPEG
    if file_name.lower().endswith('.heic') or file_name.lower().endswith('.heif'):
      try:

        img = Image.open(os.path.join(dir_path, file_name))
        img = img.convert("RGB")
        img.save(os.path.join(dir_path, os.path.splitext(file_name)[0] + '.jpg'), "JPEG", quality=100)
        print(f"  converted {file_name}")
        self.num_processed += 1
      except Exception as e:
         print(f"  failed to convert {file_name} - {str(e)}")

    def total_converted_final(self):
      print(f"{self.num_processed} files in total were converted from HEIC to JPEG")


if __name__ == "__main__":

  # todo - clean up
  # todo - standardize new thule script, create template
  # update to allow for dest directory easily
  # document the pattern used by thule

  cwd = os.getcwd()
  if len(sys.argv) > 2:
    print("usage: python heic_to_jpeg.py <relative path to root dir>")
    exit(1)

  rel_path = sys.argv[1]
  abs_path = os.path.join(cwd, rel_path)

  register_heif_opener()
  converter = HEICtoJPEG()
  walker = Walker()
  walker.accept(abs_path, converter)
