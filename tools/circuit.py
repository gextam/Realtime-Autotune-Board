"""VT-1 vocal pitch-correction pedal: complete circuit definition.

Every pin of every part is either tied to a net or listed as no-connect; core.Design rejects anything else.
'near' hints tell the placer which pad a small part belongs next to.
"""
from core import Design, custom

GND = "GND"

# ------------------------------------------------------------------ custom symbols (pin tables from TI datasheets)
_pcm4220 = [
    (1, "AGND", "power_in", "L"), (2, "VINR-", "input", "L"), (3, "VINR+", "input", "L"), (4, "VCC1", "power_in", "L"),
    (5, "AGND", "power_in", "L"), (6, "AGND", "power_in", "L"), (7, "AGND", "power_in", "L"), (8, "AGND", "power_in", "L"),
    (9, "VCC2", "power_in", "L"), (10, "VINL-", "input", "L"), (11, "VINL+", "input", "L"), (12, "AGND", "power_in", "L"),
    (13, "VCOML", "output", "L"), (14, "REFGNDL", "power_in", "L"), (15, "VREFL", "passive", "L"), (16, "PCMEN", "input", "L"),
    (17, "HPFDR", "input", "L"), (18, "HPFDL", "input", "L"), (19, "FS0", "input", "L"), (20, "FS1", "input", "L"),
    (21, "DF", "input", "L"), (22, "DGND", "power_in", "L"), (23, "DGND", "power_in", "L"), (24, "DGND", "power_in", "L"),
    (25, "SUB1", "input", "R"), (26, "SUB0", "input", "R"), (27, "NC", "no_connect", "R"), (28, "NC", "no_connect", "R"),
    (29, "NC", "no_connect", "R"), (30, "DGND", "power_in", "R"), (31, "VDD", "power_in", "R"), (32, "DATA", "output", "R"),
    (33, "BCK", "bidirectional", "R"), (34, "LRCK", "bidirectional", "R"), (35, "MCKI", "input", "R"), (36, "~{RST}", "input", "R"),
    (37, "OVFL", "output", "R"), (38, "OVFR", "output", "R"), (39, "S/M", "input", "R"), (40, "DGND", "power_in", "R"),
    (41, "OWL1", "input", "R"), (42, "OWL0", "input", "R"), (43, "FMT1", "input", "R"), (44, "FMT0", "input", "R"),
    (45, "DGND", "power_in", "R"), (46, "VREFR", "passive", "R"), (47, "REFGNDR", "power_in", "R"), (48, "VCOMR", "output", "R"),
]
custom("PCM4220", _pcm4220)
custom("OPA1632", [
    (1, "VIN-", "input", "L"), (2, "VOCM", "input", "L"), (3, "V+", "power_in", "L"), (4, "VOUT+", "output", "L"),
    (5, "VOUT-", "output", "R"), (6, "V-", "power_in", "R"), (7, "EN", "input", "R"), (8, "VIN+", "input", "R"),
])

# ------------------------------------------------------------------ footprints
FP = dict(
    r0603="Resistor_SMD:R_0603_1608Metric", r1206="Resistor_SMD:R_1206_3216Metric",
    c0603="Capacitor_SMD:C_0603_1608Metric", c0805="Capacitor_SMD:C_0805_2012Metric",
    c1206="Capacitor_SMD:C_1206_3216Metric", c1210="Capacitor_SMD:C_1210_3225Metric",
    tantB="Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B", elec63="Capacitor_THT:CP_Radial_D6.3mm_P2.50mm",
    elec8="Capacitor_SMD:CP_Elec_8x10", sma="Diode_SMD:D_SMA", smb="Diode_SMD:D_SMB", sod123="Diode_SMD:D_SOD-123",
    sot23="Package_TO_SOT_SMD:SOT-23", l4030="Inductor_SMD:L_Coilcraft_XAL4030-XXX", l6028="Inductor_SMD:L_Bourns-SRN6028",
    fb0805="Inductor_SMD:L_0805_2012Metric", fb0603="Inductor_SMD:L_0603_1608Metric",
    soic8="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", ssop28="Package_SO:SSOP-28_5.3x10.2mm_P0.65mm",
    rgw="Package_DFN_QFN:Texas_RGW0020A_VQFN-20-1EP_5x5mm_P0.65mm_EP3.15x3.15mm_ThermalVias",
    rge="Package_DFN_QFN:VQFN-24-1EP_4x4mm_P0.5mm_EP2.45x2.45mm_ThermalVias",
    tsot6="Package_TO_SOT_SMD:TSOT-23-6", sot235="Package_TO_SOT_SMD:SOT-23-5", sot236="Package_TO_SOT_SMD:SOT-23-6",
    relay="Relay_THT:Relay_DPDT_Omron_G6K-2P", led3="LED_THT:LED_D3.0mm", tp="TestPoint:TestPoint_Pad_D1.5mm",
)

# representative manufacturer part numbers for generic passives (any equivalent of the same spec is acceptable)
CAP_MPN = {
    ("100n", "0603"): ("GRM188R71H104KA93D", "X7R 50V 10%"), ("1u", "0603"): ("GRM188R71E105KA12D", "X7R 25V 10%"),
    ("10u", "1206"): ("GRM31CR71E106KA12L", "X7R 25V 10%"), ("10u35", "1206"): ("GRM31CR6YA106KA12L", "X5R 35V 10%"),
    ("22u", "1206"): ("GRM31CR61C226ME15L", "X5R 16V 20%"), ("2u2_100", "1210"): ("GRM32ER72A225KA35L", "X7R 100V 10%"),
    ("2u2", "0603"): ("GRM188R61A225KE34D", "X5R 10V 10%"), ("4u7", "0805"): ("GRM21BR61C475KA88L", "X5R 16V 10%"),
    ("1n", "0603"): ("GRM1885C1H102JA01D", "C0G 50V 5%"), ("2n2", "0603"): ("GRM1885C1H222JA01D", "C0G 50V 5%"),
    ("2n7", "0603"): ("GRM1885C1H272JA01D", "C0G 50V 5%"), ("3n3", "0603"): ("GRM1885C1H332JA01D", "C0G 50V 5%"),
    ("100p", "0603"): ("GRM1885C1H101JA01D", "C0G 50V 5%"), ("10p", "0603"): ("GRM1885C1H100JA01D", "C0G 50V 5%"),
    ("470p", "0603"): ("GRM1885C2A471JA01D", "C0G 100V 5%"), ("10n", "0603"): ("GRM188R71H103KA01D", "X7R 50V 10%"),
    ("4n7", "0603"): ("GRM188R71H472KA01D", "X7R 50V 10%"), ("220n", "0603"): ("GRM188R71C224KA01D", "X7R 16V 10%"),
    ("1u_100", "1206"): ("GRM31CR72A105KA01L", "X7R 100V 10%"), ("1u50", "1206"): ("GRM31MR71H105KA88L", "X7R 50V 10%"),
}
CAP_SHOW = {"10u35": "10u 35V", "2u2_100": "2u2 100V", "1u_100": "1u 100V", "1u50": "1u 50V"}


def _rcode(v):
    """Yageo value code: 10R, 4K7, 52K3, 1M, 40R2."""
    return v.upper().replace("Ω", "R")


def build():
    d = Design()
    d.counters["Q"] = 1          # Q1 is declared by name (phantom pass transistor)

    def R(val, a, b, near=None, size="0603", tol="1%", **kw):
        series = {"1%": "RC%sFR-07%sL", "0.1%": "RT%sBRD07%sL"}[tol]
        mpn = series % (size, _rcode(val))
        desc = "Resistor %s %s %s %s" % (val, tol, size, "thin film 25ppm" if tol == "0.1%" else "thick film")
        return d.part("R?", val, "Device:R", FP["r" + size], {1: a, 2: b}, mpn=mpn, mfr="Yageo", desc=desc, near=near, **kw)

    def C(val, a, b, near=None, size="0603", **kw):
        mpn, spec = CAP_MPN[(val, size)]
        return d.part("C?", CAP_SHOW.get(val, val), "Device:C", FP["c" + size], {1: a, 2: b}, mpn=mpn, mfr="Murata",
                      desc="Capacitor MLCC %s %s %s" % (CAP_SHOW.get(val, val), spec, size), near=near, **kw)

    def CT(plus, minus, near=None, **kw):   # 100uF 6.3V polymer tantalum
        return d.part("C?", "100u 6.3V", "Device:C_Polarized", FP["tantB"], {1: plus, 2: minus}, mpn="T520B107M006ATE040",
                      mfr="KEMET", desc="Capacitor polymer tantalum 100uF 6.3V 40mOhm B case", near=near, **kw)

    def CE(plus, minus, near=None, **kw):   # 47uF 63V low-impedance electrolytic
        return d.part("C?", "47u 63V", "Device:C_Polarized", FP["elec63"], {1: plus, 2: minus}, mpn="EEU-FR1J470",
                      mfr="Panasonic", desc="Capacitor aluminium electrolytic 47uF 63V low impedance 6.3x11.2mm radial P2.5 (bulk, straight leads)",
                      near=near, tht=True, **kw)

    def DS(a, k, near=None, val="B140", **kw):
        info = {"B140": ("B140-13-F", "Schottky 40V 1A SMA"), "B340A": ("B340A-13-F", "Schottky 40V 3A SMA"),
                "B1100": ("B1100-13-F", "Schottky 100V 1A SMA")}[val]
        return d.part("D?", val, "Device:D_Schottky", FP["sma"], {"K": k, "A": a}, mpn=info[0], mfr="Diodes Inc", desc=info[1], near=near, **kw)

    def TVS(val, a, k, near=None, **kw):
        """SMA transient suppressor. Bidirectional types (..CA) ignore polarity."""
        bidir = val.endswith("CA")
        sym = "Device:D_TVS" if bidir else "Device:D_Zener"
        conn = {1: k, 2: a}
        return d.part("D?", val, sym, FP["sma"], conn, mpn=val, mfr="Littelfuse",
                      desc="TVS diode 400W %s SMA" % ("bidirectional" if bidir else "unidirectional"), near=near, **kw)

    def RMELF(val, a, b, near=None, **kw):
        return d.part("R?", val, "Device:R", "Resistor_SMD:R_MELF_MMB-0207", {1: a, 2: b}, mpn="MMB02070C%sFB200" % {"10R": "1009"}[val],
                      mfr="Vishay", desc="Resistor %s 1%% MELF 0207 1W pulse-proof thin film" % val, near=near, **kw)

    def D4148(a, k, near=None, **kw):
        return d.part("D?", "1N4148W", "Diode:1N4148W", FP["sod123"], {"K": k, "A": a}, mpn="1N4148W-7-F", mfr="Diodes Inc",
                      desc="Switching diode 100V 300mA SOD-123", near=near, **kw)

    def L47(a, b, near=None, **kw):
        return d.part("L?", "4u7", "Device:L", FP["l4030"], {1: a, 2: b}, mpn="XAL4030-472MEC", mfr="Coilcraft",
                      desc="Inductor 4.7uH shielded 4x4x3mm Isat 4.5A", near=near, **kw)

    def FB(a, b, near=None, size="0805", **kw):
        mpn = {"0805": "BLM21PG221SN1D", "0603": "BLM18PG221SN1D"}[size]
        return d.part("FB?", "220R@100MHz", "Device:FerriteBead", FP["fb" + size], {1: a, 2: b}, mpn=mpn, mfr="Murata",
                      desc="Ferrite bead 220 Ohm at 100 MHz " + size, near=near, **kw)

    def TP(net, name, near=None):
        return d.part("TP?", name, "Connector:TestPoint", FP["tp"], {1: net}, desc="Test pad (no part fitted)", near=near, dnp=True)

    def LED(a, k, colour, mpn, near=None, **kw):
        return d.part("D?", colour, "Device:LED", FP["led3"], {"A": a, "K": k}, mpn=mpn, mfr="Kingbright",
                      desc="LED 3mm %s diffused" % colour.lower(), near=near, tht=True, **kw)

    def FET(val, g, dr, s, near=None, **kw):
        mpn = {"2N7002": ("2N7002LT1G", "N-MOSFET 60V 115mA SOT-23", "onsemi"),
               "BSS123": ("BSS123LT1G", "N-MOSFET 100V 170mA SOT-23", "onsemi"),
               "AO3400A": ("AO3400A", "N-MOSFET 30V 5.7A logic level SOT-23", "Alpha & Omega")}[val]
        return d.part("Q?", val, "Transistor_FET:" + val, FP["sot23"], {"G": g, "D": dr, "S": s}, mpn=mpn[0], mfr=mpn[2], desc=mpn[1], near=near, **kw)

    # ================================================================== POWER
    d.sheet = "power"
    d.part("J1", "DC 9-12V", "Connector:Barrel_Jack_Switch", "Connector_BarrelJack:BarrelJack_CUI_PJ-102AH_Horizontal",
           {1: GND, 2: "VIN_JACK"}, nc=[3], mpn="PJ-102AH", mfr="CUI Devices",
           desc="DC barrel jack 2.1x5.5mm horizontal THT (centre NEGATIVE, sleeve positive)", tht=True)
    d.part("F1", "1.5A PTC", "Device:Polyfuse", "Fuse:Fuse_1812_4532Metric", {1: "VIN_JACK", 2: "VIN_F"}, mpn="MF-MSMF150/24X-2",
           mfr="Bourns", desc="Resettable fuse 1.5A hold 24V 1812", near="J1")
    DS("VIN_F", "VIN_P", near="F1", val="B340A")
    d.part("D?", "SMBJ18A", "Device:D_Zener", FP["smb"], {"K": "VIN_P", "A": GND}, mpn="SMBJ18A", mfr="Littelfuse",
           desc="TVS diode 18V 600W unidirectional SMB", near="F1")
    C("10u35", "VIN_P", GND, near="F1", size="1206")
    L47("VIN_P", "VIN", near="F1")
    d.part("C?", "220u 25V", "Device:C_Polarized", FP["elec8"], {1: "VIN", 2: GND}, mpn="EEE-FK1E221P", mfr="Panasonic",
           desc="Capacitor aluminium electrolytic 220uF 25V 8x10.2mm SMD", near="F1")
    C("10u35", "VIN", GND, near="U1.3", size="1206")

    # U1: 5 V buck (feeds split-rail converter and clock/converter logic LDO)
    d.part("U1", "AP63205WU", "Regulator_Switching:AP63203WU", FP["tsot6"],
           {"FB": "+5V0", "EN": "U1_EN", "IN": "VIN", "GND": GND, "SW": "SW_5V", "BST": "U1_BST"},
           mpn="AP63205WU-7", mfr="Diodes Inc", desc="Buck regulator 5V 2A 1.1MHz TSOT-26")
    R("100K", "VIN", "U1_EN", near="U1.2")
    C("100n", "VIN", GND, near="U1.3")
    C("100n", "U1_BST", "SW_5V", near="U1.6")
    L47("SW_5V", "+5V0", near="U1.5")
    C("22u", "+5V0", GND, near="U1.1", size="1206")
    C("22u", "+5V0", GND, near="U1.1", size="1206")

    # U2: 3.3 V buck (MCU, display, relays)
    d.part("U2", "AP63203WU", "Regulator_Switching:AP63203WU", FP["tsot6"],
           {"FB": "+3V3", "EN": "U2_EN", "IN": "VIN", "GND": GND, "SW": "SW_3V3", "BST": "U2_BST"},
           mpn="AP63203WU-7", mfr="Diodes Inc", desc="Buck regulator 3.3V 2A 1.1MHz TSOT-26")
    R("100K", "VIN", "U2_EN", near="U2.2")
    C("10u35", "VIN", GND, near="U2.3", size="1206")
    C("100n", "VIN", GND, near="U2.3")
    C("100n", "U2_BST", "SW_3V3", near="U2.6")
    L47("SW_3V3", "+3V3", near="U2.5")
    C("22u", "+3V3", GND, near="U2.1", size="1206")
    C("22u", "+3V3", GND, near="U2.1", size="1206")

    # U3: +7 V / -7 V split-rail converter, forced PWM (PSP = PSN = low)
    d.part("U3", "TPS65131", "Regulator_Switching:TPS65131RGE", FP["rge"],
           {1: "SW_BST", 24: "SW_BST", 2: GND, 3: GND, 4: "U3_VIN", 5: "+5V0", 6: "+5V0", 8: "U3_VIN", 9: GND, 10: "U3_VIN",
            11: GND, 13: "SW_INV", 14: "SW_INV", 15: "-7V", 16: "U3_FBN", 17: "U3_VREF", 18: "U3_CN", 19: GND, 21: "U3_CP",
            22: "U3_FBP", 23: "+7V", 25: GND},
           nc=[7, 12, 20], mpn="TPS65131RGER", mfr="Texas Instruments", desc="Split-rail converter +/-15V 2A switch VQFN-24")
    R("100R", "+5V0", "U3_VIN", near="U3.4")
    C("100n", "U3_VIN", GND, near="U3.4")
    C("10u", "+5V0", GND, near="U3.5", size="1206")
    C("10u", "+5V0", GND, near="U3.1", size="1206")
    L47("+5V0", "SW_BST", near="U3.1")
    DS("SW_BST", "+7V", near="U3.24")
    C("10u", "+7V", GND, near="U3.23", size="1206")
    C("10u", "+7V", GND, near="U3.23", size="1206")
    C("22u", "+7V", GND, near="U3.23", size="1206")
    L47("SW_INV", GND, near="U3.13")
    DS("-7V", "SW_INV", near="U3.14")
    C("10u", "-7V", GND, near="U3.15", size="1206")
    C("10u", "-7V", GND, near="U3.15", size="1206")
    C("22u", "-7V", GND, near="U3.15", size="1206")
    R("619K", "+7V", "U3_FBP", near="U3.22")
    C("10p", "+7V", "U3_FBP", near="U3.22")
    R("130K", "U3_FBP", GND, near="U3.22")
    R("698K", "-7V", "U3_FBN", near="U3.16")
    C("10p", "-7V", "U3_FBN", near="U3.16")
    R("121K", "U3_FBN", "U3_VREF", near="U3.16")
    C("220n", "U3_VREF", GND, near="U3.17")
    C("4n7", "U3_CN", GND, near="U3.18")
    C("10n", "U3_CP", GND, near="U3.21")

    # post-filters and low-noise linear regulators
    FB("+7V", "+7V_F", near="U4.15")
    C("10u", "+7V_F", GND, near="U4.15", size="1206")
    FB("-7V", "-7V_F", near="U6.15")
    C("10u", "-7V_F", GND, near="U6.15", size="1206")
    ldo = "Regulator_Linear:TPS7A4701xRGW"
    d.part("U4", "TPS7A4701 (+5.0V)", ldo, FP["rgw"],
           {1: "+5VA", 20: "+5VA", 3: "+5VA", 6: GND, 10: GND, 7: GND, 13: "+7V_F", 14: "U4_NR", 15: "+7V_F", 16: "+7V_F", 21: GND},
           nc=[4, 5, 8, 9, 11, 12], mpn="TPS7A4701RGWR", mfr="Texas Instruments",
           desc="LDO 1A 4uVrms, pin-programmed: 1.4V + 3.2V + 0.4V = 5.0V")
    C("1u", "U4_NR", GND, near="U4.14")
    C("22u", "+5VA", GND, near="U4.1", size="1206")
    C("22u", "+5VA", GND, near="U4.20", size="1206")
    d.part("U5", "TPS7A4701 (+4.0V)", ldo, FP["rgw"],
           {1: "+4VA", 20: "+4VA", 3: "+4VA", 8: GND, 9: GND, 11: GND, 7: GND, 13: "+7V_F", 14: "U5_NR", 15: "+7V_F", 16: "+7V_F", 21: GND},
           nc=[4, 5, 6, 10, 12], mpn="TPS7A4701RGWR", mfr="Texas Instruments",
           desc="LDO 1A 4uVrms, pin-programmed: 1.4V + 1.6V + 0.8V + 0.2V = 4.0V")
    C("10u", "+7V_F", GND, near="U5.15", size="1206")
    C("1u", "U5_NR", GND, near="U5.14")
    C("22u", "+4VA", GND, near="U5.1", size="1206")
    C("22u", "+4VA", GND, near="U5.20", size="1206")
    d.part("U6", "TPS7A3301 (-5.0V)", "Regulator_Linear:TPS7A3301RGW", FP["rgw"],
           {1: "-5VA", 20: "-5VA", 3: "U6_FB", 7: GND, 13: "-7V_F", 14: "U6_NR", 15: "-7V_F", 16: "-7V_F", 21: GND},
           mpn="TPS7A3301RGWR", mfr="Texas Instruments", desc="Negative LDO 1A 16uVrms, set to -5.0V")
    R("32K4", "-5VA", "U6_FB", near="U6.3")
    C("10n", "-5VA", "U6_FB", near="U6.3")
    R("10K", "U6_FB", GND, near="U6.3")
    C("1u", "U6_NR", GND, near="U6.14")
    C("22u", "-5VA", GND, near="U6.1", size="1206")
    C("22u", "-5VA", GND, near="U6.20", size="1206")

    # U7: quiet 3.3 V for the audio clock and converter logic
    FB("+5V0", "+5V0_F", near="U7.1", size="0603")
    C("1u", "+5V0_F", GND, near="U7.1")
    d.part("U7", "LP5907-3.3", "Regulator_Linear:LP5907MFX-3.3", FP["sot235"],
           {"IN": "+5V0_F", "GND": GND, "EN": "+5V0_F", "OUT": "+3V3A"}, nc=["NC"],
           mpn="LP5907MFX-3.3/NOPB", mfr="Texas Instruments", desc="LDO 3.3V 250mA 6.5uVrms SOT-23-5")
    C("1u", "+3V3A", GND, near="U7.5")

    # U8: 48 V phantom supply: boost to 49.6 V, then capacitance multiplier with soft start and hard clamp
    d.part("U8", "LM5001", "Regulator_Switching:LM5001MA", FP["soic8"],
           {"SW": "SW_48", "VIN": "U8_VIN", "VCC": "U8_VCC", "GND": GND, "RT": "U8_RT", "FB": "U8_FB", "COMP": "U8_COMP", "EN": "U8_EN"},
           mpn="LM5001MAX/NOPB", mfr="Texas Instruments", desc="Boost/flyback regulator 75V 1A switch SOIC-8")
    R("10R", "VIN", "U8_VIN", near="U8.2")
    C("1u50", "U8_VIN", GND, near="U8.2", size="1206")
    C("1u", "U8_VCC", GND, near="U8.3")
    R("52K3", "U8_RT", GND, near="U8.5")
    d.part("L?", "47u", "Device:L", FP["l6028"], {1: "VIN", 2: "SW_48"}, mpn="SRN6028-470M", mfr="Bourns",
           desc="Inductor 47uH shielded 6x6x2.8mm Isat 1.0A", near="U8.1")
    DS("SW_48", "V50", near="U8.1", val="B1100")
    C("2u2_100", "V50", GND, near="U8.1", size="1210")
    C("2u2_100", "V50", GND, near="U8.1", size="1210")
    R("54K9", "V50", "U8_FB", near="U8.6")
    R("1K43", "U8_FB", GND, near="U8.6")
    R("73K2", "U8_COMP", "U8_CMPM", near="U8.7")
    C("2n2", "U8_CMPM", "U8_FB", near="U8.7")
    R("10K", "PH_EN", "U8_EN", near="U8.8")
    R("100K", "U8_EN", GND, near="U8.8")
    # capacitance multiplier, placed at the microphone input
    R("100R", "V50", "V50_F", near="Q1")
    CE("V50_F", GND, near="Q1")
    d.part("Q1", "MMBTA42", "Transistor_BJT:MMBTA42", FP["sot23"], {"B": "PH_BASE", "E": "+48V", "C": "V50_F"},
           mpn="MMBTA42LT1G", mfr="onsemi", desc="NPN 300V 500mA SOT-23")
    R("2K2", "V50_F", "PH_BASE", near="Q1.1", size="1206")
    CE("PH_BASE", GND, near="Q1")
    D4148("+48V", "PH_BASE", near="Q1")
    R("100R", "PH_BASE", "PH_CLAMP", near="Q2.3", size="1206")
    q2 = FET("BSS123", "PH_OFF", "PH_CLAMP", GND, near="Q1")
    R("100K", "+3V3", "PH_OFF", near=q2 + ".1")
    q5 = FET("2N7002", "PH_EN", "PH_OFF", GND, near=q2)
    R("100K", "PH_EN", GND, near=q5 + ".1")
    C("1u_100", "+48V", GND, near="Q1.2", size="1206")
    R("22K", "+48V", "LED48_A", near="Q1", size="1206")
    LED("LED48_A", GND, "Red", "WP132XID", pos=None, near=None)

    # ================================================================== MIC INPUT + PREAMP
    d.sheet = "preamp"
    d.part("J2", "MIC IN", "Connector_Audio:NC3FAAH", "Connector_Audio:Jack_XLR_Neutrik_NC3FAAH_Horizontal",
           {1: GND, 2: "XIN_HOT", 3: "XIN_COLD"}, mpn="NC3FAAH", mfr="Neutrik", desc="XLR female 3-pole horizontal PCB", tht=True)
    C("470p", "XIN_HOT", GND, near="J2.2")
    C("470p", "XIN_COLD", GND, near="J2.3")
    rel = dict(mpn="G6K-2P-Y DC3", mfr="Omron", desc="Signal relay DPDT 3V coil gold contacts THT", tht=True)
    d.part("K1", "G6K-2P 3V", "Relay:Omron_G6K-2", FP["relay"],
           {"A1": "+3V3", "A2": "RLY_BYP_D", 11: "XIN_HOT", 12: "BYP_HOT", 14: "PRE_HOT", 21: "XIN_COLD", 22: "BYP_COLD", 24: "PRE_COLD"}, **rel)
    D4148("RLY_BYP_D", "+3V3", near="K1.A1")
    R("6K81", "+48V", "PRE_HOT", near="K1.14", size="1206", tol="0.1%")
    R("6K81", "+48V", "PRE_COLD", near="K1.24", size="1206", tol="0.1%")
    R("4K99", "PRE_HOT", "PRE_COLD", near="K1.14")
    # Phantom fault protection (a charged 47 uF blocking capacitor shorted at the connector):
    #   10 R pulse resistor -> TVS to ground takes the surge -> 10 R -> Schottky clamps hold the pins inside the rails.
    #   The supply rails only ever see the small current through the second resistor.
    C("100p", "PGA_INP", "PGA_INN", near="U9.27")
    DS("PGA_INP", "+5VA", near="U9.27")
    DS("-5VA", "PGA_INP", near="U9.27")
    DS("PGA_INN", "+5VA", near="U9.26")
    DS("-5VA", "PGA_INN", near="U9.26")
    r2p = R("10R", "PGA_T_P", "PGA_INP", near="U9.27")
    r2n = R("10R", "PGA_T_N", "PGA_INN", near="U9.26")
    tp = TVS("SMAJ5.0CA", GND, "PGA_T_P", near=r2p + ".1")
    tn = TVS("SMAJ5.0CA", GND, "PGA_T_N", near=r2n + ".1")
    r1p = RMELF("10R", "PGA_C_P", "PGA_T_P", near=tp + ".1")
    r1n = RMELF("10R", "PGA_C_N", "PGA_T_N", near=tn + ".1")
    CE("PRE_HOT", "PGA_C_P", near=r1p + ".1")
    CE("PRE_COLD", "PGA_C_N", near=r1n + ".1")
    d.part("U9", "PGA2500", "Audio:PGA2500", FP["ssop28"],
           {5: "PGA_OVR_O", 6: GND, 7: GND, 8: GND, 9: "PGA_ZCEN", 10: "PGA_SDI_R", 11: "PGA_CS_R", 12: "PGA_SCLK_R",
            14: "-5VA", 15: "-5VA", 20: "-5VA", 16: "PGA_OUTN", 17: "PGA_OUTP", 18: "+5VA", 19: "+5VA",
            21: "PGA_CS22", 22: "PGA_CS21", 23: "PGA_CS12", 24: "PGA_CS11", 25: GND, 26: "PGA_INN", 27: "PGA_INP", 28: GND},
           nc=[1, 2, 3, 4, 13], mpn="PGA2500IDBR", mfr="Texas Instruments",
           desc="Digitally controlled microphone preamplifier 0/10-65dB SSOP-28")
    C("100n", "+5VA", GND, near="U9.18")
    C("10u", "+5VA", GND, near="U9.19", size="1206")
    C("100n", "-5VA", GND, near="U9.15")
    C("100n", "-5VA", GND, near="U9.20")
    C("10u", "-5VA", GND, near="U9.20", size="1206")
    C("100n", "-5VA", GND, near="U9.14")
    C("1u50", "PGA_CS11", "PGA_CS12", near="U9.24", size="1206")
    C("1u50", "PGA_CS21", "PGA_CS22", near="U9.22", size="1206")
    R("10K", "+3V3", "PGA_ZCEN", near="U9.9")
    R("100R", "PGA_SDI", "PGA_SDI_R", near="U9.10")
    R("100R", "PGA_CS", "PGA_CS_R", near="U9.11")
    R("100R", "PGA_SCLK", "PGA_SCLK_R", near="U9.12")
    R("1K", "PGA_OVR_O", "PGA_OVR", near="U9.5")

    # ADC driver: fully differential, gain 0.482, output common mode = ADC VCOM (1.95 V)
    d.part("U10", "OPA1632", "vtp:OPA1632", FP["soic8"],
           {1: "FDA_INN", 2: "VOCM", 3: "+5VA", 4: "FDA_OUTP", 5: "FDA_OUTN", 6: "-5VA", 7: "+5VA", 8: "FDA_INP"},
           mpn="OPA1632DR", mfr="Texas Instruments", desc="Fully differential audio amplifier SOIC-8")
    R("560R", "PGA_OUTP", "FDA_INP", near="U10.8", tol="0.1%")
    R("560R", "PGA_OUTN", "FDA_INN", near="U10.1", tol="0.1%")
    R("270R", "FDA_OUTN", "FDA_INP", near="U10.8", tol="0.1%")
    C("1n", "FDA_OUTN", "FDA_INP", near="U10.8")
    R("270R", "FDA_OUTP", "FDA_INN", near="U10.1", tol="0.1%")
    C("1n", "FDA_OUTP", "FDA_INN", near="U10.1")
    C("100n", "+5VA", GND, near="U10.3")
    C("100n", "-5VA", GND, near="U10.6")
    R("40R2", "FDA_OUTP", "ADC_LP", near="U12.11")
    R("40R2", "FDA_OUTN", "ADC_LN", near="U12.10")
    C("2n7", "ADC_LP", "ADC_LN", near="U12.10")
    R("40R2", "FDA_OUTP", "ADC_RP", near="U12.3")
    R("40R2", "FDA_OUTN", "ADC_RN", near="U12.2")
    C("2n7", "ADC_RP", "ADC_RN", near="U12.2")
    opa = dict(mpn="OPA1612AIDR", mfr="Texas Instruments", desc="Dual audio op amp 1.1nV/rtHz SOIC-8")
    d.part("U11", "OPA1612", "Amplifier_Operational:OPA1612AxD", FP["soic8"],
           {3: "VCOM_F", 2: "VCOM_BUF", 1: "VCOM_BUF", 5: GND, 6: "U11B_O", 7: "U11B_O", 4: "-5VA", 8: "+5VA"}, **opa)
    R("1K", "ADC_VCOML", "VCOM_F", near="U11.3")
    C("1u", "VCOM_F", GND, near="U11.3")
    R("47R", "VCOM_BUF", "VOCM", near="U10.2")
    C("100n", "VOCM", GND, near="U10.2")
    C("100n", "+5VA", GND, near="U11.8")
    C("100n", "-5VA", GND, near="U11.4")

    # ================================================================== ADC + CLOCK
    d.sheet = "adc"
    d.part("U12", "PCM4220", "vtp:PCM4220", "Package_QFP:TQFP-48_7x7mm_P0.5mm",
           {"AGND": GND, "DGND": GND, 2: "ADC_RN", 3: "ADC_RP", 4: "+4VA", 9: "+4VA", 10: "ADC_LN", 11: "ADC_LP",
            13: "ADC_VCOML", 14: GND, 15: "ADC_VREFL", 16: "+3V3A", 17: GND, 18: GND, 19: "ADC_FS0", 20: GND, 21: "ADC_DF",
            25: GND, 26: GND, 31: "+3V3A", 32: "ADC_DATA_O", 33: "ADC_BCK_O", 34: "ADC_LRCK_O", 35: "ADC_MCKI", 36: "ADC_RST",
            37: "ADC_OVFL", 38: "ADC_OVFR", 39: GND, 41: GND, 42: GND, 43: GND, 44: "+3V3A", 46: "ADC_VREFR", 47: GND, 48: "ADC_VCOMR"},
           nc=[27, 28, 29], mpn="PCM4220PFBR", mfr="Texas Instruments",
           desc="Audio ADC 24-bit 123dB, hardware configured, TQFP-48")
    C("100n", "+4VA", GND, near="U12.4")
    C("10u", "+4VA", GND, near="U12.4", size="1206")
    C("100n", "+4VA", GND, near="U12.9")
    C("10u", "+4VA", GND, near="U12.9", size="1206")
    C("100n", "+3V3A", GND, near="U12.31")
    C("10u", "+3V3A", GND, near="U12.31", size="1206")
    C("100n", "ADC_VREFL", GND, near="U12.15")
    CT("ADC_VREFL", GND, near="U12.15")
    C("100n", "ADC_VREFR", GND, near="U12.46")
    CT("ADC_VREFR", GND, near="U12.46")
    C("100n", "ADC_VCOML", GND, near="U12.13")
    C("100n", "ADC_VCOMR", GND, near="U12.48")
    R("10K", "+3V3A", "ADC_DF", near="U12.21")
    R("10K", "+3V3A", "ADC_FS0", near="U12.19")
    R("10K", "ADC_RST", GND, near="U12.36")
    R("33R", "ADC_DATA_O", "I2S_SDI", near="U12.32")
    R("33R", "ADC_BCK_O", "I2S_BCK", near="U12.33")
    R("33R", "ADC_LRCK_O", "I2S_LRCK", near="U12.34")
    FB("+3V3A", "+3V3_OSC", near="Y1.4", size="0603")
    C("100n", "+3V3_OSC", GND, near="Y1.4")
    C("1u", "+3V3_OSC", GND, near="Y1.4")
    d.part("Y1", "12.288MHz", "Oscillator:ASE-xxxMHz", "Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",
           {"EN": "+3V3_OSC", "GND": GND, "OUT": "MCLK_OSC", "Vdd": "+3V3_OSC"}, mpn="ASE-12.288MHZ-LC-T", mfr="Abracon",
           desc="Crystal oscillator 12.288MHz 3.3V CMOS 3.2x2.5mm")
    R("33R", "MCLK_OSC", "ADC_MCKI", near="Y1.3")
    R("33R", "MCLK_OSC", "DAC_SCK", near="Y1.3")
    R("33R", "MCLK_OSC", "MCU_CLK", near="Y1.3")

    # ================================================================== DAC + OUTPUT
    d.sheet = "dac"
    FB("+5VA", "+5VA_DAC", near="U13.23", size="0603")
    d.part("U13", "PCM1794A", "Audio:PCM1794A", FP["ssop28"],
           {"MONO": GND, "CHSL": "DAC_CHSL", "DEM": GND, "LRCK": "I2S_LRCK", "DATA": "DAC_DATA_R", "BCK": "I2S_BCK", "SCK": "DAC_SCK",
            "DGND": GND, "VDD": "+3V3A", "MUTE": "DAC_MUTE", "FMT0": GND, "FMT1": GND, 14: "DAC_RST", "VCC2R": "+5VA_DAC",
            "AGND3R": GND, "IOUTR+": "DAC_IRP", "IOUTR-": "DAC_IRN", "AGND1": GND, "IREF": "DAC_IREF", "VCOMR": "DAC_VCOMR",
            "VCOML": "DAC_VCOML", "VCC1": "+5VA_DAC", "AGND2": GND, "IOUTL+": "DAC_ILP", "IOUTL-": "DAC_ILN", "AGND3L": GND,
            "VCC2L": "+5VA_DAC"},
           nc=["ZERO"], mpn="PCM1794ADBR", mfr="Texas Instruments", desc="Audio DAC 24-bit current output 127dB SSOP-28")
    C("100n", "+5VA_DAC", GND, near="U13.23")
    C("10u", "+5VA_DAC", GND, near="U13.23", size="1206")
    C("100n", "+5VA_DAC", GND, near="U13.28")
    C("100n", "+5VA_DAC", GND, near="U13.15")
    C("100n", "+3V3A", GND, near="U13.9")
    C("10u", "+3V3A", GND, near="U13.9", size="1206")
    R("10K", "DAC_IREF", GND, near="U13.20", tol="0.1%")
    CT("DAC_VCOMR", GND, near="U13.21")
    CT("DAC_VCOML", GND, near="U13.22")
    R("10K", "+3V3A", "DAC_CHSL", near="U13.2")
    R("10K", "+3V3A", "DAC_MUTE", near="U13.10")
    R("10K", "DAC_RST", GND, near="U13.14")
    R("33R", "I2S_SDO", "DAC_DATA_R", near="U13.5")
    # current-to-voltage converters (one per DAC output pin)
    d.part("U14", "OPA1612", "Amplifier_Operational:OPA1612AxD", FP["soic8"],
           {2: "DAC_ILP", 3: GND, 1: "IV_LP", 6: "DAC_ILN", 5: GND, 7: "IV_LN", 4: "-5VA", 8: "+5VA"}, **opa)
    d.part("U15", "OPA1612", "Amplifier_Operational:OPA1612AxD", FP["soic8"],
           {2: "DAC_IRP", 3: GND, 1: "IV_RP", 6: "DAC_IRN", 5: GND, 7: "IV_RN", 4: "-5VA", 8: "+5VA"}, **opa)
    for u, pairs in (("U14", (("DAC_ILP", "IV_LP", 2), ("DAC_ILN", "IV_LN", 6))), ("U15", (("DAC_IRP", "IV_RP", 2), ("DAC_IRN", "IV_RN", 6)))):
        for inn, out, pin in pairs:
            R("330R", inn, out, near="%s.%d" % (u, pin), tol="0.1%")
            C("3n3", inn, out, near="%s.%d" % (u, pin))
        C("100n", "+5VA", GND, near=u + ".8")
        C("100n", "-5VA", GND, near=u + ".4")
    # summing differential stage -> balanced output
    d.part("U16", "OPA1612", "Amplifier_Operational:OPA1612AxD", FP["soic8"],
           {2: "SUMH_N", 3: "SUMH_P", 1: "OUT_HOT_A", 6: "SUMC_N", 5: "SUMC_P", 7: "OUT_COLD_A", 4: "-5VA", 8: "+5VA"}, **opa)
    for a, b, n, p, out, pn, pp in (("IV_LN", "IV_RN", "SUMH_N", "SUMH_P", "OUT_HOT_A", 2, 3), ("IV_LP", "IV_RP", "SUMC_N", "SUMC_P", "OUT_COLD_A", 6, 5)):
        other = ("IV_LP", "IV_RP") if a == "IV_LN" else ("IV_LN", "IV_RN")
        R("1K5", a, n, near="U16.%d" % pn, tol="0.1%")
        R("1K5", b, n, near="U16.%d" % pn, tol="0.1%")
        R("1K", n, out, near="U16.%d" % pn, tol="0.1%")
        C("2n2", n, out, near="U16.%d" % pn)
        R("1K5", other[0], p, near="U16.%d" % pp, tol="0.1%")
        R("1K5", other[1], p, near="U16.%d" % pp, tol="0.1%")
        R("1K", p, GND, near="U16.%d" % pp, tol="0.1%")
        C("2n2", p, GND, near="U16.%d" % pp)
    C("100n", "+5VA", GND, near="U16.8")
    C("100n", "-5VA", GND, near="U16.4")
    C("10u", "+5VA", GND, near="U16.8", size="1206")
    C("10u", "-5VA", GND, near="U16.4", size="1206")
    R("47R", "OUT_HOT_A", "OUT_HOT_B", near="U16.1")
    R("47R", "OUT_COLD_A", "OUT_COLD_B", near="U16.7")
    # Output fault protection (mixer phantom on the output, then a short): low-capacitance steering diodes into
    # two suppressors to ground, held reverse biased from the rails so they add no distortion in normal use.
    D4148("OUT_HOT_B", "CLAMP_P", near="K2.14")
    D4148("OUT_COLD_B", "CLAMP_P", near="K2.24")
    D4148("CLAMP_N", "OUT_HOT_B", near="K2.14")
    D4148("CLAMP_N", "OUT_COLD_B", near="K2.24")
    tvp = TVS("SMAJ6.5A", GND, "CLAMP_P", near="K2.24")
    tvn = TVS("SMAJ6.5A", "CLAMP_N", GND, near="K2.24")
    R("10K", "+5VA", "CLAMP_P", near=tvp + ".1")
    R("10K", "-5VA", "CLAMP_N", near=tvn + ".2")
    R("1K2", "OUT_HOT_B", "PAD_HOT", near="K2.12")
    R("1K2", "OUT_COLD_B", "PAD_COLD", near="K2.22")
    R("82R", "PAD_HOT", "PAD_COLD", near="K2.12")
    d.part("K2", "G6K-2P 3V", "Relay:Omron_G6K-2", FP["relay"],
           {"A1": "+3V3", "A2": "RLY_LVL_D", 11: "LVL_HOT", 12: "PAD_HOT", 14: "OUT_HOT_B", 21: "LVL_COLD", 22: "PAD_COLD", 24: "OUT_COLD_B"}, **rel)
    D4148("RLY_LVL_D", "+3V3", near="K2.A1")
    CE("DCB_HOT", "LVL_HOT", near="K3.14")
    CE("DCB_COLD", "LVL_COLD", near="K3.24")
    R("100K", "DCB_HOT", GND, near="K3.14")
    R("100K", "DCB_COLD", GND, near="K3.24")
    d.part("K3", "G6K-2P 3V", "Relay:Omron_G6K-2", FP["relay"],
           {"A1": "+3V3", "A2": "RLY_BYP_D", 11: "XOUT_HOT", 12: "BYP_HOT", 14: "DCB_HOT", 21: "XOUT_COLD", 22: "BYP_COLD", 24: "DCB_COLD"}, **rel)
    D4148("RLY_BYP_D", "+3V3", near="K3.A1")
    d.part("J3", "MIC/LINE OUT", "Connector_Audio:NC3MAAH", "Connector_Audio:Jack_XLR_Neutrik_NC3MAAH_Horizontal",
           {1: GND, 2: "XOUT_HOT", 3: "XOUT_COLD", "G": GND}, mpn="NC3MAAH", mfr="Neutrik", desc="XLR male 3-pole horizontal PCB", tht=True)
    C("470p", "XOUT_HOT", GND, near="J3.2")
    C("470p", "XOUT_COLD", GND, near="J3.3")
    q3 = FET("AO3400A", "RLY_BYP_G", "RLY_BYP_D", GND, near="K3.A2")
    R("100R", "RLY_BYP", "RLY_BYP_G", near=q3 + ".1")
    R("100K", "RLY_BYP_G", GND, near=q3 + ".1")
    q4 = FET("AO3400A", "RLY_LVL_G", "RLY_LVL_D", GND, near="K2.A2")
    R("100R", "RLY_LVL", "RLY_LVL_G", near=q4 + ".1")
    R("100K", "RLY_LVL_G", GND, near=q4 + ".1")

    # ================================================================== MCU + UI + USB
    d.sheet = "mcu"
    mcu = {"VDD": "+3V3", "VSS": GND, "VDDA": "+3V3_MCUA", "VSSA": GND, "VREF+": "+3V3_MCUA", "VBAT": "+3V3",
           48: "VCAP1", 73: "VCAP2", "NRST": "NRST", "BOOT0": "BOOT0",
           "PE3": "I2S_SDI", "PE4": "I2S_LRCK", "PE5": "I2S_BCK", "PE6": "I2S_SDO", "PH0": "MCU_CLK",
           "PC0": "ADC_OVFL", "PC1": "ADC_OVFR", "PA0": "VIN_SENSE", "PA2": "UART_TX", "PA3": "UART_RX",
           "PB0": "ADC_RST", "PB1": "ADC_FS0", "PB2": "DAC_RST", "PE7": "DAC_MUTE", "PE8": "DAC_CHSL",
           "PE10": "PGA_OVR", "PE11": "PGA_CS", "PE12": "PGA_SCLK", "PE14": "PGA_SDI",
           "PD8": "LED_FLAT", "PD9": "LED_TUNE", "PD10": "LED_SHARP", "PD11": "ENC_SW", "PD12": "ENC_A", "PD13": "ENC_B",
           "PD14": "LED_ACTIVE", "PD15": "LED_CLIP", "PC6": "FOOTSW", "PC7": "PH_EN", "PC9": "RLY_BYP", "PA8": "RLY_LVL",
           "PA9": "USB_VSENSE", "PA11": "USB_DM", "PA12": "USB_DP", "PA13": "SWDIO", "PA14": "SWCLK", "PB3": "SWO",
           "PB8": "I2C_SCL", "PB9": "I2C_SDA"}
    mcu_nc = ["PE2", "PC13", "PC14", "PC15", "PH1", "PC2_C", "PC3_C", "PA1", "PA4", "PA5", "PA6", "PA7", "PC4", "PC5",
              "PE9", "PE13", "PE15", "PB10", "PB11", "PB12", "PB13", "PB14", "PB15", "PC8", "PA10", "PA15", "PC10", "PC11",
              "PC12", "PD0", "PD1", "PD2", "PD3", "PD4", "PD5", "PD6", "PD7", "PB4", "PB5", "PB6", "PB7", "PE0", "PE1"]
    d.part("U17", "STM32H743VIT6", "MCU_ST_STM32H7:STM32H743VITx", "Package_QFP:LQFP-100_14x14mm_P0.5mm", mcu, nc=mcu_nc,
           mpn="STM32H743VIT6", mfr="STMicroelectronics", desc="MCU Cortex-M7 480MHz 2MB flash LQFP-100")
    for pin in (11, 27, 50, 75, 100):
        C("100n", "+3V3", GND, near="U17.%d" % pin)
    C("4u7", "+3V3", GND, near="U17.50", size="0805")
    C("4u7", "+3V3", GND, near="U17.100", size="0805")
    C("100n", "+3V3", GND, near="U17.6")
    FB("+3V3", "+3V3_MCUA", near="U17.21", size="0603")
    C("1u", "+3V3_MCUA", GND, near="U17.21")
    C("100n", "+3V3_MCUA", GND, near="U17.21")
    C("100n", "+3V3_MCUA", GND, near="U17.20")
    C("2u2", "VCAP1", GND, near="U17.48")
    C("2u2", "VCAP2", GND, near="U17.73")
    C("100n", "NRST", GND, near="U17.14")
    R("10K", "BOOT0", GND, near="U17.94")
    sw = dict(mpn="TL3342F160QG", mfr="E-Switch", desc="Tactile switch SMD 5.2x5.2mm 160gf")
    d.part("SW2", "RESET", "Switch:SW_Push", "Button_Switch_SMD:SW_SPST_TL3342", {1: "NRST", 2: GND}, **sw)
    d.part("SW3", "BOOT", "Switch:SW_Push", "Button_Switch_SMD:SW_SPST_TL3342", {1: "BOOT0", 2: "+3V3"}, **sw)
    R("100K", "VIN", "VIN_SENSE", near="U17.22")
    R("15K", "VIN_SENSE", GND, near="U17.22")
    C("100n", "VIN_SENSE", GND, near="U17.22")
    # display
    d.part("J4", "OLED", "Connector_Generic:Conn_01x04", "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
           {1: GND, 2: "+3V3", 3: "I2C_SCL", 4: "I2C_SDA"}, mpn="PPTC041LFBN-RC", mfr="Sullins",
           desc="Socket 1x4 2.54mm for 0.96in SSD1306 I2C OLED module (pin order GND, VCC, SCL, SDA)", tht=True)
    R("2K2", "+3V3", "I2C_SCL", near="J4.3")
    R("2K2", "+3V3", "I2C_SDA", near="J4.4")
    C("100n", "+3V3", GND, near="J4.2")
    # encoder
    d.part("SW1", "ENCODER", "Device:RotaryEncoder_Switch_MP", "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm",
           {"A": "ENC_A_R", "B": "ENC_B_R", "C": GND, "S1": "ENC_SW_R", "S2": GND, "MP": GND}, mpn="EC11E15244G1", mfr="Alps Alpine",
           desc="Rotary encoder 30 detents 15 pulses with push switch, 20mm shaft", tht=True)
    for raw, net in (("ENC_A_R", "ENC_A"), ("ENC_B_R", "ENC_B"), ("ENC_SW_R", "ENC_SW")):
        R("10K", "+3V3", raw, near="SW1")
        R("10K", raw, net, near="SW1")
        C("10n", net, GND, near="SW1")
    # footswitch
    d.part("J5", "FOOTSWITCH", "Connector_Generic:Conn_01x02", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
           {1: "FSW_R", 2: GND}, mpn="B2B-XH-A(LF)(SN)", mfr="JST", desc="Header 2-pin 2.5mm for momentary footswitch", tht=True)
    R("10K", "+3V3", "FSW_R", near="J5.1")
    R("10K", "FSW_R", "FOOTSW", near="J5.1")
    C("100n", "FOOTSW", GND, near="J5.1")
    # indicators
    for net, colour, mpn in (("LED_ACTIVE", "Green", "WP132XGD"), ("LED_CLIP", "Red", "WP132XID"), ("LED_FLAT", "Yellow", "WP132XYD"),
                             ("LED_TUNE", "Green", "WP132XGD"), ("LED_SHARP", "Yellow", "WP132XYD")):
        a = net + "_A"
        led = LED(a, GND, colour, mpn)
        R("180R", net, a, near=led)
    # USB-C (device, full speed: firmware update)
    d.part("J6", "USB-C", "Connector:USB_C_Receptacle_USB2.0_16P", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
           {"VBUS": "USB_VBUS", "GND": GND, "CC1": "USB_CC1", "CC2": "USB_CC2", "D+": "USB_DP", "D-": "USB_DM", "SHIELD": GND},
           nc=["SBU1", "SBU2"], mpn="USB4105-GF-A", mfr="GCT", desc="USB Type-C receptacle USB 2.0 16-pin top mount")
    R("5K1", "USB_CC1", GND, near="J6.A5")
    R("5K1", "USB_CC2", GND, near="J6.B5")
    d.part("U18", "USBLC6-2SC6", "Power_Protection:USBLC6-2SC6", FP["sot236"],
           {1: "USB_DM", 6: "USB_DM", 3: "USB_DP", 4: "USB_DP", 2: GND, 5: "USB_VBUS"},
           mpn="USBLC6-2SC6", mfr="STMicroelectronics", desc="USB ESD protection SOT-23-6")
    C("100n", "USB_VBUS", GND, near="U18.5")
    R("10K", "USB_VBUS", "USB_VSENSE", near="U18.5")
    R("20K", "USB_VSENSE", GND, near="U18.5")
    # debug
    d.part("J7", "SWD", "Connector_Generic:Conn_02x05_Odd_Even", "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD",
           {1: "+3V3", 2: "SWDIO", 3: GND, 4: "SWCLK", 5: GND, 6: "SWO", 9: GND, 10: "NRST"}, nc=[7, 8],
           mpn="FTSH-105-01-L-DV-K", mfr="Samtec", desc="Cortex debug header 2x5 1.27mm SMD")
    d.part("J8", "UART", "Connector_Generic:Conn_01x04", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
           {1: "+3V3", 2: "UART_TX", 3: "UART_RX", 4: GND}, mpn="PREC004SAAN-RC", mfr="Sullins",
           desc="Header 1x4 2.54mm, debug UART / MIDI expansion", tht=True)

    # ================================================================== test points, mechanics
    d.sheet = "mech"
    for net in ("VIN", "+5V0", "+3V3", "+7V", "-7V", "+5VA", "-5VA", "+4VA", "+3V3A", "+48V", "MCLK_OSC", "I2S_BCK", "I2S_LRCK",
                "I2S_SDI", "I2S_SDO"):
        TP(net, net)
    TP(GND, "GND")
    TP(GND, "GND")
    for i in range(1, 5):
        d.part("H%d" % i, "M3", "Mechanical:MountingHole_Pad", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", {1: GND},
               desc="Mounting hole M3, plated, tied to ground", dnp=True)
    return d


if __name__ == "__main__":
    d = build()
    nm = d.check()
    for w in d.warnings:
        print("warn:", w)
    for e in d.errors:
        print("ERROR:", e)
    print("%d parts, %d nets, %d errors, %d warnings" % (len(d.parts), len(nm), len(d.errors), len(d.warnings)))
