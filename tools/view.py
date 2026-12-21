"""Render a region of a board to PNG: view.py board.kicad_pcb out.png x0 y0 x1 y1 [layers] (system python, needs pymupdf)."""
import sys, subprocess, os, fitz
board, out, x0, y0, x1, y1 = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7])
layers = sys.argv[7] if len(sys.argv) > 7 else "B.Cu,F.Cu,F.Fab,Edge.Cuts"
pdf = out + ".pdf"
cli = os.path.join(os.environ.get("KICAD_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0"), "bin", "kicad-cli.exe")
subprocess.run([cli, "pcb", "export", "pdf", "--layers", layers, "--mode-single", "--black-and-white" if "bw" in sys.argv else "--exclude-value", "-o", pdf, board],
               check=True, capture_output=True, timeout=200)
doc = fitz.open(pdf)
pg = doc[0]
# find board origin: KiCad plots page with board coordinates in mm from page top-left
k = 72 / 25.4
clip = fitz.Rect(x0 * k, y0 * k, x1 * k, y1 * k)
zoom = min(2000 / (clip.width), 1500 / (clip.height))
pix = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip)
pix.save(out)
print(out, pix.width, pix.height, pg.rect)
