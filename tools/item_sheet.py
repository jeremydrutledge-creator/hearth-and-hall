#!/usr/bin/env python3
"""Compose a D&D-style magic item page: parchment, two illustration panels, caption, title and two-column text.
Usage: python3 tools/item_sheet.py spec.json out.jpg
spec: {"parchment":..., "panels":[img1,img2], "caption":..., "title":..., "subtitle":...,
       "paragraphs":[ "plain text" or {"lead":"Charges.","text":"..."} ], "fonts": dir}
"""
import json, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

spec = json.load(open(sys.argv[1])); OUT = sys.argv[2]
FD = spec["fonts"]
def F(w, s): return ImageFont.truetype(f"{FD}/eb-garamond-latin-{w}.woff", s)
RED = (122, 26, 20); INK = (28, 22, 18)

par = Image.open(spec["parchment"]).convert("RGB")
w, h = par.size; c = int(w * 0.03)
page = par.crop((c, int(h * 0.025), w - c, h - int(h * 0.025))).resize((1792, 2400), Image.LANCZOS)
W, H = page.size
d = ImageDraw.Draw(page)
M = 200  # inner margin (inside the printed border)

# --- panels
gap = 44; pw = (W - 2 * M - gap) // 2; ph = spec.get("panel_h", 900); top = 190
for i, p in enumerate(spec["panels"]):
    im = Image.open(p).convert("RGB")
    r = pw / ph; iw, ih = im.size
    if iw / ih > r: nw = int(ih * r); im = im.crop(((iw - nw) // 2, 0, (iw - nw) // 2 + nw, ih))
    else: nh = int(iw / r); im = im.crop((0, int((ih - nh) * 0.35), iw, int((ih - nh) * 0.35) + nh))
    im = im.resize((pw, ph), Image.LANCZOS)
    x = M + i * (pw + gap)
    sh = Image.new("RGBA", (pw + 30, ph + 30), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([15, 15, pw + 15, ph + 15], fill=(60, 40, 20, 110))
    sh = sh.filter(ImageFilter.GaussianBlur(9)); page.paste(sh, (x - 9, top - 9), sh)
    page.paste(im, (x, top))
    d.rectangle([x - 4, top - 4, x + pw + 3, top + ph + 3], outline=(70, 45, 25), width=4)
    d.rectangle([x - 9, top - 9, x + pw + 8, top + ph + 8], outline=RED, width=2)

# --- caption
y = top + ph + 30
cf = F("400-italic", 36); t = spec["caption"]; bw = d.textlength(t, font=cf)
d.text(((W - bw) / 2, y), t, font=cf, fill=INK); y += 80

# --- title (small caps) + subtitle
def small_caps(text, x, y, big, small, fill, draw=True):
    for word_i, word in enumerate(text.split(" ")):
        if word_i: x += big.getlength(" ")
        for j, ch in enumerate(word):
            f = big if (j == 0 or not ch.isalpha()) else small
            ch2 = ch.upper()
            if draw: d.text((x, y + (big.size - f.size) * 0.78), ch2, font=f, fill=fill)
            x += f.getlength(ch2) + 2
    return x
tb, ts = F("600-normal", 84), F("600-normal", 64)
small_caps(spec["title"], M, y, tb, ts, RED); y += 100
sf = F("400-italic", 38); d.text((M, y), spec["subtitle"], font=sf, fill=INK); y += 62
d.line([(M, y), (W - M, y)], fill=RED, width=3); d.line([(M, y + 7), (W - M, y + 7)], fill=RED, width=1); y += 34

# --- two-column body
BS = spec.get("body_size", 36); LH = int(BS * 1.3); PGAP = 16
reg, ital, boldit = F("400-normal", BS), F("400-italic", BS), F("700-italic", BS)
colgap = 56; cw = (W - 2 * M - colgap) // 2
def layout(par):
    runs = []
    if isinstance(par, dict):
        runs += [(wd, boldit) for wd in par["lead"].split()]
        runs += [(wd, reg) for wd in par["text"].split()]
    else:
        runs += [(wd, reg) for wd in par.split()]
    lines, cur, cx = [], [], 0
    for wd, f in runs:
        ww = f.getlength(wd); sp = f.getlength(" ")
        if cur and cx + sp + ww > cw: lines.append(cur); cur, cx = [], 0
        if cur: cx += sp
        cur.append((wd, f, cx)); cx += ww
    if cur: lines.append(cur)
    return lines
blocks = [layout(p) for p in spec["paragraphs"]]
total = sum(len(b) * LH + PGAP for b in blocks)
bottom = H - 190
# split: flatten to lines (None = paragraph gap) and break at the line nearest half the height
flat = []
for b in blocks: flat += b + [None]
flat = flat[:-1]
hts = [LH if ln else PGAP for ln in flat]
best, acc = 0, 0
for i, ht in enumerate(hts):
    acc += ht
    if acc >= total / 2: best = i + 1; break
col_lines = [flat[:best], [l for l in flat[best:]]]
while col_lines[1] and col_lines[1][0] is None: col_lines[1].pop(0)
for ci in range(2):
    x0 = M + ci * (cw + colgap); yy = y
    for ln in col_lines[ci]:
        if ln is None: yy += PGAP; continue
        for wd, f, cx in ln: d.text((x0 + cx, yy), wd, font=f, fill=INK)
        yy += LH
    if yy > bottom: print("WARNING column", ci, "overflows by", yy - bottom)
page.save(OUT, quality=92)
print("saved", OUT)
