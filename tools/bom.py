"""Bill of materials (assembly-house layout) and off-board parts list, straight from the design database.

    python bom.py <output dir>
"""
import csv, os, re, sys, zipfile, collections
from xml.sax.saxutils import escape
import circuit

PKG = {
    "R_MELF_MMB-0207": "MELF 0207", "CP_EIA-3528-21_Kemet-B": "EIA 3528-21 (B case)", "CP_Radial_D6.3mm_P2.50mm": "Radial 6.3 mm dia, 2.5 mm pitch",
    "CP_Elec_8x10": "SMD can 8 x 10.2 mm", "D_SMA": "SMA (DO-214AC)", "D_SMB": "SMB (DO-214AA)", "D_SOD-123": "SOD-123",
    "L_Coilcraft_XAL4030-XXX": "XAL4030, 4 x 4 mm", "L_Bourns-SRN6028": "SRN6028, 6 x 6 mm", "SOIC-8_3.9x4.9mm_P1.27mm": "SOIC-8",
    "SSOP-28_5.3x10.2mm_P0.65mm": "SSOP-28 (DB)", "Texas_RGW0020A_VQFN-20-1EP_5x5mm_P0.65mm_EP3.15x3.15mm_ThermalVias": "VQFN-20 5 x 5 mm (RGW)",
    "VQFN-24-1EP_4x4mm_P0.5mm_EP2.45x2.45mm_ThermalVias": "VQFN-24 4 x 4 mm (RGE)", "TQFP-48_7x7mm_P0.5mm": "TQFP-48 7 x 7 mm",
    "LQFP-100_14x14mm_P0.5mm": "LQFP-100 14 x 14 mm", "Relay_DPDT_Omron_G6K-2P": "Through-hole, G6K-2P", "LED_D3.0mm": "3 mm round, through-hole",
    "Fuse_1812_4532Metric": "1812", "Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm": "3.2 x 2.5 mm, 4 pad", "SW_SPST_TL3342": "SMD 5.2 x 5.2 mm",
    "BarrelJack_CUI_PJ-102AH_Horizontal": "Through-hole, right angle", "Jack_XLR_Neutrik_NC3FAAH_Horizontal": "Through-hole, right angle",
    "Jack_XLR_Neutrik_NC3MAAH_Horizontal": "Through-hole, right angle", "PinSocket_1x04_P2.54mm_Vertical": "Through-hole, 2.54 mm",
    "PinHeader_1x04_P2.54mm_Vertical": "Through-hole, 2.54 mm", "PinHeader_2x05_P1.27mm_Vertical_SMD": "SMD, 1.27 mm",
    "JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical": "Through-hole, 2.5 mm", "RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm": "Through-hole, vertical",
    "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal": "SMD, top mount", "SOT-23": "SOT-23", "TSOT-23-6": "TSOT-23-6 (TSOT-26)",
    "SOT-23-5": "SOT-23-5", "SOT-23-6": "SOT-23-6",
}
ORDER = ["U", "Y", "Q", "D", "K", "L", "FB", "F", "C", "R", "J", "SW"]
GENERIC = ("RC0", "RC1", "RT0", "RT1", "GRM")


def package(fp):
    name = fp.split(":")[1]
    if name in PKG:
        return PKG[name]
    m = re.search(r"_(\d{4})_\d{4}Metric", name)
    return m.group(1) if m else name


def refkey(r):
    m = re.match(r"([A-Z]+)(\d+)", r)
    return (ORDER.index(m.group(1)) if m.group(1) in ORDER else 99, m.group(1), int(m.group(2)))


def lines(d):
    groups = collections.OrderedDict()
    for p in d.parts.values():
        if p.dnp:
            continue
        groups.setdefault((p.mpn, p.value, p.fp), []).append(p)
    out = []
    for (mpn, value, fp), ps in groups.items():
        refs = sorted((p.ref for p in ps), key=refkey)
        p = ps[0]
        if mpn.startswith(GENERIC):
            note = "Equivalent of the same value, tolerance, rating, dielectric and size is acceptable"
        elif refs[0][0] in "UYKJ" or refs[0].startswith("SW"):
            note = "No substitution without approval"
        else:
            note = "Substitute only with the same ratings and footprint"
        if "centre NEGATIVE" in p.desc:
            note += ". Supply polarity: centre pin negative"
        out.append(dict(refs=refs, qty=len(refs), mfr=p.mfr, mpn=mpn, desc="%s - %s" % (value, p.desc), pkg=package(fp),
                        type="Thru-Hole" if p.tht else "SMD", note=note))
    out.sort(key=lambda l: refkey(l["refs"][0]))
    return out


OFFBOARD = [
    ("OLED display module 0.96 in, 128 x 64, SSD1306, I2C, 3.3 V, 4-pin header", 1,
     "Pin order must be GND, VCC, SCL, SDA (left to right, seen from the front). Some modules swap GND and VCC: check before fitting. Plugs into J4."),
    ("Footswitch, momentary, normally open, soft-touch, panel mount", 1, "Wired to J5 with the JST lead below. Latching switches will not work."),
    ("JST XH housing XHP-2 with two SXH-001T-P0.6 crimp contacts and 150 mm of 24 AWG wire", 1, "Footswitch lead for J5."),
    ("Knob for 6 mm D-shaft", 1, "Fits encoder SW1."),
    ("Power supply 9 to 12 V DC, 1 A or more, 2.1 x 5.5 mm plug, centre NEGATIVE, regulated, isolated output", 1,
     "The pedal draws about 5 W. A reversed (centre positive) supply does no harm: the pedal simply stays off."),
    ("Stand-off M3 x 10 mm, with M3 screws", 4, "Board mounting holes H1 to H4 are 3.2 mm and tied to ground."),
    ("Die-cast aluminium enclosure, inside at least 160 x 110 mm", 1,
     "Check connector, display, encoder and LED openings against docs/VT1_board.step before drilling."),
]


def write_xlsx(path, rows):
    """Smallest valid .xlsx: one sheet, text cells."""
    def col(i):
        s = ""
        i += 1
        while i:
            i, r = divmod(i - 1, 26)
            s = chr(65 + r) + s
        return s
    body = []
    for r, row in enumerate(rows, 1):
        cells = []
        for c, v in enumerate(row):
            if isinstance(v, int):
                cells.append('<c r="%s%d"><v>%d</v></c>' % (col(c), r, v))
            else:
                cells.append('<c r="%s%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (col(c), r, escape(str(v))))
        body.append('<row r="%d">%s</row>' % (r, "".join(cells)))
    sheet = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
             '<sheetData>%s</sheetData></worksheet>' % "".join(body))
    files = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                               '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                               '<Default Extension="xml" ContentType="application/xml"/>'
                               '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                               '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                       '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="BOM" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        "xl/worksheets/sheet1.xml": sheet,
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)


def main(out):
    os.makedirs(out, exist_ok=True)
    d = circuit.build()
    d.check()
    assert not d.errors
    ls = lines(d)
    head = ["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value", "Package/Footprint", "Type", "Your Instructions / Notes"]
    rows = [head] + [[i, ",".join(l["refs"]), l["qty"], l["mfr"], l["mpn"], l["desc"], l["pkg"], l["type"], l["note"]] for i, l in enumerate(ls, 1)]
    with open(os.path.join(out, "VT1_BOM.csv"), "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows)
    write_xlsx(os.path.join(out, "VT1_BOM.xlsx"), rows)
    with open(os.path.join(out, "VT1_offboard_parts.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Item", "Qty", "Notes"])
        w.writerows(OFFBOARD)
    fitted = sum(l["qty"] for l in ls)
    smd = sum(l["qty"] for l in ls if l["type"] == "SMD")
    placed = {r for l in ls for r in l["refs"]}
    assert placed == {p.ref for p in d.parts.values() if not p.dnp}
    print("BOM: %d lines, %d parts fitted (%d SMD, %d through-hole), %d board features without a part (test pads, holes)"
          % (len(ls), fitted, smd, fitted - smd, sum(1 for p in d.parts.values() if p.dnp)))
    miss = [l["refs"][0] for l in ls if not l["mpn"] or not l["mfr"]]
    print("lines without a manufacturer part number:", miss or "none")


if __name__ == "__main__":
    main(sys.argv[1])
