# Chip 13 (class tapeout, floorplan v9)

| Folder | What it is |
|---|---|
| `integration/` | chip configuration, pinned project sources, scripts and outputs of the chip padring |
| `padded_2026-12-01/` | each project with its own pads (GDS + netlist), for post-PEX simulation with the pads |
| `project_defs_2026-12-01/` | the project DEFs and interface files (pin geometry each project must match) |
| `pin_positions_2026-12-01/` | per-terminal tables: project GDS against the pad terminals |
| `d16_wrapper/` | `rot_top`, the wrapper that puts D16's unchanged macro on the A block pin order |
