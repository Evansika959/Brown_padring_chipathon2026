#!/usr/bin/env python3
"""Draw the trial chip: padring cells (type, name, check result), project blocks, project GDS outlines.

usage: draw_floorplan.py <layout.json> <pad_check.json> <padring.def> <tech_pdk> <out_prefix>
writes <out_prefix>_floorplan.png (whole chip) and <out_prefix>_pads_{N,E,S,W}.png (one side each)
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402
from matplotlib.transforms import Bbox  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _paths  # noqa: E402,F401  (sets sys.path)
from chipathon2026_integration.defparse import load_def  # noqa: E402
from chipathon2026_integration.lef import parse_lef_files  # noqa: E402

TEAM_COLORS = ["#ff8c00", "#a066d3", "#1e90ff", "#ff4f7b", "#7d3c98", "#2ecc71", "#f1c40f"]
TYPE_STYLE = {   # io_type: (fill, label)
    "power": ("#ff9f9f", "power (dvdd)"),
    "ground": ("#b8c0cc", "ground (dvss)"),
    "analog": ("#a8e6a3", "analog (asig_5p0)"),
    "input_cmos": ("#b5dcff", "input_cmos (in_c)"),
    "input_schmitt": ("#7fb2f0", "input_schmitt (in_s)"),
    "bidirectional": ("#ffd27f", "bidir (bi_t)"),
    "bidirectional_24ma": ("#ffb36b", "bidir_24mA (bi_24t)"),
    "unused": ("#f3f3f3", "unused: asig_5p0 placeholder"),
}
OFFICIAL = {"EH", "EV", "EH2", "EV2", "D", "CH", "CH2", "CV", "CV2", "BV", "BVE", "BH", "BHE", "A", "ACV", "ACH", "ACE", "ACE2"}
V2_MAP = json.load(open(Path(sys.argv[1]).parent.parent / "v2_map.json")) if (Path(sys.argv[1]).parent.parent / "v2_map.json").is_file() else None
STRIPE_UM = 45          # team-colour band at the core-facing end of each pad
FONT = 15


BORROWED = {"N06": ("E03", "v_ctrl", "analog")}   # slot -> (team, pin, io_type), wired by hand after integration


def transform(box, quadrant, origin, w, h):
    ox, oy = origin
    pts = [(ox + x, oy + y) for x in (box[0], box[2]) for y in (box[1], box[3])]
    f = {"NW": lambda x, y: (x, y), "NE": lambda x, y: (w - x, y),
         "SE": lambda x, y: (w - x, h - y), "SW": lambda x, y: (x, h - y)}[quadrant]
    pts = [f(*p) for p in pts]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def main():
    layout = json.load(open(sys.argv[1]))
    check = json.load(open(sys.argv[2]))
    design = load_def(Path(sys.argv[3]))
    tech = Path(sys.argv[4])
    prefix = sys.argv[5]
    macros = parse_lef_files(sorted((tech / "libs.ref/gf180mcu_fd_io/lef").glob("gf180mcu_fd_io__*.lef")))
    x1, y1, x2, y2 = [float(v) for v in layout["diearea"]]
    w, h = x1 + x2, y1 + y2
    team_color = {p["team"]: TEAM_COLORS[i % len(TEAM_COLORS)] for i, p in enumerate(layout["projects"])}

    fig, ax = plt.subplots(figsize=(24, 24))
    ax.set_facecolor("white")
    ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, ec="black", lw=1.5))
    u = design.units
    n_ok = sum(r["status"] == "OK" for r in check.values())

    unreached = {slot for p in layout["projects"] for slot in p.get("pads_unreached", [])}

    for comp in design.components.values():
        m = macros.get(comp.macro)
        if m is None:
            continue
        cw, ch = (m.height, m.width) if comp.orientation in ("W", "E", "FW", "FE") else (m.width, m.height)
        bx = [comp.x / u, comp.y / u, comp.x / u + cw, comp.y / u + ch]
        if "brk" in comp.macro:
            ax.add_patch(Rectangle((bx[0], bx[1]), cw, ch, fc="#e02020", ec="#e02020", lw=0.3, zorder=4))
            continue
        if "fill" in comp.macro:
            ax.add_patch(Rectangle((bx[0], bx[1]), cw, ch, fc="#e6e6e6", ec="#cccccc", lw=0.2, zorder=1))
            continue
        if "cor" in comp.macro:
            ax.add_patch(Rectangle((bx[0], bx[1]), cw, ch, fc="#d0d0d0", ec="#888888", lw=0.5, zorder=1))
            ax.text((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2, "corner", ha="center", va="center",
                    fontsize=10, color="#555555")
            continue
        r = check.get(comp.instance)
        if r is None:
            continue
        borrowed = BORROWED.get(r["slot"])
        if borrowed:
            r = dict(r, team=borrowed[0], pin_name=borrowed[1] + "*", io_type=borrowed[2])
        used = r["io_type"] != "unused"
        fill, type_label = TYPE_STYLE[r["io_type"]]
        ax.add_patch(Rectangle((bx[0], bx[1]), cw, ch, fc=fill, ec="#333333", lw=0.6, zorder=3))
        side = r["side"]
        # core-facing end: N pads face down, S up, W right, E left
        stripe = {"N": (bx[0], bx[1], cw, STRIPE_UM), "S": (bx[0], bx[3] - STRIPE_UM, cw, STRIPE_UM),
                  "W": (bx[2] - STRIPE_UM, bx[1], STRIPE_UM, ch), "E": (bx[0], bx[1], STRIPE_UM, ch)}[side]
        if used:
            ax.add_patch(Rectangle(stripe[:2], stripe[2], stripe[3], fc=team_color[r["team"]], ec="none", zorder=4))
        # text area = pad minus stripe
        tx = {"N": (bx[0], bx[1] + STRIPE_UM, bx[2], bx[3]), "S": (bx[0], bx[1], bx[2], bx[3] - STRIPE_UM),
              "W": (bx[0], bx[1], bx[2] - STRIPE_UM, bx[3]), "E": (bx[0] + STRIPE_UM, bx[1], bx[2], bx[3])}[side]
        cx, cy = (tx[0] + tx[2]) / 2, (tx[1] + tx[3]) / 2
        rot = 90 if side in "NS" else 0
        # one line per pad: the pin name (type = pad colour, team = stripe colour)
        label = r["pin_name"] if used else "unused"
        size = min(FONT, 300 / max(len(label), 1))          # shrink only very long names
        ax.text(cx, cy, label, rotation=rot, ha="center", va="center", fontsize=size,
                fontweight="bold" if used else "normal", color="black" if used else "#999999", zorder=6)
        if borrowed:                                         # borrowed pad: dashed frame + hand-drawn strap to the team block
            c = team_color[borrowed[0]]
            ax.add_patch(Rectangle((bx[0] - 7, bx[1] - 7), cw + 14, ch + 14, fill=False, ec=c, lw=4, ls=(0, (3, 1.5)), zorder=8))
            ax.plot([(bx[0] + bx[2]) / 2, 1005], [bx[1] - 8, bx[1] - 8], color=c, lw=6, solid_capstyle="butt", zorder=9)
            ax.annotate("v_ctrl: N06 borrowed,\nstrap wired by hand\nafter integration", xy=((bx[0] + bx[2]) / 2, bx[1] - 8),
                        xytext=(545, 2020), fontsize=15, fontweight="bold", color=c, zorder=10,
                        arrowprops=dict(arrowstyle="->", color=c, lw=2.5),
                        bbox=dict(fc="white", ec=c, lw=2, pad=4))
        if r["status"] != "OK":                              # failed check: thick red frame
            ax.add_patch(Rectangle((bx[0], bx[1]), cw, ch, fill=False, ec="#d00000", lw=3, zorder=7))
        if V2_MAP is not None and f"{r['team']}:{r['pin_name']}" != V2_MAP.get(comp.instance, "") and used:
            ax.add_patch(Rectangle((bx[0] - 6, bx[1] - 6), cw + 12, ch + 12, fill=False, ec="black", lw=3.2,
                                   ls=(0, (2, 1.5)), zorder=8))
        if False and comp.instance in unreached:                       # project GDS edge does not reach this pad
            ax.add_patch(Rectangle(stripe[:2], stripe[2], stripe[3], fill=False, hatch="xxx", ec="#d00000",
                                   lw=0, zorder=5))
            ax.add_patch(Rectangle((bx[0], bx[1]), cw, ch, fill=False, ec="#d00000", lw=2.2, ls="--", zorder=7))
        # slot number outside the die, next to the pad
        sx, sy = {"N": (cx, y2 + 45), "S": (cx, y1 - 45), "W": (x1 - 75, cy), "E": (x2 + 75, cy)}[side]
        ax.text(sx, sy, r["slot"], ha="center", va="center", fontsize=11, color="#555555")

    for p in layout["projects"]:
        bx = [float(v) for v in p["block"]]
        c = team_color[p["team"]]
        ax.add_patch(Rectangle((bx[0], bx[1]), bx[2] - bx[0], bx[3] - bx[1], fc=c, alpha=0.13, ec="none", zorder=1))
        new_type = p["variant"] not in OFFICIAL
        ax.add_patch(Rectangle((bx[0], bx[1]), bx[2] - bx[0], bx[3] - bx[1], fill=False, ec=c, lw=3, zorder=5))
        if new_type:   # new block type: extra black dashed frame inside the team frame + badge
            ax.add_patch(Rectangle((bx[0] + 12, bx[1] + 12), bx[2] - bx[0] - 24, bx[3] - bx[1] - 24, fill=False,
                                   ec="black", lw=3.5, ls=(0, (6, 3)), zorder=6))
        trial = "  (trial pin list)" if p["pin_source"].startswith("TRIAL") else ""
        bw, bh = bx[2] - bx[0], bx[3] - bx[1]
        ax.text(bx[2] - 25, bx[3] - 30, f"NEW BLOCK TYPE: {p['variant']}\n(width changed only)" if new_type else f"existing type: {p['variant']}",
                ha="right", va="top", fontsize=17 if new_type else 14, fontweight="bold",
                color="white" if new_type else "#333333", zorder=9,
                bbox=dict(fc="black" if new_type else "white", ec="black", lw=1.5, pad=4, alpha=1 if new_type else 0.85))
        ax.text(bx[0] + 20, bx[3] - (135 if new_type else 95), f"{p['team']} / {p['variant']} / {p['quadrant']}\n{p['project_dir']}\n" +
                (f"{p['pins']}/{p['slots']} pins in CV7\n+ v_ctrl on N06 (by hand)\n= 8 pins (main)\n" if p["team"] == "E03" else f"{p['pins']}/{p['slots']} pins{trial}\n") +
                f"area {bw * bh / 1e6:.3f} mm2\n({bw:.0f} x {bh:.0f} um)", ha="left", va="top", fontsize=20,
                fontweight="bold", color=c, zorder=7,
                bbox=dict(fc="white", alpha=0.75, ec="none", pad=2))
        box = p.get("gds_box_local")
        if box:
            box = [float(v) for v in box]
            check_txt = p["gds_check"]
            if "no PR_bndry" in check_txt:       # no PR boundary: draw it where it would sit once moved to (0,0)
                box = [0.0, 0.0, box[2] - box[0], box[3] - box[1]]
            gw, gh = box[2] - box[0], box[3] - box[1]
            gb = transform(box, p["quadrant"], [float(v) for v in p["origin"]], w, h)
            gb = (max(gb[0], x1), max(gb[1], y1), min(gb[2], x2), min(gb[3], y2))   # clip to the die
            ok = False
            ax.add_patch(Rectangle((gb[0], gb[1]), gb[2] - gb[0], gb[3] - gb[1], fill=False,
                                   ec="#d00000", lw=2.6, ls="-", zorder=6))
            src = "\n(main branch, vertical layout)" if p.get("gds_source", "").startswith("TRIAL") else ""
            notes = []
            if "no PR_bndry" in check_txt:
                notes.append("(top cell has no PR boundary)")
            if "does not fit" in check_txt:
                notes.append("(current layout, larger than this block)")
            check_txt = ""
            for part in (check_txt.split("; ") if check_txt else []):
                if part == "OK":
                    notes.append("OK")
                elif part.startswith("no PR_bndry"):
                    notes.append("no PR boundary (drawn at 0,0)")
                elif "does not fit" in part:
                    notes.append("does not fit the block " + part.split(" does not fit ")[1])
                elif part.startswith("edges miss"):
                    n, rng = part.split(" pads: ")
                    notes.append(f"misses {n.split()[-1]} pads {rng.replace('..', '-')}")
                else:
                    notes.append(part)
            lx = (max(gb[0], bx[0]) + min(gb[2], bx[2])) / 2
            ly = max(gb[1], bx[1]) + 20
            ax.text(lx, ly, f"real GDS {gw:.0f} x {gh:.0f} um{src}\n" + "\n".join(notes),
                    ha="center", va="bottom", fontsize=13, fontweight="bold",
                    color="#333333" if ok else "#d00000", zorder=8,
                    bbox=dict(fc="white", alpha=0.8, ec="none", pad=2))
        else:
            ax.text((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2, "no GDS yet", ha="center", va="center",
                    fontsize=16, color="#d00000", zorder=7)

    legend = [Patch(fc=f, ec="#333333", label=lab) for f, lab in TYPE_STYLE.values()]
    legend += [Patch(fc="#e02020", label="brk5 break cells"), Patch(fc="#e6e6e6", ec="#cccccc", label="fill5 filler")]
    legend += [Patch(fill=False, ec="#d00000", lw=2.6, label="real project GDS size (red box)")]
    if V2_MAP is not None:
        legend += [Patch(fill=False, ec="black", ls=":", lw=2.5, label="pad whose pin differs from v2 (2026-11-23)")]
    legend += [Patch(fc=c, label=f"team {t}") for t, c in team_color.items()]
    legend += [Patch(fill=False, ec="black", ls="--", lw=2.5, label="NEW block type (not in blocks.data yet)")]
    legend += [Patch(fill=False, ec=team_color["E03"], ls=":", lw=3, label="pad borrowed by hand (*)")]
    ax.legend(handles=legend, loc="upper center", bbox_to_anchor=(0.5, -0.02), bbox_transform=ax.transAxes,
              fontsize=14, title="pad colour = io type / cell;  stripe = team", title_fontsize=15, frameon=True, ncol=6)
    ax.set_xlim(x1 - 140, x2 + 140)
    ax.set_ylim(y1 - 90, y2 + 90)
    ax.set_aspect("equal")
    ax.set_title("Chip 13 padring floorplan v9: no block height changes.  BLE: 7 pads in CV7 + v_ctrl on N06 by hand (8 pins, main); E02 gets all 20.  New types (width only): "
                 + ", ".join(sorted({p['variant'] for p in layout['projects']} - OFFICIAL))
                 + f"\n{n_ok}/88 pads pass padring checks.  Black dashed frame = new block type.  Red box = real project GDS outline"
                 + ("" if n_ok == 88 else "  (red frame = failed pad)"), fontsize=22)
    fig.tight_layout()
    fig.savefig(f"{prefix}_floorplan.png", dpi=150, bbox_inches="tight")

    # one image per side, same drawing cropped
    fig.canvas.draw()
    to_in = lambda xy: ax.transData.transform(xy) / fig.dpi  # noqa: E731
    crops = {"N": ((x1 - 140, y2 - 380), (x2 + 140, y2 + 90)), "S": ((x1 - 140, y1 - 90), (x2 + 140, y1 + 380)),
             "W": ((x1 - 140, y1 - 90), (x1 + 380, y2 + 90)), "E": ((x2 - 380, y1 - 90), (x2 + 140, y2 + 90))}
    for side, (lo, hi) in crops.items():
        fig.savefig(f"{prefix}_pads_{side}.png", dpi=200, bbox_inches=Bbox([to_in(lo), to_in(hi)]))


def _tex(name: str) -> str:
    """Escape a pin name for matplotlib mathtext bold."""
    return name.replace("\\", "\\\\").replace("_", "\\_").replace("[", "[").replace(" ", "\\ ")


if __name__ == "__main__":
    main()
