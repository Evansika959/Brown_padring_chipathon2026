# Chip 13 integration (floorplan v9)

Five class projects share one GF180MCU padring (2935 x 2935 um, 88 pads). This folder holds the
chip configuration, the pinned project sources, the scripts that build the chip padring and the
per-project padded layouts, and their outputs.

![floorplan](out/chip13_floorplan.png)

| Team | Project | Block | Quadrant | Chip pad slots | Source (commit) | Top cell |
|---|---|---|---|---|---|---|
| A13 | SAR ADC | BV 605 x 1110 | NW | W12-W22, N01-N03 | `hungry-chippos-chipathon-2026` `5024521` | `adc_top` |
| E03 | BLE TX | CV7 705 x 1110 | NW | N07-N13 (+ N06 by hand) | `gf180-ble-tx` `19fd693` | `E03` |
| E02 | DBS AFE | A20 905 x 1110 | NE | E12-E22, N22-N14 | `ENGN2912E_Project` `f0d37fb` | `dbs_afe_top` |
| E01 | SNN | A 1110 x 1110 | SW | W11-W01, S01-S10 | `engn2912e-project` `6261090` | `snn_top` |
| D16 | Root of Trust | A 1110 x 1110 | SE | E11-E01, S22-S16 | `low-power-RoT` `c2b56e0` + wrapper `../d16_wrapper` | `rot_top` |

Status on 2026-12-01: the padring builds and all 88 pads pass `verify_pads.py`. Every project GDS
fits its block. Pad terminals that the project's Metal2 reaches (from `make_padded.py`):
A13 99/99, E03 22/22, E02 37/37, D16 141/141, E01 0/86.

## Files

| Path | What it is |
|---|---|
| `integration.yaml` | which project goes in which block and quadrant |
| `base_chip.yaml` | die and block types (origins and sizes); A20 and CV7 are the chip 13 width-only types |
| `chip13_blocks.patch` | the same two types for `blocks.data` in the organizer's repo (slot lists) |
| `sources.yaml` | each project's repository and the commit used |
| `pinlists/` | pin lists used instead of the team's `info.yaml`: E03 (7 pins, `v_ctrl` left out), D16 (wrapper pin order) |
| `gds_override/D16.gds.gz` | link to `../d16_wrapper/rot_top.gds.gz`, used instead of D16's own GDS |
| `scripts/` | `fetch_sources.py`, `build_chip.py`, `verify_pads.py`, `draw_floorplan.py`, `klayout_helper.py`, `make_padded.py`, `padded_klayout.py` |
| `out/` | padring DEF / Verilog / config / SVG, pad map, pad check table, report, pictures. The padring GDS (17 MB) and the preview GDS (71 MB) are not committed; `build_chip.py` writes them |
| `../padded_2026-12-01/` | per-project layouts with their pads, for post-PEX simulation (see its README) |

## Run

Tools: Python 3 with PyYAML and matplotlib, KLayout, and the organizer's repository with the padring
tool built:

```bash
git clone -b agent/project-padframe-makefile https://github.com/d-m-bailey/padring_chipathon2026 padring_tools
cd padring_tools && git checkout bdabf48 && git apply <this folder>/chip13_blocks.patch
cmake -S . -B build -G Ninja -DCMAKE_CXX_FLAGS="-include cstdint" && ninja -C build padring
```

Then, from this folder:

```bash
export PADRING_REPO=/path/to/padring_tools PDK_ROOT=/foss/pdks   # PDK_ROOT holds gf180mcuD
python3 scripts/fetch_sources.py          # clones every project at its pinned commit into data/
python3 scripts/build_chip.py             # padring, pad map, checks, preview GDS, pictures -> out/
python3 scripts/make_padded.py --out ../padded_<date>   # per-project padded layouts
```

To move a project to a newer commit, change `sources.yaml` and run the three steps again.

## Notes

- `build_chip.py` reuses the organizer's full-chip functions (slot transforms, break and
  power-group rules, padring generation, orientation checks, def2stream). It leaves out the
  canonical project DEFs and the strict PR-boundary checks, so it runs before every project is
  final. Once A20 and CV7 are accepted upstream, the official `Makefile.fullchip` flow applies.
- Rails, as the organizer's padring (`bdabf48`) builds them: the brk5 cells cut DVDD, DVSS and VDD
  but let VSS through. In each break-delimited group, DVDD and VDD come from the group's power pad
  and DVSS from its ground pad. The VSS rail runs around the whole ring, so every ground pad on the
  chip is one net. `verify_pads.py` checks exactly this.
- E01 has two groups (VDDA/VSSA on S07-S10, VDDD/VSSD on W11-S06). Because of the shared VSS rail,
  VSSA and VSSD are joined in the pad ring.
- E03 `v_ctrl` uses pad N06, between the brk5 cells after A13's N03 and before E03's N07. That ring
  segment has no power or ground pad, so N06's DVDD, VDD and DVSS rails float in the current
  padring (only VSS runs through). Its ESD diode to DVDD therefore goes to a floating rail.
