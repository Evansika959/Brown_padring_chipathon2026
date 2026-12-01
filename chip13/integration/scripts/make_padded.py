#!/usr/bin/env python3
"""Build, for each project, a local layout with its own pads: <TEAM>_padded.gds.

The pads are cut out of the chip padring that build_chip.py made (out/chip13_padring.*):
every padring cell from the brk5 cells before the project's first pad to the brk5 cells after
its last pad (pads, fillers, the corner, internal breaks). They are put back next to the
project GDS in the project's own frame (NW: the block at (0,0), pads on its west and north
edges), so the block is not moved, mirrored or rotated. Mirroring the pads back does not
change them electrically.

Per project the script writes (to --out/<TEAM>/):
  <TEAM>_padded.gds.gz            top cell <TEAM>_padded: the project top cell at (0,0) and
                                  <TEAM>_padring_part, plus one port label per pad
  <TEAM>_padded_terminals.csv     every core-facing pad terminal: project pin, rectangle,
                                  whether the project's Metal2 reaches it, label found there
  <TEAM>_padded_ports.csv         the port labels: <pin>_PAD on the Metal5 PAD pin of a digital
                                  pad; the pin name on the Metal2 terminal of an analog, power
                                  or ground pad (its bond pad is the same net)
  <top>_padded.spice              the same circuit as a netlist: the PDK pad subcircuits
                                  wired to the project subcircuit (no layout parasitics)

usage: python3 scripts/make_padded.py [--teams E02 ...] [--out ../padded_<date>]
Run build_chip.py first. Needs PADRING_REPO and PDK_ROOT (see _paths.py) and klayout.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

from _paths import CHIP_DIR, DEFAULT_PDK, HERE  # noqa: E402  (sets sys.path)

from chipathon2026_integration.constants import CELL_PROJECT_TERMINALS  # noqa: E402
from chipathon2026_integration.defparse import load_def  # noqa: E402
from chipathon2026_integration.fullchip import load_chip_request, transform_slot  # noqa: E402
from chipathon2026_integration.info import load_info, validate_pins  # noqa: E402
from chipathon2026_integration.lef import parse_lef_files  # noqa: E402
from chipathon2026_integration.padring_runner import required_lef_paths  # noqa: E402
from chipathon2026_integration.virtual_def import _project_pin_name, _project_terminal_name  # noqa: E402

DIE = 2935.0
BOND_PAD = (25.0, 20.0, 50.0, 45.0)    # PAD pin of the GF180 IO cells (cell frame), on Metal5


def def_bbox(comp, macro, units):
    w, h = (macro.height, macro.width) if comp.orientation in ("W", "E", "FW", "FE") else (macro.width, macro.height)
    return comp.x / units, comp.y / units, comp.x / units + w, comp.y / units + h


def ring_pos(box):
    """Position along the ring, clockwise from the SW corner (west edge going up)."""
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    if cx < 355 and 355 <= cy < DIE - 355:
        return cy
    if cy >= DIE - 355 and cx < DIE - 355:
        return DIE + cx
    if cx >= DIE - 355 and cy >= 355:
        return 2 * DIE + (DIE - cy)
    if cy < 355 and cx >= 355:
        return 3 * DIE + (DIE - cx)
    return 0.0 if cx < 355 else 2 * DIE   # SW / NE corner (NW and SE are caught above)


def subckt_ports(path: Path, name: str) -> list[str]:
    lines = path.read_text().splitlines()
    for i, line in enumerate(lines):
        f = line.split()
        if len(f) >= 2 and f[0].lower() == ".subckt" and f[1] == name:
            ports = f[2:]
            j = i + 1
            while j < len(lines) and lines[j].startswith("+"):
                ports += lines[j][1:].split()
                j += 1
            return [p for p in ports if "=" not in p]
    raise SystemExit(f"no .subckt {name} in {path}")


def pad_terminals(io_type: str, cell: str, user: str) -> list[tuple[str, str]]:
    """(cell terminal, project pin) facing the project, named as the organizer's tool names them."""
    if io_type == "analog":
        return [("ASIG5V", _project_pin_name(user))]
    if io_type == "power":
        return [("DVDD", _project_pin_name(user))]
    if io_type == "ground":
        return [("DVSS", _project_pin_name(user))]
    return [(t, _project_terminal_name(io_type, user, t)) for t in CELL_PROJECT_TERMINALS[cell]]


def plan_team(team, layout, mapping, design, macros, chip, pinlist_dir, data_root):
    """Padring cells, pads, rail groups and terminals of one project (chip coordinates)."""
    units = design.units
    proj = next(p for p in layout["projects"] if p["team"] == team)
    comps = []
    for c in design.components.values():
        box = def_bbox(c, macros[c.macro], units)
        comps.append({"name": c.instance, "macro": c.macro, "box": box, "s": ring_pos(box)})
    comps.sort(key=lambda c: c["s"])
    by_name = {c["name"]: c for c in comps}
    pads = [p for p in mapping["pads"] if p.get("team_code") == team and not p.get("generated")]
    # smallest circular arc that holds every pad of the project
    idx = sorted(comps.index(by_name[p["instance"]]) for p in pads)
    n = len(comps)
    gaps = [((idx[(k + 1) % len(idx)] - idx[k]) % n, k) for k in range(len(idx))]
    _, k = max(gaps)
    first, last = idx[(k + 1) % len(idx)], idx[k]
    # extend to the brk5 runs on both ends (inclusive)
    def walk(i, step):
        while not comps[i % n]["macro"].endswith("__brk5"):
            i += step
        while comps[(i + step) % n]["macro"].endswith("__brk5"):
            i += step
        return i
    lo, hi = walk(first, -1), walk(last, +1)
    span = [comps[i % n] for i in range(lo, hi + 1 if hi >= lo else hi + n + 1)]

    # canonical (block-frame) slot of every chip slot
    variant = chip.variant(proj["variant"])
    canon = {transform_slot(s, proj["quadrant"]): s for s in variant.slots}
    trial = pinlist_dir / f"{team}_info.yaml"
    info_path = trial if trial.is_file() else data_root / team / "info.yaml"
    pins = validate_pins(load_info(info_path), io_cells=chip.io_cells)

    # rail groups: split the span at the brk5 runs
    groups, cur = [], []
    for c in span:
        if c["macro"].endswith("__brk5"):
            if cur:
                groups.append(cur)
            cur = []
        else:
            cur.append(c["name"])
    if cur:
        groups.append(cur)
    pad_by_inst = {p["instance"]: p for p in pads}
    group_of, rails = {}, []
    for gi, g in enumerate(groups):
        gp = [pad_by_inst[x] for x in g if x in pad_by_inst]
        if not gp:
            continue
        power = [p["pin_name"] for p in gp if p["io_type"] == "power"]
        ground = [p["pin_name"] for p in gp if p["io_type"] == "ground"]
        if len(power) != 1 or len(ground) != 1:
            raise SystemExit(f"{team}: group {[p['slot'] for p in gp]} has power {power}, ground {ground}")
        rails.append({"power": power[0], "ground": ground[0],
                      "slots": sorted((canon[p["slot"]] for p in gp), key=variant.slots.index)})
        for p in gp:
            group_of[p["instance"]] = len(rails) - 1

    out_pads = []
    for p in sorted(pads, key=lambda p: variant.slots.index(canon[p["slot"]])):
        user, io_type, cell = p["pin_name"], p["io_type"], p["cell"]
        if io_type == "analog":
            bond = user
        elif io_type in ("power", "ground"):
            bond = user
        else:
            bond = f"{user}_PAD"
        out_pads.append({
            "box": by_name[p["instance"]]["box"],
            "instance": p["instance"], "chip_slot": p["slot"], "slot": canon[p["slot"]],
            "user": user, "io_type": io_type, "cell": cell, "bond": bond,
            "group": group_of[p["instance"]],
            "terminals": [{"terminal": t, "project_pin": pp} for t, pp in pad_terminals(io_type, cell, user)],
        })
    return {
        "team": team, "quadrant": proj["quadrant"], "origin": proj["origin"],
        "block_size": [float(variant.width), float(variant.height)],
        "gds_path": proj["gds_path"], "top_cell": proj["top_cell"],
        "span": [c["name"] for c in span], "span_cells": [[c["macro"], c["box"]] for c in span],
        "rails": rails, "pads": out_pads,
        "pins_in_order": [p["name"] for p in pins],
    }


def write_netlist(plan, pad_spice: Path, core_ports: list[str] | None, path: Path, core_name: str = ""):
    """<top>_padded subcircuit: PDK pad cells + the project subcircuit, wired as in the padring."""
    top = plan["top_cell"]
    rails = plan["rails"]
    ground0 = rails[0]["ground"]
    lines, ext = [], []
    for pad in plan["pads"]:
        r = rails[pad["group"]]
        terms = {t["terminal"]: t["project_pin"] for t in pad["terminals"]}
        rail = {"DVDD": r["power"], "VDD": r["power"], "DVSS": r["ground"], "VSS": ground0}
        conn = []
        for t in subckt_ports(pad_spice, pad["cell"]):
            if t in terms and t not in rail:
                conn.append(terms[t])
            elif t in rail:
                conn.append(rail[t])
            elif t == "PAD":
                conn.append(pad["bond"])
            else:
                raise SystemExit(f"{pad['slot']} {pad['cell']}: terminal {t} has no connection")
        if pad["bond"] not in ext:
            ext.append(pad["bond"])
        lines.append(f"* {pad['slot']} (chip {pad['chip_slot']}) {pad['cell'].split('__')[1]} {pad['user']}: "
                     f"bond pad = {pad['bond']}, rails {r['power']} / {r['ground']}")
        lines.append(f"XPAD_{pad['slot']} {' '.join(conn)} {pad['cell']}")
    for r in rails[1:]:
        if r["ground"] != ground0:
            lines.append(f"* the VSS rail runs through the brk5 cells, so the ground pads are one net")
            lines.append(f"VRAIL_{r['ground']} {r['ground']} {ground0} 0")
    pins = [t["project_pin"] for p in plan["pads"] for t in p["terminals"]]
    extra = []
    if core_ports is None:
        core_ports = pins
        note = "port order: the pad terminals in pad order; change it to your netlist's .subckt order"
    else:
        missing = sorted(set(pins) - set(core_ports))
        extra = [p for p in core_ports if p not in set(pins)]
        if missing:
            note = (f"port order: the pad terminals in pad order. The netlist found in the repo "
                    f"({core_name}) lacks {len(missing)} pad terminals, so it was not used; "
                    "change the order to your netlist's .subckt line")
            core_ports, extra = pins, []
        elif extra:
            note = (f"port order: from {core_name}. Its ports {extra} have no pad here; "
                    "they are extra ports of this subcircuit")
        else:
            note = f"port order: from {core_name}"
    lines.append(f"* the project block; {note}")
    lines.append(f"XCORE {' '.join(core_ports)} {top}")
    rail_txt = "; ".join(f"DVDD = VDD = {r['power']}, DVSS = {r['ground']} ({r['slots'][0]}-{r['slots'][-1]})"
                         for r in rails)
    hdr = [
        f"* {top}_padded: {top} with its {len(plan['pads'])} chip 13 pads (gf180mcu_fd_io). Generated by make_padded.py.",
        f"* rails per break-delimited group: {rail_txt}; VSS of every pad = {ground0} (chip-wide VSS rail)",
        "* ports: the bond-pad nodes. Analog pads (asig_5p0) have no separate PAD node: ASIG5V is the pad.",
        "* needs: the PDK models (typical, diode_typical, moscap_typical, res_typical), gf180mcu_fd_io.spice",
        "*        and .option wnflag=1 (the pad transistors use nf > 1)",
        f".subckt {top}_padded {' '.join(ext + extra)}",
    ]
    path.write_text("\n".join(hdr + lines + [f".ends {top}_padded", ""]))


def find_core_netlist(team_root: Path, top: str) -> Path | None:
    """A SPICE file in the team repo with '.subckt <top>' (schematic netlist; PEX order may differ)."""
    for ext in ("*.spice", "*.spi", "*.sp", "*.cdl", "*.cir"):
        for f in sorted(team_root.rglob(ext)):
            try:
                with open(f, errors="ignore") as fh:
                    for line in fh:
                        s = line.split()
                        if len(s) >= 2 and s[0].lower() == ".subckt" and s[1] == top:
                            return f
            except OSError:
                continue
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--teams", nargs="*")
    ap.add_argument("--out", type=Path, required=True, help="output folder (one subfolder per team)")
    ap.add_argument("--tech-pdk", type=Path, default=DEFAULT_PDK)
    args = ap.parse_args()
    out_root = args.out.resolve()
    os.chdir(CHIP_DIR)
    chip = load_chip_request(Path("integration.yaml"))
    name = chip.name
    layout = json.loads(Path(f"out/{name}_layout.json").read_text())
    mapping = json.loads(Path(f"out/{name}_pad_map.json").read_text())
    design = load_def(Path(f"out/{name}_padring.def"))
    macros = parse_lef_files(required_lef_paths(args.tech_pdk))
    pad_spice = args.tech_pdk / "libs.ref/gf180mcu_fd_io/spice/gf180mcu_fd_io.spice"
    teams = args.teams or [p["team"] for p in layout["projects"]]

    jobs = []
    for team in teams:
        plan = plan_team(team, layout, mapping, design, macros, chip, Path("pinlists"), Path("data"))
        # core-facing Metal2 terminal rectangles of each cell, in the cell frame (touching y = height)
        for pad in plan["pads"]:
            mac = macros[pad["cell"]]
            for t in pad["terminals"]:
                t["rects"] = [[r.x1, r.y1, r.x2, r.y2] for r in mac.pins[t["terminal"]].rects
                              if r.layer == "Metal2" and abs(r.y2 - mac.height) < 1e-3]
        outdir = out_root / team
        outdir.mkdir(parents=True, exist_ok=True)
        plan["out_gds"] = str(outdir / f"{team}_padded.gds")
        plan["result"] = str(outdir / f".{team}_check.json")
        jobs.append(plan)
    job_path = out_root / ".padded_jobs.json"
    job_path.write_text(json.dumps({"padring_gds": str(Path(f"out/{name}_padring.gds").resolve()),
                                    "bond_pad": BOND_PAD, "jobs": jobs}, indent=1))
    subprocess.run(["klayout", "-b", "-rd", f"jobs={job_path}", "-r", str(HERE / "padded_klayout.py")], check=True)
    job_path.unlink()

    summary = {}
    for plan in jobs:
        team, outdir = plan["team"], out_root / plan["team"]
        res = json.loads(Path(plan["result"]).read_text())
        Path(plan["result"]).unlink()
        gds = Path(plan["out_gds"])
        with open(gds, "rb") as fi, gzip.GzipFile(str(gds) + ".gz", "wb", 9, mtime=0) as fo:
            shutil.copyfileobj(fi, fo)
        gds.unlink()
        # terminals table
        rows = res["terminals"]
        with open(outdir / f"{team}_padded_terminals.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["slot", "chip_slot", "cell", "terminal", "project_pin", "edge",
                        "x1", "y1", "x2", "y2", "project_metal2", "label_at_terminal", "short_with"])
            for r in rows:
                w.writerow([r["slot"], r["chip_slot"], r["cell"].split("__")[1], r["terminal"], r["project_pin"],
                            r["edge"], *[f"{v:.3f}" for v in r["rect"]],
                            "yes" if r["metal2"] else "NO", r["label"] or "-", " ".join(r["short_with"]) or "-"])
        with open(outdir / f"{team}_padded_ports.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["label", "slot", "chip_slot", "cell", "x", "y", "layer"])
            for b in res["bondpads"]:
                w.writerow([b["label"], b["slot"], b["chip_slot"], b["cell"].split("__")[1],
                            f"{b['x']:.3f}", f"{b['y']:.3f}", b["layer"]])
        core = find_core_netlist(Path("data") / team, plan["top_cell"])
        core_ports = subckt_ports(core, plan["top_cell"]) if core else None
        write_netlist(plan, pad_spice, core_ports, outdir / f"{plan['top_cell']}_padded.spice",
                      core.name if core else "")
        per = {}
        for r in rows:
            per.setdefault((r["slot"], r["terminal"]), []).append(r)
        full = [k for k, v in per.items() if all(r["metal2"] for r in v)]
        part_ = [k for k, v in per.items() if any(r["metal2"] for r in v) and k not in full]
        lab = [k for k, v in per.items() if any(r["label"] and not r["label"].startswith("other") for r in v)]
        sig = [k for k in per if k[1] not in ("DVDD", "DVSS")]
        summary[team] = {
            "top_cell": plan["top_cell"], "pads": len(plan["pads"]), "cells": len(plan["span"]),
            "span": [plan["span"][0], plan["span"][-1]],
            "rails": plan["rails"],
            "terminals": len(per), "reached": len(full), "partly_reached": [f"{s} {t}" for s, t in part_],
            "signal_terminals": len(sig), "signal_reached": sum(k in full for k in sig),
            "power_terminals_reached": f"{sum(k in full for k in per if k not in sig)}/{len(per) - len(sig)}",
            "labelled": len(lab),
            "shorts": sorted({tuple(sorted([r["project_pin"], *r["short_with"]])) for r in rows if r["short_with"]}),
            "core_netlist": str(core.relative_to(Path("data") / team)) if core else None,
            "gds_kb": round(os.path.getsize(str(gds) + ".gz") / 1024),
        }
        s = summary[team]
        print(f"{team}: {s['pads']} pads, {s['cells']} padring cells ({s['span'][0]}..{s['span'][-1]}), "
              f"terminals reached {s['reached']}/{s['terminals']}, labels {s['labelled']}/{s['terminals']}, "
              f"shorts {len(s['shorts'])}, netlist {s['core_netlist'] or '-'}, {s['gds_kb']} kB")
    (out_root / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
