"""Ghép các khung đã chụp bằng xuat.cjs --anh thành một tờ để duyệt: python3 to-anh.py <mã> <thư mục>. Cần Pillow."""
import glob
import sys

from PIL import Image

ma, noi = sys.argv[1:3]
fs = sorted(glob.glob(f'{noi}/{ma}-[0-9]*.jpg'), key=lambda f: float(f.rsplit('-', 1)[1][:-4]))
im = Image.new('RGB', (6 * 330, -(-len(fs) // 6) * 587))
for i, f in enumerate(fs):
    im.paste(Image.open(f).resize((324, 576)), ((i % 6) * 330, i // 6 * 587))
im.save(f'{noi}/{ma}-to.png')
