# Chip 13: project DEFs and interface files (2026-12-01)

The pin geometry each chip 13 project must match. Integration does no top-level routing:
a pad connects only where the project's Metal2 touches its terminal, so the project GDS
must have Metal2 (with the pin label) on every rectangle in its DEF.

| Team | Block type | Size (um) | Pads | DEF pins | Pin order from |
|---|---|---|---|---|---|
| E01 | A (official) | 1110 x 1110 | 21 (W12-W22, N01-N10) | 86 | `p1_snn` `info.yaml` |
| E02 | A20 | 905 x 1110 | 20 (W12-W22, N01-N09) | 37 | `p2_dbs_afe` `info.yaml` at `9528051` |
| E03 | CV7 | 705 x 1110 | 7 (N07-N13) | 22 | `p3_ble_tx` `info.yaml` without `v_ctrl` |

## How they were made

- Generator: the organizer's `chipathon-build-project-defs`
  (`d-m-bailey/padring_chipathon2026`, branch `agent/project-padframe-makefile` at `bdabf48`).
- A is an official block type. A20 and CV7 are the chip 13 width-only types (floorplan v9);
  they were added to `blocks.data` for this run and are not upstream yet. Once the organizer
  accepts them, the official DEFs should come out the same as long as the pin order is unchanged.
- E03: `v_ctrl` is left out. It uses pad N06 through a strap drawn by hand after integration,
  so E03's `info.yaml` needs `v_ctrl` removed to match.

## Format

- Block-local coordinates, NW frame: pads on the west (x = 0) and north (y = top) edges.
  The flow mirrors or rotates blocks placed in other corners.
- `UNITS DISTANCE MICRONS 200`. Every pin is one or more Metal2 rectangles, 1 um deep from the
  block edge.
- Pin names are the ones the padframe tool generates: `<pin>` for the pad's Y (inputs) or the
  pad itself (power, analog); `<pin>_OUT` / `<pin>_IN` for a bidirectional pad's A / Y;
  `<pin>_<CTRL>` for the pad controls (PU, PD, OE, IE, CS, SL, PDRV0, PDRV1), which the project
  must drive. Bus bits: `out_OE[0]`, `data_PU[0]`.
- `*_interface.yaml`: the same pins with the pad slot, IO cell, cell terminal, chip coordinates
  (`top_level`) and block coordinates (`translated_user`, equal to the DEF). The two
  `source_*` fields hold file names only; the local paths were removed.

## E01 and LibreLane

`E01_A_librelane.def` is `E01_A.def` with the 8 Metal2 fingers of `Imon` and of `VT` each
merged into one bar (`python3 merge_pins.py E01_A.def E01_A_librelane.def`). With the original
DEF as `FP_DEF_TEMPLATE`, detailed routing stops with
`[DRT-0302] Unsupported multiple pins on bterm Imon`. The bar covers every finger, so it still
meets the whole pad terminal.

Tested in a full local LibreLane run (3.0.0.dev43) with `FP_DEF_TEMPLATE` = `E01_A_librelane.def`
and `FP_TEMPLATE_MATCH_MODE` = `strict`: all 82 signal and control pins land on their terminals,
and DRC and LVS are clean. Notes:

- strict mode needs every DEF signal pin as a top-level port, including all `<pin>_<CTRL>`.
- Leave `FP_TEMPLATE_COPY_POWER_PINS` off: with strict mode it stops the flow, because the PDN
  step has already made the power pins. The template does not connect power; VDDD, VSSD, VDDA
  and VSSA need their own Metal2 at the pad fingers, joined to the PDN.
- A warning that the template die area differs from the design (11100 vs 1110) is a units
  display issue (DEF 200 per um, database 2000); the pin coordinates are correct.
