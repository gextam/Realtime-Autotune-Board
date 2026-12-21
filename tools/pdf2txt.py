import sys, warnings
warnings.simplefilter("ignore")
import pymupdf
for path in sys.argv[1:]:
    doc = pymupdf.open(path)
    out = path[:-4] + ".txt"
    with open(out, "w", encoding="utf-8") as f:
        for i, page in enumerate(doc):
            f.write("\n\n=====PAGE %d=====\n" % (i + 1))
            f.write(page.get_text())
    print(out, len(doc), "pages")
