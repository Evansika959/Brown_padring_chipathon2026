#!/usr/bin/env python3
"""Verify every one of the 88 pads in the generated chip padring.

Checks per slot:
  cell     DEF macro == the GF180 cell mapped from the pin's io_type (unused: asig_5p0 placeholder)
  orient   DEF orientation == side orientation, with FLIP where the quadrant rule requires it
  lib      the macro exists in the PDK LEF
  gds      the padring GDS has this cell's pad-center marker (37/0) inside the DEF cell bbox
  ports    the DEF has the project-facing terminals of the cell (<slot>_PU, _Y, _OE, ..., USE POWER/GROUND)
  verilog  Verilog instance uses the right cell; its DVDD is the power pad and its DVSS the ground
           pad of the pin's own break-delimited group; VSS runs through the brk5 cells, so every
           ground pad and every VSS resolves (through the assigns) to one chip-wide ground

usage: verify_pads.py [out_dir]  (default: out). Writes <chip>_pad_table.{csv,md} and <chip>_pad_check.json.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

from _paths import CHIP_DIR, DEFAULT_PDK  # noqa: E402  (sets sys.path)

from chipathon2026_integration.constants import CELL_PROJECT_TERMINALS  # noqa: E402
from chipathon2026_integration.defparse import load_def  # noqa: E402
from chipathon2026_integration.fullchip import load_chip_request  # noqa: E402
from chipathon2026_integration.lef import parse_lef_files  # noqa: E402
from chipathon2026_integration.padring_runner import required_lef_paths  # noqa: E402
from chipathon2026_integration.virtual_def import _project_pin_name, _project_terminal_name  # noqa: E402

SIDE_ORIENT = {"N": ("S", "FS"), "S": ("N", "FN"), "E": ("W", "FE"), "W": ("E", "FW")}
TERMINAL_DIR = {"Y": "OUTPUT"}            # everything else project-facing is an INPUT to the pad


def def_bbox(comp, macro, units):
    w, h = (macro.height, macro.width) if comp.orientation in ("W", "E", "FW", "FE") else (macro.width, macro.height)
    return comp.x / units, comp.y / units, comp.x / units + w, comp.y / units + h


def parse_verilog(path: Path) -> tuple[dict[str, tuple[str, dict[str, str]]], dict[str, str]]:
    inst, assigns = {}, {}
    for line in path.read_text().splitlines():
        m = re.match(r"\s*(gf180mcu_\w+)\s+(\w+)\s*\((.*)\);", line)
        if m:
            inst[m.group(2)] = (m.group(1), dict(re.findall(r"\.(\w+)\((\w+)\)", m.group(3))))
        m = re.match(r"\s*assign\s+(\w+)\s*=\s*(\w+)\s*;", line)
        if m:
            assigns[m.group(1)] = m.group(2)
    return inst, assigns


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else CHIP_DIR / "out"
    chip = load_chip_request(CHIP_DIR / "integration.yaml")
    name = chip.name
    mapping = json.loads((out / f"{name}_pad_map.json").read_text())
    layout = json.loads((out / f"{name}_layout.json").read_text())
    design = load_def(out / f"{name}_padring.def")
    units = design.units
    macros = parse_lef_files(required_lef_paths(DEFAULT_PDK))
    verilog, assigns = parse_verilog(out / f"{name}_padring.v")
    centers = {r["canonical_pin_name"]: r for r in csv.DictReader(open(out / f"{name}_padring_raw.csv"))}
    project_dir = {p["team"]: p["project_dir"] for p in layout["projects"]}

    # expected DVDD segment per allocated pad = power pad slot of its power/ground group (pin order)
    expected_dvdd, expected_dvss, ground_slots = {}, {}, set()
    by_team: dict[str, list[dict]] = {}
    for pad in mapping["pads"]:
        if not pad.get("generated"):
            by_team.setdefault(pad["team_code"], []).append(pad)
    for team, pads in by_team.items():
        pads.sort(key=lambda p: p["pin_index"])
        groups, cur, has_p, has_g = [], [], False, False
        for p in pads:
            if (p["io_type"] == "power" and has_p) or (p["io_type"] == "ground" and has_g):
                groups.append(cur)
                cur, has_p, has_g = [], False, False
            cur.append(p)
            has_p |= p["io_type"] == "power"
            has_g |= p["io_type"] == "ground"
        groups.append(cur)
        for gi, g in enumerate(groups, 1):
            power = [p["slot"] for p in g if p["io_type"] == "power"]
            ground = [p["slot"] for p in g if p["io_type"] == "ground"]
            for p in g:
                expected_dvdd[p["slot"]] = (power[0] if power else None, gi)
                expected_dvss[p["slot"]] = ground[0] if ground else None
                if p["io_type"] == "ground":
                    ground_slots.add(p["slot"])
    # chip-wide ground: every ground pad and every VSS resolves to one net through the assigns
    def root(net):
        seen = set()
        while net in assigns and net not in seen:
            seen.add(net)
            net = assigns[net]
        return net
    ground_roots = {root(g) for g in ground_slots}
    common = next(iter(ground_roots)) if len(ground_roots) == 1 else None
    ground_ok = common is not None
    dvss_nets = ground_roots

    rows, failures = [], 0
    for pad in mapping["pads"]:
        slot = pad["slot"]
        side = slot[0]
        used = not pad.get("generated")
        cell = pad["cell"]
        io_type = pad.get("io_type", "unused")
        problems = {}
        comp = design.components.get(slot)
        macro = macros.get(cell)
        # cell
        exp_cell = chip.io_cells[io_type] if used else chip.io_cells["analog"]
        if comp is None or comp.macro != exp_cell or cell != exp_cell:
            problems["cell"] = f"DEF has {comp.macro if comp else 'nothing'}, expected {exp_cell}"
        # orientation
        flip = bool(pad.get("effective_flip")) if used else False
        exp_orient = SIDE_ORIENT[side][1 if flip else 0]
        if comp is not None and comp.orientation != exp_orient:
            problems["orient"] = f"{comp.orientation} != {exp_orient}"
        # library
        if macro is None:
            problems["lib"] = "macro not in PDK LEF"
        # GDS pad-center marker inside the DEF bbox
        c = centers.get(slot)
        bbox = def_bbox(comp, macro, units) if comp is not None and macro is not None else None
        if c is None or c["type"] != exp_cell:
            problems["gds"] = "no pad-center marker for this cell in the GDS"
        elif bbox and not (bbox[0] <= float(c["x"]) <= bbox[2] and bbox[1] <= float(c["y"]) <= bbox[3]):
            problems["gds"] = f"marker ({c['x']},{c['y']}) outside cell bbox {bbox}"
        # project-facing DEF ports
        ports, project_terms = [], []
        if used:
            if io_type == "power":
                need = {slot: ("INOUT", "POWER")}
                project_terms = [_project_pin_name(pad["pin_name"])]
            elif io_type == "ground":
                need = {slot: ("INOUT", "GROUND")}
                project_terms = [_project_pin_name(pad["pin_name"])]
            elif io_type == "analog":
                need = {slot: ("INOUT", "SIGNAL"), f"{slot}_ASIG5V": ("INOUT", "SIGNAL")}
                project_terms = [_project_pin_name(pad["pin_name"])]
            else:
                need = {slot: ("INOUT", "SIGNAL")}
                for t in CELL_PROJECT_TERMINALS[cell]:
                    need[f"{slot}_{t}"] = (TERMINAL_DIR.get(t, "INPUT"), "SIGNAL")
                    project_terms.append(_project_terminal_name(io_type, pad["pin_name"], t))
            bad = []
            for pname, (direction, use) in need.items():
                dp = design.pins.get(pname)
                if dp is None:
                    bad.append(f"{pname} missing")
                elif dp.direction.upper() != direction or dp.use.upper() != use:
                    bad.append(f"{pname} {dp.direction}/{dp.use}")
                else:
                    ports.append(pname)
            if bad:
                problems["ports"] = "; ".join(bad)
        # verilog
        vi = verilog.get(slot)
        dvdd = vi[1].get("DVDD") if vi else None
        if vi is None or vi[0] != exp_cell:
            problems["verilog"] = f"instance {vi[0] if vi else 'missing'}"
        elif used:
            exp_seg, _gi = expected_dvdd[slot]
            if io_type != "power" and dvdd != exp_seg:
                problems["verilog"] = f"DVDD={dvdd}, expected own power pad {exp_seg}"
            if io_type == "power" and dvdd != slot:
                problems["verilog"] = f"DVDD={dvdd}, expected {slot}"
            dvss, vss = vi[1].get("DVSS"), vi[1].get("VSS")
            if not ground_ok:
                problems["verilog"] = f"ground pads not all tied to one ground ({sorted(dvss_nets)})"
            elif io_type != "ground" and dvss != expected_dvss[slot]:
                problems["verilog"] = f"DVSS={dvss}, expected own ground pad {expected_dvss[slot]}"
            elif vss is not None and root(vss) != common:
                problems["verilog"] = f"VSS={vss}, not the chip-wide ground {common}"
            elif io_type == "ground" and root(slot) != common:
                problems["verilog"] = f"ground pad {slot} not tied to the chip-wide ground {common}"
        status = "OK" if not problems else "FAIL"
        failures += bool(problems)
        team = pad.get("team_code", "")
        rows.append({
            "slot": slot, "side": side, "team": team, "project": project_dir.get(team, ""),
            "pin_no": (pad["pin_index"] - min(p["pin_index"] for p in by_team[team]) + 1) if used else "",
            "pin_name": pad.get("pin_name", ""), "top_pin": pad.get("top_pin_name", ""),
            "io_type": io_type, "cell": cell, "def_orient": comp.orientation if comp else "",
            "flip": "FLIP" if flip else "", "dvdd_segment": dvdd or "",
            "group": expected_dvdd[slot][1] if used else "",
            "project_terminals": " ".join(project_terms),
            "pad_center_x": c["x"] if c else "", "pad_center_y": c["y"] if c else "",
            "status": status, "problems": "; ".join(f"{k}: {v}" for k, v in problems.items()),
        })

    with open(out / f"{name}_pad_table.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    json.dump({r["slot"]: r for r in rows}, open(out / f"{name}_pad_check.json", "w"), indent=1)

    md = [f"# {name}: pad table (88 slots)", "",
          f"Checks per pad: cell type, orientation/FLIP, PDK LEF, GDS pad marker, DEF project ports, "
          f"Verilog cell + DVDD/DVSS. Result: {88 - failures}/88 OK.", ""]
    teams = [p["team"] for p in layout["projects"]]
    for team in teams + [""]:
        sel = [r for r in rows if r["team"] == team]
        if team:
            sel.sort(key=lambda r: r["pin_no"])
            md += [f"## {team} ({project_dir[team]})", "",
                   "| # | slot | pin | io_type | cell | orient | DVDD seg | project-side terminals | check |",
                   "|---|---|---|---|---|---|---|---|---|"]
            for r in sel:
                md.append(f"| {r['pin_no']} | {r['slot']} | `{r['pin_name']}` | {r['io_type']} | "
                          f"{r['cell'].replace('gf180mcu_fd_io__', '')} | {r['def_orient']} {r['flip']} | "
                          f"{r['dvdd_segment']} | {r['project_terminals']} | "
                          f"{'OK' if r['status'] == 'OK' else 'FAIL: ' + r['problems']} |")
        else:
            md += ["## Unused slots (asig_5p0 placeholder)", "",
                   ", ".join(f"{r['slot']} ({'OK' if r['status'] == 'OK' else 'FAIL'})" for r in sel)]
        md.append("")
    (out / f"{name}_pad_table.md").write_text("\n".join(md) + "\n")

    print(f"pad verification: {88 - failures}/88 OK")
    for r in rows:
        if r["status"] != "OK":
            print(f"  FAIL {r['slot']} {r['team']} {r['pin_name']}: {r['problems']}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
