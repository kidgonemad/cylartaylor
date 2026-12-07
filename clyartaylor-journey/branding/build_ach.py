"""Install the seal badges as the Discoveries images.

Each badge is a clean, SVG-clipped circle cut from the PDF artwork
(branding/seals/badge_<name>.svg, rendered to badge_<name>.png at 1024 px).
The circle fills the whole square: no blurred background, no gradient,
transparent corners.

usage: python3 branding/build_ach.py game branding montana_state,blackfeet,...
"""
import sys
from PIL import Image
G, BR = sys.argv[1], sys.argv[2]
order = sys.argv[3].split(',')
hashes = ['0T2D-MmKmt41', '42RfTrppmt41', 'aKECxI6qmt41', 'JgmT2vmImt41', '9JLqo09ymt41', 'RcR5K2nCmt41']
for i, (h, n) in enumerate(zip(hashes, order), 1):
    im = Image.open(f'{BR}/seals/badge_{n}.png').convert('RGBA').resize((1000, 1000), Image.LANCZOS)
    im.save(f'{G}/b/{h}.png', optimize=True)
    im.save(f'{G}/b/{h}.webp', quality=92, method=6)
    im.save(f'{G}/b/{h}.avif', quality=85)
    print(i, n, h)
