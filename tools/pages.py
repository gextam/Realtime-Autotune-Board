"""Turn the PDF drawings into PNG pictures for the project page (images/).
python tools/pages.py      needs PyMuPDF and Pillow"""
import io
import os
import pymupdf
from PIL import Image, ImageChops

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "images")
JOBS = [  # pdf, picture width in pixels, one name per page ("" = leave the page out), trim white margins
    ("fab/docs/VT1_schematic.pdf", 2400,
     ["schematic_1_overview", "schematic_2_power", "schematic_3_preamp", "schematic_4_adc", "schematic_5_dac",
      "schematic_6_processor", "schematic_7_test_points"], False),
    ("fab/docs/VT1_board_layers.pdf", 4200,
     ["board_layer_1_front", "board_layer_2_inner1", "board_layer_3_inner2", "board_layer_4_back", "", ""], True),
    ("fab/assembly/VT1_assembly_drawing.pdf", 4200, ["assembly_values", "assembly_silkscreen", ""], True),
]

os.makedirs(OUT, exist_ok=True)
for pdf, width, names, trim in JOBS:
    doc = pymupdf.open(os.path.join(ROOT, pdf))
    for page, name in zip(doc, names):
        if not name:
            continue
        zoom = width / page.rect.width
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        im = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        if trim:
            box = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
            pad = 20
            im = im.crop((max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, im.width), min(box[3] + pad, im.height)))
        im.save(os.path.join(OUT, name + ".png"), optimize=True)
        print("%s.png  %dx%d" % (name, im.width, im.height))
