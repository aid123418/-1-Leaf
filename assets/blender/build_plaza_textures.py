"""Paints the plaza textures: a cream stud floor (tiles every 8 studs) and the World_Props atlas.
The atlas keeps the wood and cream boards of Plot_Props_Color, so fences and stalls match; the rest is flat palette swatches.
Run: python assets/blender/build_plaza_textures.py   (needs numpy and pillow)"""
import os, numpy as np
from PIL import Image
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures")
H = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255
K, C, TAN = H("3B2F4A"), H("FFF6E0"), H("E7CCAC")
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def lay(im, col, a): im += (col - im) * a[..., None]
def save(im, n, name): Image.fromarray((np.clip(im, 0, 1) * 255).round().astype(np.uint8)).resize((n, n), Image.LANCZOS).save(os.path.join(TEX, name))

# 24 swatches of 2 x 2 on the 16 x 16 sheet. build_plaza.py reads this table.
CELLS = [(x, y) for y in (14, 12, 10, 8) for x in (12, 14)] + [(x, y) for y in (6, 4, 2, 0) for x in (8, 10, 12, 14)]
COLOURS = dict(CREAM="FFF6E0", TAN="E7CCAC", WOOD="B5733C", STRAW="FFE88E", LIME="7ED957", GREEN="4FBF3A", FILL="58A84B", SKY="6EC6FF",
               YEL="FFD93D", PINK="FF8FC7", ORANGE="FF9F45", PURPLE="A56BFF", RED="F0445A", GOLD="FFA51F", SOIL="8A5B41", DARK="3B2F4A",
               FOAM="BEE5FF", LEAFPURPLE="8747F0")  # the last two: Plaza_Fountain only (one-time exception, see CLAUDE.md)
SWATCH = {n: (*CELLS[i], 2, 2) for i, n in enumerate(COLOURS)}

if __name__ == "__main__":
    N = 1024; px = N / 8; x = (np.arange(N) + .5) / px; X = x[None].repeat(N, 0); Y = 8 - X.T
    im = np.ones((N, N, 3)) * C; u, v = X % 2 - 1, Y % 2 - 1; r = np.hypot(u, v)
    lay(im, TAN, ss(.70, .58, np.hypot(u - .05, v + .09)) * .85); st = ss(.60, .565, r); lay(im, C, st * .78)
    lay(im, TAN, st * ss(.42, .55, r) * ss(.1, -.5, v - u * .5) * .55); lay(im, np.ones(3), st * ss(.42, .55, r) * ss(-.1, .5, v - u * .5) * .6)
    save(im, 512, "Path_Studs_Color.png")
    im = np.asarray(Image.open(os.path.join(TEX, "Plot_Props_Color.png")).convert("RGB"), float) / 255; im = im.copy(); n = im.shape[0]; px = n / 16
    for name, (x0, y0, w, h) in SWATCH.items():
        t = np.linspace(1, 0, int(h * px))[:, None].repeat(int(w * px), 1); c = np.ones((*t.shape, 3)) * H(COLOURS[name])
        lay(c, K, ss(.5, 0, t) * .13); lay(c, C, ss(.6, 1, t) * .10)
        im[int((16 - y0 - h) * px):int((16 - y0) * px), int(x0 * px):int((x0 + w) * px)] = c
    save(im, 1024, "World_Props_Color.png"); print("painted", len(SWATCH), "swatches")
