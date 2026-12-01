#!/usr/bin/env python3
"""Chip 13 integration: one chip-wide padring for the 5 class projects, plus a preview GDS.

This reuses the chipathon2026-system full-chip functions (slot transform, break
rules, padring generation, orientation checks, def2stream) but skips the parts
that need finished project data (canonical project DEFs, valid PR boundaries).
So it can run while some projects are still unfinished.

Pin lists come from pinlists/<TEAM>_info.yaml when that file exists,
otherwise from data/<TEAM>/info.yaml (the team's own file, fetched by fetch_sources.py).
A project GDS comes from gds_override/<TEAM>.gds[.gz] when present, otherwise from the
LAYOUT_FILE of the team's lvs_config.json.

Outputs (out/):
  chip13_padring.cfg / .def / .svg / .v / .gds   chip-wide padring
  chip13_pad_map.yaml / .json                    pad -> team/pin mapping
  chip13_pad_table.md / .csv                     every pad checked (verify_pads.py)
  chip13_preview.gds                             padring + project GDS, for KLayout
  chip13_floorplan.png, chip13_pads_<side>.png   pictures of the layout
  chip13_report.txt                              per-project status
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import yaml

from _paths import CHIP_DIR, DEFAULT_PDK, HERE, REPO, SYSTEM  # noqa: E402  (sets sys.path)

from chipathon2026_integration.errors import IntegrationError  # noqa: E402
from chipathon2026_integration.fullchip import (  # noqa: E402
    Placement,
    ProjectArtifacts,
    _validate_endpoint,
    _validate_placements,
    generate_chip_padring,
    json_dump,
    load_chip_request,
    prefix_name,
    transform_box,
    transform_slot,
    validate_padring_cell_orientations,
)
from chipathon2026_integration.info import load_info, validate_pins  # noqa: E402
from chipathon2026_integration.lvs import (  # noqa: E402
    get_layout_file,
    load_lvs_config,
    normalize_repo_path,
)
from chipathon2026_integration.padring_runner import required_lef_paths, run_padring  # noqa: E402



def find_gds(team_root: Path) -> Path | None:
    """LAYOUT_FILE from the team's lvs_config.json (info.yaml reference, or lvs_config.json)."""
    candidates = []
    try:
        ref = load_info(team_root / "info.yaml")["project"]["lvs_config"]
        candidates.append(team_root / normalize_repo_path(ref))
    except Exception:  # noqa: BLE001 - fall back to the default name
        pass
    candidates.append(team_root / "lvs_config.json")
    for lvs in candidates:
        if lvs.is_file():
            gds = team_root / normalize_repo_path(get_layout_file(load_lvs_config(lvs)))
            return gds if gds.is_file() else None
    return None


PAD_PITCH, PAD_HALF = 100, 37.5   # padring DEF: W/N slot k centre = 317.5 + 100 k (canonical NW), pad 75 um wide


def unreached_slots(variant, used: tuple[str, ...], box) -> tuple[list[str], list[str]]:
    """Canonical slots whose pad the project box (PR boundary, shifted to (0,0)) does not reach.

    A pin meets its pad only at the block edge facing the pad: W pads at local x = 0 over the pad's
    y span, N pads at local y = block height over the pad's x span. Returns (W misses, N misses).
    """
    w, h = box[2] - box[0], box[3] - box[1]
    ox, oy = (float(v) for v in variant.origin)
    vh = float(variant.height)
    miss_w, miss_n = [], []
    for slot in used:
        centre = 317.5 + PAD_PITCH * int(slot[1:])
        if slot[0] == "W" and h < centre - oy + PAD_HALF:
            miss_w.append(slot)
        if slot[0] == "N" and (h < vh or w < centre - ox + PAD_HALF):
            miss_n.append(slot)
    return miss_w, miss_n


def klayout(args: list[str]) -> None:
    subprocess.run(["klayout", "-b", *args], check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--integration", type=Path, default=Path("integration.yaml"))
    ap.add_argument("--data-root", type=Path, default=Path("data"))
    ap.add_argument("--pinlists", type=Path, default=Path("pinlists"))
    ap.add_argument("--gds-override", type=Path, default=Path("gds_override"),
                    help="<TEAM>.gds or <TEAM>.gds.gz here replaces the LAYOUT_FILE GDS")
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--tech-pdk", type=Path, default=DEFAULT_PDK)
    ap.add_argument("--padring", type=Path, default=REPO / "build/padring")
    ap.add_argument("--template", type=Path, default=SYSTEM / "padring_template.cfg")
    args = ap.parse_args()
    os.chdir(CHIP_DIR)          # all paths below are relative to chip13/integration
    out = args.out
    out.mkdir(parents=True, exist_ok=True)

    chip = load_chip_request(args.integration)
    name = chip.name
    status: dict[str, dict] = {}

    # 1. pins, capacity, endpoint rules, GDS lookup
    artifacts = []
    gds_jobs = []
    for req in chip.projects:
        team_root = args.data_root / req.team
        trial = args.pinlists / f"{req.team}_info.yaml"
        info_path = trial if trial.is_file() else team_root / "info.yaml"
        info = load_info(info_path)
        pins = tuple(validate_pins(info, io_cells=chip.io_cells))
        variant = chip.variant(req.variant)
        if len(pins) > len(variant.slots):
            raise IntegrationError(f"{req.team}: {len(pins)} pins > {req.variant} capacity {len(variant.slots)}")
        _validate_endpoint(req.team, variant, pins)
        override = next((p for p in (args.gds_override / f"{req.team}.gds", args.gds_override / f"{req.team}.gds.gz")
                         if p.exists()), args.gds_override / f"{req.team}.gds")
        gds = override if override.is_file() else find_gds(team_root)
        if gds is not None:
            gds_jobs.append({"team": req.team, "gds_path": str(gds)})
        status[req.team] = {
            "project_dir": req.team,
            "variant": req.variant, "quadrant": req.quadrant,
            "pins": len(pins), "slots": len(variant.slots),
            "pin_source": "pinlists/" + trial.name if trial.is_file() else "team info.yaml",
            "block_um": [str(variant.width), str(variant.height)],
            "gds": str(gds) if gds else None,
            "gds_source": f"gds_override/{override.name}" if override.exists() else "LAYOUT_FILE",
        }
        artifacts.append(ProjectArtifacts(req, info_path, None, gds, None, None, info, pins, None, None))

    # 2. measure the project GDS files (top cell, PR boundary 0/0, bbox)
    measure_json = out / f"{name}_gds_measure.json"
    json_dump(out / f"{name}_gds_jobs.json", {"projects": gds_jobs})
    klayout(["-rd", "mode=measure", "-rd", f"jobs={out / f'{name}_gds_jobs.json'}",
             "-rd", f"output={measure_json}", "-r", str(HERE / "klayout_helper.py")])
    measured = json.loads(measure_json.read_text())

    # 3. placements: reserve the whole block (conservative overlap / slot check)
    placements = []
    for art in artifacts:
        req = art.request
        variant = chip.variant(req.variant)
        block = (variant.origin[0], variant.origin[1],
                 variant.origin[0] + variant.width, variant.origin[1] + variant.height)
        transformed = transform_box(block, req.quadrant, chip.diearea)
        slots = tuple(transform_slot(s, req.quadrant) for s in variant.slots[:len(art.pins)])
        m = measured.get(req.team)
        st = status[req.team]
        st["transformed_block_um"] = [str(v) for v in transformed]
        st["slots_used"] = list(slots)
        st["slots_unused"] = [transform_slot(s, req.quadrant) for s in variant.slots[len(art.pins):]]
        if m is None:
            st["gds_check"] = "NO GDS"
        else:
            st["top_cell"] = m["top_cell"]
            st["gds_bbox_um"] = m["bbox"]
            st["pr_boundary_um"] = m["prboundary"]
            box = m["prboundary"] or m["bbox"]
            w, h = Decimal(str(box[2])) - Decimal(str(box[0])), Decimal(str(box[3])) - Decimal(str(box[1]))
            problems = []
            if m["prboundary"] is None:
                problems.append("no PR_bndry (0/0) in top cell")
            elif Decimal(str(box[0])) != 0 or Decimal(str(box[1])) != 0:
                problems.append("PR_bndry not at (0,0)")
            if w > variant.width or h > variant.height:
                problems.append(f"{w}x{h} does not fit {variant.width}x{variant.height}")
            else:
                miss_w, miss_n = unreached_slots(variant, variant.slots[:len(art.pins)],
                                                 [float(v) for v in box])
                misses = [transform_slot(x, req.quadrant) for x in miss_w + miss_n]
                if misses:
                    problems.append(f"edges miss {len(misses)} pads: {misses[0]}..{misses[-1]}")
                st["pads_unreached"] = misses
            st["gds_check"] = "OK" if not problems else "; ".join(problems)
            st["gds_size_um"] = [str(w), str(h)]
        top = (m or {}).get("top_cell", f"{req.team}_top")
        placements.append(Placement(art, top, prefix_name(req.team, top), block, transformed, slots))
    _validate_placements(chip, placements)

    # 4. chip-wide padring
    cfg, mapping = generate_chip_padring(chip, placements, args.template)
    cfg_path = out / f"{name}_padring.cfg"
    map_yaml, map_json = out / f"{name}_pad_map.yaml", out / f"{name}_pad_map.json"
    cfg_path.write_text(cfg)
    ring_def, ring_svg, ring_v = (out / f"{name}_padring.{ext}" for ext in ("def", "svg", "v"))
    map_yaml.write_text(yaml.safe_dump(mapping, sort_keys=False))
    run_padring(padring_exe=args.padring, tech_pdk=args.tech_pdk, cfg=cfg_path,
                output_def=ring_def, output_svg=ring_svg, output_verilog=ring_v,
                mapping_path=map_yaml, def_dbu=0.005)
    lefs = required_lef_paths(args.tech_pdk)
    orient = validate_padring_cell_orientations(ring_def, mapping, lefs)
    map_yaml.write_text(yaml.safe_dump(mapping, sort_keys=False))
    json_dump(map_json, mapping)

    # 5. padring GDS (same def2stream call as the full-chip flow)
    ring_gds = out / f"{name}_padring.gds"
    subprocess.run([
        "klayout", "-zz", "-rd", f"design_name={name}_padring", "-rd", f"in_def={ring_def}",
        "-rd", "lef_files=" + " ".join(map(str, lefs)),
        "-rd", f"in_files={args.tech_pdk / 'libs.ref/gf180mcu_fd_io/gds/gf180mcu_fd_io.gds'}",
        "-rd", "seal_file=", "-rd", f"out_file={ring_gds}",
        "-rd", f"tech_file={args.tech_pdk / 'libs.tech/klayout/tech/gf180mcu.lyt'}",
        "-rd", f"layer_map={args.tech_pdk / 'libs.tech/klayout/tech/gf180mcu.map'}",
        "-rd", "output_dbu=0.005", "-rd", f"csv_file={out / f'{name}_padring_raw.csv'}",
        "-rd", f"mapping_file={map_json}", "-rd", "marker_layer=37", "-rd", "marker_datatype=0",
        "-r", str(REPO / "Workshop_CASS/def2stream.py"),
    ], check=True)

    # 6. preview GDS: padring + project GDS that fit their block, mirrored into their quadrant
    layout_doc = {
        "chip": name, "diearea": [str(v) for v in chip.diearea], "padring_gds": str(ring_gds),
        "projects": [
            {"team": t, "gds_path": s["gds"], "top_cell": s.get("top_cell"),
             "variant": s["variant"], "quadrant": s["quadrant"],
             "origin": [str(v) for v in chip.variant(s["variant"]).origin],
             "block": s["transformed_block_um"], "gds_check": s["gds_check"],
             "project_dir": s["project_dir"], "pins": s["pins"], "slots": s["slots"],
             "pin_source": s["pin_source"], "gds_source": s["gds_source"],
             "pads_unreached": s.get("pads_unreached", []),
             "gds_box_local": s.get("pr_boundary_um") or s.get("gds_bbox_um")}
            for t, s in status.items()
        ],
    }
    json_dump(out / f"{name}_layout.json", layout_doc)
    klayout(["-rd", "mode=preview", "-rd", f"jobs={out / f'{name}_layout.json'}",
             "-rd", f"output={out / f'{name}_preview.gds'}", "-r", str(HERE / "klayout_helper.py")])

    # 7. picture + report
    verify = subprocess.run([sys.executable, str(HERE / "verify_pads.py"), str(out)])
    subprocess.run([sys.executable, str(HERE / "draw_floorplan.py"), str(out / f"{name}_layout.json"),
                    str(out / f"{name}_pad_check.json"), str(ring_def), str(args.tech_pdk), str(out / name)],
                   check=True)
    if verify.returncode != 0:
        print(f"WARNING: pad verification failed, see out/{name}_pad_table.md", file=sys.stderr)
    lines = [f"Chip: {name}   die {chip.diearea[2]} x {chip.diearea[3]} um   padring: OK "
             f"({mapping['pin_count']} project pads, {len(mapping['breaks'])} break records, "
             f"{len(orient)} pad orientations checked)", ""]
    for team, s in status.items():
        lines += [
            f"[{team}] {s['project_dir']}  {s['variant']} {s['quadrant']}  pins {s['pins']}/{s['slots']}  ({s['pin_source']})",
            f"    block {s['block_um'][0]} x {s['block_um'][1]} um at {s['transformed_block_um']}",
            f"    slots {s['slots_used'][0]}..{s['slots_used'][-1]}"
            + (f"   unused: {', '.join(s['slots_unused'])}" if s['slots_unused'] else ""),
            f"    GDS ({s['gds_source']}): {s.get('top_cell', '-')} size {s.get('gds_size_um', '-')} -> {s['gds_check']}",
        ]
    used = sum(len(s["slots_used"]) + len(s["slots_unused"]) for s in status.values())
    lines += ["", f"Slots reserved by blocks: {used}/88"]
    (out / f"{name}_report.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (IntegrationError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
