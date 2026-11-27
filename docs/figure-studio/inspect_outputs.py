"""Inspect exported artifacts without changing application data."""
import json
import shutil
import subprocess
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageOps

OUT = Path(__file__).resolve().parent
pdf = pymupdf.open(OUT / "sample.pdf")
page = pdf[0]
fonts = []
used_fonts = {span["font"] for block in page.get_text("dict")["blocks"] if block.get("type") == 0 for line in block["lines"] for span in line["spans"]}
for font in page.get_fonts(full=True):
    fonts.append({"name": font[3], "embedded_bytes": len(pdf.extract_font(font[0])[3]), "used":font[3].split("+")[-1] in used_fonts})
result = {
    "pdf": {"pages": len(pdf), "page_size_pt": list(page.rect), "fonts": fonts,
            "raster_images": len(page.get_images()), "vector_drawings": len(page.get_drawings()),
            "text": page.get_text(), "outside_page": [list(block[:4]) for block in page.get_text("blocks")
                if block[0] < 0 or block[1] < 0 or block[2] > page.rect.width or block[3] > page.rect.height]},
}
page.get_pixmap(matrix=pymupdf.Matrix(2, 2)).save(OUT / "sample-pdf-mupdf.png")
renderer = shutil.which("pdftoppm")
if renderer:
    subprocess.run([renderer, "-png", "-singlefile", "-scale-to", "1400", str(OUT/"sample.pdf"), str(OUT/"sample-pdf-poppler")], check=True)
    result["pdf"]["poppler_rendered"] = True
with Image.open(OUT / "sample.png") as image:
    result["png"] = {"size": list(image.size), "dpi": image.info.get("dpi")}
paths = sorted(OUT.glob("layout-*.png"))
sheet = Image.new("RGB", (1200, ((len(paths)+2)//3)*285), "#EEF1F5")
draw = ImageDraw.Draw(sheet)
for index,path in enumerate(paths):
    x,y=(index%3)*400,(index//3)*285
    with Image.open(path) as image:
        thumbnail = ImageOps.contain(image.convert("RGB"), (384, 240))
        sheet.paste(thumbnail, (x+(400-thumbnail.width)//2, y+30+(240-thumbnail.height)//2))
    draw.text((x+10,y+8),path.stem.removeprefix("layout-"),fill="#263449")
sheet.save(OUT/"layouts-contact-sheet.png")
result["svg"] = {"raster_images": (OUT/"sample.svg").read_text(encoding="utf-8").count("<image")}
(OUT/"artifact-inspection.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
assert result["pdf"]["raster_images"] == 0
assert result["pdf"]["vector_drawings"] > 0
assert not result["pdf"]["outside_page"]
assert used_fonts and all(font["embedded_bytes"] for font in fonts if font["used"])
assert result["png"]["size"] == [2126,1196]
assert abs(result["png"]["dpi"][0]-300) < .02
print(json.dumps(result,ensure_ascii=False))
