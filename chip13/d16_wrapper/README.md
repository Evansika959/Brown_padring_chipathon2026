# D16 wrapper `rot_top` (2026-11-28)

The flow rotates SE blocks 180 deg and has no top-level routing. D16's GDS
(`top_pd_min_logiconly_qspi_areaopt2`, 951 x 969) has its pins on the E and S
edges, so in the NW frame they face away from the pads. `rot_top` fixes this
without touching that GDS: it is a 1110 x 1110 cell that places the macro once,
rotated 180 deg at (1110, 968.615), and wires every pad terminal.

## Files

| File | Goes to (p5_rot repo) | What it is |
|---|---|---|
| `rot_top.gds.gz` (gzip of rot_top.gds) | `gds/rot_top.gds` | wrapper + unchanged macro, one top cell, PR 0/0 = (0,0)-(1110,1110) |
| `rot_top.v` | `verilog/gl/rot_top.v` | wrapper netlist: 141 terminals, macro instance, tie-offs as `assign` |
| `lvs_config.json` | `lvs_config.json` | `TOP_SOURCE` = rot_top, both netlists |
| `info_proposed_order.yaml` | `info.yaml` (pins section) | pad order = pin order on the macro |
| `gen_rot_top.py` | (keep for re-runs) | KLayout script that builds `rot_top.gds` |
| `D16_A.def`, `D16_A_interface.yaml` | reference | project DEF / interface for the new order |

Rebuild: `GDS=<macro gds> IFACE=D16_A_interface.yaml OUT=rot_top.gds klayout -b -r gen_rot_top.py` (the copy here is gzipped: `gunzip -k rot_top.gds.gz`)

## Pad controls (same method as A13: tied straight to the rails)

- output pads (bi_t): `OE`=VDD; `IE`, `PU`, `PD`, `CS`, `SL`, `PDRV0`, `PDRV1` = VSS (4 mA drive); `_IN` is a labelled stub
- qspi_io_i[0..3] (bi_t used as input): `IE`=VDD; `OE`, `OUT`, `PU`, `PD`, `CS`, `SL`, `PDRV*` = VSS
- rst_ni, uart_rx_i (in_c), clk_i (in_s): `PU`=`PD`=VSS (no pulls; change if a pull-up is wanted on rst_ni / uart_rx_i)

## Checked

- interface: 141/141 terminals present, all on the pad-facing edge
- connectivity (KLayout extraction of the wrapper channels + macro edge): 16/16 signals reach their macro pins,
  exactly two power nets (VDD with 13 ties + pad + macro VDD; VSS with 101 ties + pad + macro VSS), no shorts
- GF180 BEOL DRC, 5LM / variant D, on the wrapper region: clean (CUP rules skipped: they need KLayout >= 0.29)
- chip trial: 88/88 pads, rot_top 1110 x 1110, edges reach all D16 pads

## Not checked

- LVS: needs D16's own flow (Magic/Netgen). Watch the tie-off `assign`s and the macro netlist having no VDD/VSS ports.
- antenna, full-chip DRC with fill.
