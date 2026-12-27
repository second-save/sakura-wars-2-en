"""Contact sheet of Flycast shots (title bar cropped): sheet.py OUT.png WIDTH IN.png ... ; 3 columns"""
import sys
from PIL import Image
W = int(sys.argv[2])
ims = []
for p in sys.argv[3:]:
    im = Image.open(p).convert('RGB')
    im = im.crop((0, im.height - im.width * 3 // 4, im.width, im.height)).resize((W, W * 3 // 4), Image.LANCZOS)
    ims.append(im)
h = W * 3 // 4
s = Image.new('RGB', (W * min(3, len(ims)), h * ((len(ims) + 2) // 3)))
for i, im in enumerate(ims):
    s.paste(im, (i % 3 * W, i // 3 * h))
s.save(sys.argv[1])
