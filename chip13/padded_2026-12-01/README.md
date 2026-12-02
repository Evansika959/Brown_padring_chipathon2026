# Chip 13: each project with its own pads, for post-PEX simulation (2026-12-01)

On chip 13 there is no top-level routing: each project pin meets a GF180 IO cell by abutment.
To simulate a project with its pads, each folder here holds a layout of the project together
with exactly the pad cells it gets on the chip.

`<TEAM>_padded.gds.gz` (top cell `<TEAM>_padded`) contains:

- your top cell, unchanged, at (0, 0), as in your block frame (pads on the west and north edges);
- `<TEAM>_padring_part`: every padring cell of your pad group, cut out of the chip 13 padring
  (pads, fillers, the corner cell, and the brk5 cells at both ends). The cells are placed in your
  block frame, so for blocks in the NE, SW and SE corners they are mirrored or rotated back.
  Electrically they are the same as on the chip;
- one port label per pad (see `<TEAM>_padded_ports.csv`):
  - digital pads (bi_t, in_c, in_s): `<pin>_PAD`, on the Metal5 PAD pin (the bond pad);
  - analog, power and ground pads (asig_5p0, dvdd, dvss): the pin name (`E[3]`, `VDD`), on the
    pad's own Metal2 terminal next to your block. In these cells the bond pad is the same net.

The pad ring here was built from the organizer's padring tool and checks; see `../integration`.

| Team | Top cell | Pads | Padring cells | Pad terminals your Metal2 reaches | Notes |
|---|---|---|---|---|---|
| A13 | `adc_top` | 14 (W12-W22, N01-N03) | 95 | 99 / 99 | commit `5024521` |
| E03 | `E03` | 7 (N07-N13) | 47 | 22 / 22 | `v_ctrl` (pad N06) is not in this layout |
| E02 | `dbs_afe_top` | 20 (W12-W22, N01-N09) | 131 | 37 / 37 | PEX tested, see below |
| E01 | `snn_top` | 21 (W12-W22, N01-N10) | 137 | **0 / 86** | the pins are not at the pads yet (see below) |
| D16 | `rot_top` | 18 (W12-W22, N01-N07) | 119 | 141 / 141 | the `rot_top` wrapper (`../d16_wrapper`) around your macro |

## Files in each folder

| File | What it is |
|---|---|
| `<TEAM>_padded.gds.gz` | the layout (KLayout and Magic read the .gz directly) |
| `<TEAM>_padded.png` | picture of it |
| `<TEAM>_padded_ports.csv` | the port labels: name, pad slot, cell, position, layer |
| `<TEAM>_padded_terminals.csv` | every pad terminal facing your block (one row per Metal2 finger): the pin name the organizer's tool expects, its rectangle in your block (the same as your project DEF), whether your Metal2 is there, the label found there, and other nets touching it |
| `<top>_padded.spice` | the same circuit as a netlist, without layout parasitics: the PDK pad subcircuits wired to your top subcircuit, the way the padring wires them |

`extract_padded_magic.tcl` (this folder) is an example extraction script for any of the layouts.

## Rails (as in the chip padring)

- Your pads form one group between brk5 cells (E01 has two). In a group, DVDD and VDD of every
  pad are the group's power pad, and DVSS is its ground pad.
- brk5 cells cut DVDD, DVSS and VDD but let VSS through, so VSS runs around the whole ring and
  every ground pad on the chip is one net. In the netlists, a second ground pad of the same
  project is joined to the first with a 0 V source (`VRAIL_...`).
- The power and ground nets only reach your circuit through your Metal2 on the dvdd / dvss pad
  fingers.

## How to run post-PEX simulation with the pads

1. Extract `<TEAM>_padded`. Keep the pad cells as black boxes and model them with the PDK
   subcircuits (`libs.ref/gf180mcu_fd_io/spice/gf180mcu_fd_io.spice`). They are large ESD
   structures, and your PEX deck is set up for your circuit, not for them.
   - Magic: `extract_padded_magic.tcl` reads the pad cells from their LEF (abstract) views, then
     the GDS, sets the pad port order from the PDK SPICE file with `readspice`, and writes
     `<TEAM>_padded.pex.spice`:
     ```
     export PDK_ROOT=/foss/pdks PADDED=E02_padded.gds.gz
     magic -dnull -noconsole -rcfile $PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc extract_padded_magic.tcl
     ```
     The script does C extraction by default; `EXT_MODE=rc` adds resistance.
   - If you already have a PEX flow, run it on `<TEAM>_padded` instead of your top cell. Keep
     the settings it needs for your own circuit (for example E02's MIM correction) and add the
     black-box handling of the `gf180mcu_fd_io__*` cells.
2. Testbench: load the models, the pad subcircuits, your extracted netlist, and
   `.option wnflag=1`. Without the option, ngspice stops with "could not find a valid modelname"
   on the pads' `pfet_06v0` (nf > 1; the models are binned by W/NF).
   ```
   .include $PDK_ROOT/gf180mcuD/libs.tech/ngspice/design.ngspice
   .lib $PDK_ROOT/gf180mcuD/libs.tech/ngspice/sm141064.ngspice typical
   .lib $PDK_ROOT/gf180mcuD/libs.tech/ngspice/sm141064.ngspice diode_typical
   .lib $PDK_ROOT/gf180mcuD/libs.tech/ngspice/sm141064.ngspice res_typical
   .lib $PDK_ROOT/gf180mcuD/libs.tech/ngspice/sm141064.ngspice mimcap_typical
   .lib $PDK_ROOT/gf180mcuD/libs.tech/ngspice/sm141064.ngspice moscap_typical
   .include $PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_fd_io/spice/gf180mcu_fd_io.spice
   .include E02_padded.pex.spice
   .option wnflag=1 rshunt=1e12
   ```
   Include `gf180mcu_fd_io.spice` as above: `extract_padded_magic.tcl` leaves the pad cells out
   of its netlist on purpose. If the DC operating point of the whole block is slow to converge
   (floating nodes in filler or tie cells), `rshunt` helps, or start the transient with `uic`
   and ramp the supply.

   Ramp the supply slowly. Each dvdd and dvss pad has an RC-triggered ESD clamp between the
   rails. With a 100 ns ramp from 0 V the clamp turns on and draws about 1.8 A per pad for
   microseconds. With a 10 us ramp it draws about 0.6 nA (pad-only test, typical). Start from
   a DC operating point, or ramp over 10 us or more before you look at anything.
3. Drive the ports of `<TEAM>_padded`, which are the bond pads: supply on the power pad,
   stimulus on the `<pin>_PAD` nodes, your source models on the analog pins, a load on output
   pads. Optionally add a bond wire and package per pin (for example 2-5 nH and 1-2 pF) and say
   which values you used.
4. Compare with your results without pads, over corners and temperature (ESD leakage matters
   most hot).

Please report back: the with/without-pads comparison of your key numbers, supply bounce while
the digital pads toggle (with a bond-wire model), and the netlist and corners you used.

## Pad models: quick numbers (ngspice-45, typical)

| Check | Result |
|---|---|
| asig_5p0 capacitance at 1.65 V | 0.875 pF, flat from 1 kHz to 1 MHz |
| asig_5p0 leakage at 1.65 V | 0 at 27 C (no room-temperature reverse current in the model), 1.0 pA at 85 C, 53 pA at 125 C |
| in_s, PAD to Y | 1.45 ns |
| bi_t, A to PAD, 4 mA (PDRV = 00), 5 pF load | delay 3.6 ns, rise 10-90 % 2.9 ns |

## E02: extraction test

`extract_padded_magic.tcl` on `E02_padded.gds.gz` (Magic 8.3.576): 46 s, 4.8 MB netlist. The
top subcircuit has the 20 bond-pad ports, the padring part is wired to `dbs_afe_top` through
`E[3]`, `VDD`, `VSS`, `RSTN`, `DOUT_OUT` and the other pad pins, and every pad cell is an
instance of its PDK subcircuit. Magic reports 48 "Illegal overlap between mimcap and metal4"
in E02's own MIM cells (`cin_blk`, `cf1`, `ct`, ...). That is the MIM attachment E02's
`flow.py pex` corrects, so use your flow for the core. There were no errors at the pad
interface.

The extracted netlist then ran in ngspice-45 (typical, 27 C) with the models above: a 600 ns
transient from `uic`, supply ramped 0 to 3.3 V in 100 ns, `RSTN_PAD` stepped at 300 ns (39 min).
The reset reached `dbs_afe_top` through the in_s pad: its `RSTN` pin went from 0.01 V to 3.22 V.
The supply drew 3.66 A after the ramp: the two pad clamps (dvdd and dvss, 1.83 A each, the same
as a pad-only test with that ramp). So both supply pads are connected, but the ramp was too
fast, and the timing from this run is not a result.

## E01

Your current GDS (`6261090`) has no Metal2 at any of the 86 pad terminals, so nothing connects
yet. `E01_padded_terminals.csv` lists where each pin must be. In addition, the `VT` and `Imon`
labels sit on VSSA (N08) fingers (a short once VSSA is connected), and a `data[1]` label sits at the `addr_PD[0]` terminal. Rerun
LibreLane with `../project_defs_2026-12-01/E01_A_librelane.def` as `FP_DEF_TEMPLATE` (see the
README there), then regenerate this layout.

## E03

`v_ctrl` uses pad N06 through a strap drawn by hand after integration, so neither the layout
nor `E03_padded.spice` has it; it is an extra port of `E03_padded.spice`. N06 is in a ring
segment with no power or ground pad, so its DVDD, VDD and DVSS rails float (only VSS runs
through).

## Regenerating

`../integration/scripts/make_padded.py --out <folder>` (after `build_chip.py`); see
`../integration/README.md`.
