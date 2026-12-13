"""Puts pictures side by side: python3 Art/War/sheet.py out.png a.png b.png ..."""
import sys, math; from PIL import Image, ImageDraw
o, *f = sys.argv[1:]; n = 3 if len(f) > 4 else 2; I = [Image.open(x).convert("RGB") for x in f]; w, h = 640, int(640 * I[0].height / I[0].width); S = Image.new("RGB", (w * n, h * math.ceil(len(f) / n))); d = ImageDraw.Draw(S)
for k, i in enumerate(I): S.paste(i.resize((w, h), Image.LANCZOS), (k % n * w, k // n * h)); d.text((k % n * w + 6, k // n * h + 4), f[k].split("/")[-1], fill=(255, 255, 0))
S.save(o)
