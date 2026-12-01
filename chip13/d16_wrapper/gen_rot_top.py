"""Build the D16 wrapper rot_top (1110 x 1110, canonical NW frame).

Run:  GDS=<their gds> IFACE=<D16_A_interface.yaml> OUT=<rot_top.gds> klayout -b -r gen_rot_top.py

The participant macro top_pd_min_logiconly_qspi_areaopt2 is not modified.
It is placed as one instance rotated 180 deg at (1110, 968.615), so it
occupies (159.305, 0)-(1110, 968.615) and its pins face the W and N pads.
The integration flow rotates SE blocks by 180 deg, so in the chip the macro
ends up exactly as it was drawn.

Wrapper content (all in the top cell rot_top):
  * PR boundary 0/0 = (0,0)-(1110,1110)
  * every interface terminal rectangle (Metal2, 1 um deep) + a 36/10 label
  * pad controls tied straight to VDD/VSS rails (same method as A13):
      output pads (bi_t): OE=VDD, IE/PU/PD/CS/SL/PDRV0/PDRV1=VSS, _IN = labelled stub
      input pads on bi_t: IE=VDD, OE/A/PU/PD/CS/SL/PDRV0/PDRV1=VSS
      in_c / in_s pads:   PU=PD=VSS
  * signals: W side  M2 stub -> M4 column -> M3 lane into the macro's M3 pin
             N side  M2 stub -> M4 row    -> M2 drop into the macro's M2 pin
  * power: macro M5 stripes extended into the W channel, joined by M4 buses;
           VDD pad (W12) -> M5 plate; VSS pad (N07) -> M5 strap -> VSS bus
"""
import os
import json
import yaml
import pya

DBU = 0.001
BLOCK = 1110.0
MACRO = "top_pd_min_logiconly_qspi_areaopt2"
TOP = os.environ.get("TOPNAME", "rot_top")
MW, MH = 950.695, 968.615
MX0 = BLOCK - MW                     # 159.305 macro left edge (wrapper)
L = {"M1": (34, 0), "M2": (36, 0), "M3": (42, 0), "M4": (46, 0), "M5": (81, 0),
     "V1": (35, 0), "V2": (38, 0), "V3": (40, 0), "V4": (41, 0), "PR": (0, 0),
     "M2T": (36, 10)}
METAL = {2: "M2", 3: "M3", 4: "M4", 5: "M5"}
VIA = {2: "V2", 3: "V3", 4: "V4"}          # via between metal n and n+1
VCUT, VSP = 0.26, 0.28
PAD = {2: 0.42, 3: 0.42, 4: 0.42, 5: 0.62}  # landing pad per metal (M5 = top metal 0.44 min)

# ---------------------------------------------------------------- geometry
SIG_W = 0.40          # M3 lanes / M2 drops
COL_W = 0.50          # M4 columns / rows
TIE_VSS_X, TIE_VDD_X = 6.0, 10.0          # W-side tie buses (M3, 1 um)
TIE_W = 1.0
N_TIE_VSS_Y, N_TIE_VDD_Y = 1103.0, 1099.0  # N-side tie buses (M3, 1 um)
N_TIE_X1 = 612.0
PWR_VDD = (140.0, 146.0)                  # W-side M4 power buses
PWR_VSS = (149.0, 155.0)
EXT_X1 = 167.5                            # M5 stripe extensions overlap the macro stripe end (166.4)
COL_X0, COL_DX = 30.0, 6.0                # W-side signal columns (M4)
ROW_Y0, ROW_DY = 1050.0, 6.0              # N-side signal rows (M4)

# macro M5 stripes (raw y lower edge, net) -> verified by connectivity
STRIPES = [(31.53, "VDD"), (34.83, "VSS"), (184.71, "VDD"), (188.01, "VSS"), (337.89, "VDD"),
           (341.19, "VSS"), (491.07, "VDD"), (494.37, "VSS"), (644.25, "VDD"), (647.55, "VSS"),
           (797.43, "VDD"), (800.73, "VSS"), (950.61, "VDD")]
STRIPE_W = 1.6

# macro pins (raw label positions, from the GDS)
PINS_E = {"rst_ni": 20.44, "qspi_sclk_o": 304.92, "qspi_cs_n_o": 346.36, "qspi_io_oe_o": 353.08,
          "qspi_io_o[1]": 375.48, "uart_tx_en_o": 381.08, "qspi_io_o[0]": 385.56,
          "qspi_io_o[2]": 386.68, "qspi_io_o[3]": 388.92, "uart_tx_o": 420.28}     # M3, raw x 950.135..950.695
PINS_S = {"uart_rx_i": 1.4, "clk_i": 70.84, "qspi_io_i[1]": 481.88, "qspi_io_i[0]": 554.68,
          "qspi_io_i[2]": 588.28, "qspi_io_i[3]": 621.88}                          # M2, raw y 0..0.56
INPUT_PADS = {"rst_ni", "clk_i", "uart_rx_i"}             # in_c / in_s
BIDIR_INPUTS = {"qspi_io_i[0]", "qspi_io_i[1]", "qspi_io_i[2]", "qspi_io_i[3]"}


def snap(v):
    return round(v / 0.005) * 0.005


class Wrap:
    def __init__(self, ly, top):
        self.ly, self.top = ly, top
        self.shapes = []          # (layer, net, DBox) for the self-check

    def box(self, layer, net, x0, y0, x1, y1):
        b = pya.DBox(snap(min(x0, x1)), snap(min(y0, y1)), snap(max(x0, x1)), snap(max(y0, y1)))
        self.top.shapes(self.ly.layer(*L[layer])).insert(b)
        self.shapes.append((layer, net, b))

    def hwire(self, layer, net, x0, x1, y, w):
        self.box(layer, net, min(x0, x1), y - w / 2, max(x0, x1), y + w / 2)

    def vwire(self, layer, net, x, y0, y1, w):
        self.box(layer, net, x - w / 2, min(y0, y1), x + w / 2, max(y0, y1))

    def via(self, net, lo, x, y):
        x, y = snap(x), snap(y)
        for m in (lo, lo + 1):
            p = PAD[m] / 2
            self.box(METAL[m], net, x - p, y - p, x + p, y + p)
        h = VCUT / 2
        self.box(VIA[lo], net, x - h, y - h, x + h, y + h)

    def stack(self, net, x, y, lo, hi):
        a, b = min(lo, hi), max(lo, hi)
        for m in range(a, b):
            self.via(net, m, x, y)

    def via_array(self, net, lo, x0, y0, x1, y1):
        """cut array inside (x0,y0)-(x1,y1); metals are drawn separately."""
        p = VCUT + 0.40          # Vx.2b: arrays of 4x4 or more need >= 0.36 um cut spacing
        enc = 0.2 if lo + 1 == 5 else 0.12
        nx = int((x1 - x0 - 2 * enc - VCUT) // p) + 1
        ny = int((y1 - y0 - 2 * enc - VCUT) // p) + 1
        ox = snap(x0 + (x1 - x0 - (nx - 1) * p) / 2)
        oy = snap(y0 + (y1 - y0 - (ny - 1) * p) / 2)
        for i in range(nx):
            for j in range(ny):
                cx, cy = ox + i * p, oy + j * p
                self.box(VIA[lo], net, cx - VCUT / 2, cy - VCUT / 2, cx + VCUT / 2, cy + VCUT / 2)

    def label(self, text, x, y):
        self.top.shapes(self.ly.layer(*L["M2T"])).insert(pya.DText(text, snap(x), snap(y)))


def main():
    ly = pya.Layout()
    ly.dbu = DBU
    ly.read(os.environ["GDS"])
    macro = ly.cell(MACRO)
    assert macro is not None and len(ly.top_cells()) == 1
    top = ly.create_cell(TOP)
    top.insert(pya.DCellInstArray(macro.cell_index(), pya.DTrans(pya.DTrans.R180, pya.DVector(BLOCK, MH))))
    top.shapes(ly.layer(*L["PR"])).insert(pya.DBox(0, 0, BLOCK, BLOCK))
    w = Wrap(ly, top)

    iface = yaml.safe_load(open(os.environ["IFACE"]))["pins"]
    by_user = {}
    for p in iface:
        by_user.setdefault(p["user_pin_name"], []).append(p)

    def rects(p):
        return [[v / 200.0 for v in r["translated_user"]] for r in p["rectangles"]]

    # ------------------------------------------------ tie buses (M3)
    w.vwire("M3", "VSS", TIE_VSS_X, 3.0, N_TIE_VSS_Y + TIE_W / 2, TIE_W)
    w.vwire("M3", "VDD", TIE_VDD_X, 3.0, N_TIE_VDD_Y + TIE_W / 2, TIE_W)
    w.hwire("M3", "VSS", TIE_VSS_X - TIE_W / 2, N_TIE_X1, N_TIE_VSS_Y, TIE_W)
    w.hwire("M3", "VDD", TIE_VDD_X - TIE_W / 2, N_TIE_X1, N_TIE_VDD_Y, TIE_W)

    # ------------------------------------------------ power: stripe extensions + M4 buses
    w.vwire("M4", "VDD", sum(PWR_VDD) / 2, 16.0, 940.0, PWR_VDD[1] - PWR_VDD[0])
    w.vwire("M4", "VSS", sum(PWR_VSS) / 2, 160.0, 1042.0, PWR_VSS[1] - PWR_VSS[0])
    for ry, net in STRIPES:
        y0 = MH - (ry + STRIPE_W)
        y1 = MH - ry
        yc = (y0 + y1) / 2
        x0 = TIE_VSS_X - 0.5 if net == "VSS" else TIE_VDD_X - 0.5
        w.box("M5", net, x0, y0, EXT_X1, y1)
        bus = PWR_VSS if net == "VSS" else PWR_VDD
        w.via_array(net, 4, bus[0], y0, bus[1], y1)
        tx = TIE_VSS_X if net == "VSS" else TIE_VDD_X
        if y1 > 80:                         # bottom VDD stripe is joined to the pad plate instead
            w.stack(net, tx, yc, 3, 5)

    # ------------------------------------------------ VDD pad (W12): M2 plate -> M5 plate
    vdd = rects(by_user["VDD"][0])
    ylo, yhi = min(r[1] for r in vdd), max(r[3] for r in vdd)
    for r in vdd:
        w.box("M2", "VDD", 0.0, r[1], 1.0, r[3])
    w.box("M2", "VDD", 0.0, ylo, 5.0, yhi)
    w.box("M3", "VDD", 1.5, 20.5, 4.5, 74.5)
    w.box("M4", "VDD", 1.5, 20.5, 4.5, 74.5)
    w.via_array("VDD", 2, 1.5, 20.5, 4.5, 74.5)
    w.via_array("VDD", 3, 1.5, 20.5, 4.5, 74.5)
    w.via_array("VDD", 4, 1.5, 20.5, 4.5, 74.5)
    bot = MH - (950.61 + STRIPE_W)                       # 16.405
    w.box("M5", "VDD", 1.0, bot, PWR_VDD[1] + 0.5, 75.0)  # plate, merges the bottom VDD stripe ext
    w.via_array("VDD", 4, PWR_VDD[0], 20.0, PWR_VDD[1], 75.0)
    w.stack("VDD", TIE_VDD_X, 50.0, 3, 5)                 # tie bus <- plate
    for r in vdd:
        w.label("VDD", (r[0] + r[2]) / 2, (r[1] + r[3]) / 2)

    # ------------------------------------------------ VSS pad (N07): M2 plate -> M5 strap -> VSS bus
    vss = rects(by_user["VSS"][0])
    xlo, xhi = min(r[0] for r in vss), max(r[2] for r in vss)
    for r in vss:
        w.box("M2", "VSS", r[0], 1109.0, r[2], 1110.0)
    w.box("M2", "VSS", xlo, 1104.0, xhi, 1110.0)
    for m in ("M3", "M4"):
        w.box(m, "VSS", xlo + 1.0, 1104.5, xhi - 1.0, 1108.5)
    for lo in (2, 3, 4):
        w.via_array("VSS", lo, xlo + 1.0, 1104.5, xhi - 1.0, 1108.5)
    w.box("M5", "VSS", xlo, 1095.0, xhi, 1109.0)
    w.box("M5", "VSS", PWR_VSS[0], 1095.0, xlo + 1.0, 1103.0)        # strap west
    w.box("M5", "VSS", PWR_VSS[0], 1036.0, PWR_VSS[1], 1103.0)       # down to the bus top
    w.via_array("VSS", 4, PWR_VSS[0], 1036.0, PWR_VSS[1], 1042.0)
    for r in vss:
        w.label("VSS", (r[0] + r[2]) / 2, (r[1] + r[3]) / 2)

    # ------------------------------------------------ signal pads
    w_side = [p for p in iface if p["physical_pad_slot"].startswith("W") and p["user_pin_name"] != "VDD"]
    n_side = [p for p in iface if p["physical_pad_slot"].startswith("N") and p["user_pin_name"] != "VSS"]
    slots_w = sorted({p["physical_pad_slot"] for p in w_side})
    slots_n = sorted({p["physical_pad_slot"] for p in n_side})
    report = {"ties": {"VDD": 0, "VSS": 0}, "signals": {}, "floating": [], "alias": {"VDD": "VDD", "VSS": "VSS"}}

    def tie_value(user, term):
        if user in INPUT_PADS:
            return "VSS"                                   # PU / PD
        if user in BIDIR_INPUTS:
            return "VDD" if term == "IE" else "VSS"        # OE, A, PU, PD, CS, SL, PDRV* low
        return "VDD" if term == "OE" else "VSS"             # outputs

    def signal_term(user):
        return "Y" if (user in INPUT_PADS or user in BIDIR_INPUTS) else "A"

    for p in w_side + n_side:
        user, term, name = p["user_pin_name"], p["cell_terminal"], p["project_pin"]
        (x0, y0, x1, y1), = rects(p)
        west = x0 < 1.0
        w.box("M2", name, x0, y0, x1, y1)
        w.label(name, (x0 + x1) / 2, (y0 + y1) / 2)
        if term == signal_term(user):
            report["alias"][name] = user
            continue                                       # routed below
        if term == "Y":                                    # pad readback of an output pad: unused
            if west:
                w.box("M2", name, 1.0, y0, 2.0, y1)
            report["floating"].append(name)
            report["alias"][name] = name
            continue
        net = tie_value(user, term)
        report["ties"][net] += 1
        report["alias"][name] = net
        if west:
            bx = TIE_VSS_X if net == "VSS" else TIE_VDD_X
            w.box("M2", net, 1.0, y0, bx + PAD[2] / 2, y1)
            w.via(net, 2, bx, (y0 + y1) / 2)
        else:
            by = N_TIE_VSS_Y if net == "VSS" else N_TIE_VDD_Y
            w.box("M2", net, x0, by - PAD[2] / 2, x1, 1109.0)
            w.via(net, 2, (x0 + x1) / 2, by)

    # W side: M2 stub -> M4 column -> M3 lane -> macro M3 pin
    for i, slot in enumerate(slots_w):
        p = next(q for q in w_side if q["physical_pad_slot"] == slot and q["cell_terminal"] == signal_term(q["user_pin_name"]))
        user = p["user_pin_name"]
        (x0, y0, x1, y1), = rects(p)
        yt = (y0 + y1) / 2
        yp = MH - PINS_E[user]
        xc = COL_X0 + COL_DX * i
        w.box("M2", user, 1.0, y0, xc, y1)
        w.stack(user, xc, yt, 2, 4)
        w.vwire("M4", user, xc, yt, yp, COL_W)
        w.stack(user, xc, yp, 3, 4)
        w.hwire("M3", user, xc, MX0 + 0.30, yp, SIG_W)
        report["signals"][user] = {"slot": slot, "terminal": p["project_pin"], "col_x": xc, "pin_y": yp}

    # N side: M2 stub -> M4 row -> M2 drop -> macro M2 pin
    for i, slot in enumerate(slots_n):
        p = next(q for q in n_side if q["physical_pad_slot"] == slot and q["cell_terminal"] == signal_term(q["user_pin_name"]))
        user = p["user_pin_name"]
        (x0, y0, x1, y1), = rects(p)
        xt = (x0 + x1) / 2
        xp = BLOCK - PINS_S[user]
        yr = ROW_Y0 + ROW_DY * i
        w.box("M2", user, x0, yr, x1, 1109.0)
        w.stack(user, xt, yr, 2, 4)
        w.hwire("M4", user, xt, xp, yr, COL_W)
        w.stack(user, xp, yr, 2, 4)
        w.vwire("M2", user, xp, MH - 0.30, yr, SIG_W)
        report["signals"][user] = {"slot": slot, "terminal": p["project_pin"], "row_y": yr, "pin_x": xp}

    ly.write(os.environ["OUT"])
    json.dump({"shapes": [(l, n, [b.left, b.bottom, b.right, b.top]) for l, n, b in w.shapes],
               "report": report}, open(os.environ["OUT"] + ".json", "w"))
    print("ties", report["ties"], "signals", len(report["signals"]), "floating", len(report["floating"]))


main()
