# Chip 13: project pins against the pad terminals (2026-12-01)

One row per pad terminal. Each row compares where the project DEF puts the terminal with
what the project's submitted GDS has there.

| Team | Block | Size (um) | GDS | Terminals reached |
|---|---|---|---|---|
| E01 | A | 1110 x 1110 | `p1_snn` `6261090`, `gds/snn_top.gds` | 0 / 86 |
| E02 | A20 | 905 x 1110 | `p2_dbs_afe` `9528051`, `gds/dbs_afe_top.gds` | 0 / 37 |
| E03 | CV7 | 705 x 1110 | `p3_ble_tx` `19fd693`, `build/gds/A01_topcell.gds` | 22 / 22 |

## Where the terminals come from

The project DEFs were made with the organizer's `chipathon-build-project-defs`
(`d-m-bailey/padring_chipathon2026`, branch `agent/project-padframe-makefile` at `bdabf48`).
A is an official block type. A20 and CV7 are the chip 13 width-only types; they were
added to `blocks.data` locally for this run and are not upstream yet.

Every terminal is a Metal2 rectangle, 1 um deep, at the block edge (DEF units: 200 per um).
Integration does no top-level routing, so a pad connects only where the project's Metal2
touches its terminal.

## Columns

| Column | Meaning |
|---|---|
| `slot` | pad slot in the padring (W = west edge, N = north edge, block-local NW frame) |
| `project_pin` | pin name the organizer's tool generates from `info.yaml` (`<pin>_<CTRL>` for pad controls) |
| `cell`, `terminal` | GF180 IO cell and its terminal |
| `kind` | `signal` (A / Y / ASIG5V), `control` (PU, PD, OE, ...), `power` (DVDD / DVSS) |
| `wanted` | edge and span of the terminal in block coordinates (um) |
| `current label` | first top-level label with that name in the GDS: position, edge, layer/purpose. `NONE` = no such label |
| `Metal2 at wanted rect` | `M2@pad` if any Metal2 in the GDS touches the terminal rectangle, `-` if none |
| `rects` | number of Metal2 rectangles for the terminal (power and analog pads have several fingers) |

A row is fine when it shows `M2@pad` and the label sits on the wanted edge.

Note on E01 row N08 (VSSA): `M2@pad` there is not a connection. The VT and Imon pins
(x 739.2-739.76 and 753.76-754.32) overlap the VSSA fingers, which would short them to VSSA.

## Rerun

```
GDS=<project gds> IFACE=<TEAM>_<TYPE>_interface.yaml klayout -b -r pindetail.py
```

The interface YAML is written next to each DEF by `chipathon-build-project-defs`.
