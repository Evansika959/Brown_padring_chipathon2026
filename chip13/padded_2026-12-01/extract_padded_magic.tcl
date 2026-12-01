# Extract <TEAM>_padded.gds with Magic: the project with parasitics, the pad cells as black boxes.
#
#   export PDK_ROOT=/foss/pdks PADDED=E02_padded.gds.gz     # your file
#   magic -dnull -noconsole -rcfile $PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc extract_padded_magic.tcl
#
# Output: <TEAM>_padded.pex.spice, subcircuit <TEAM>_padded. Its ports are the bond-pad labels.
# Every pad cell is an X instance of gf180mcu_fd_io__<cell>, with the ports in the order of
# libs.ref/gf180mcu_fd_io/spice/gf180mcu_fd_io.spice, so include that file in the testbench.
# Optional: EXT_MODE=rc for R+C extraction (slower), default C only (cthresh 0).
set pdk $::env(PDK_ROOT)/gf180mcuD
set gds $::env(PADDED)
set top [regsub {\.gds(\.gz)?$} [file tail $gds] ""]
set mode [expr {[info exists ::env(EXT_MODE)] ? $::env(EXT_MODE) : "c"}]

# 1. pad cells as abstract views (LEF) so that extraction does not descend into them
foreach f [lsort [glob $pdk/libs.ref/gf180mcu_fd_io/lef/gf180mcu_fd_io__*.lef]] { lef read $f }
foreach c [cellname list allcells] {
    if {[string match gf180mcu_fd_io__* $c]} { load $c; property LEFview true }
}
# 2. the padded layout; keep the LEF views of the pad cells
gds noduplicates true
gds readonly true
gds read $gds
load $top
# 3. pad ports in the PDK subcircuit order
readspice $pdk/libs.ref/gf180mcu_fd_io/spice/gf180mcu_fd_io.spice
load $top
select top cell
# 4. extract
extract no all
extract do local
extract do capacitance
extract do coupling
extract do adjust
extract do unique
extract all
feedback save ${top}.ext_feedback.txt
ext2spice lvs
ext2spice cthresh 0
ext2spice subcircuit top on
ext2spice blackbox on
if {$mode eq "rc"} {
    ext2sim labels on
    ext2sim
    extresist tolerance 10
    extresist all
    ext2spice extresist on
}
ext2spice -o ${top}.pex.spice
# drop the empty black-box .subckt entries of the pad cells, so that the PDK subcircuits
# (gf180mcu_fd_io.spice) are used whatever the include order
set fh [open ${top}.pex.spice r]; set txt [read $fh]; close $fh
set n [regsub -all {\* Black-box entry subcircuit for (\S+) abstract view\n\.subckt [^\n]*\n(\+[^\n]*\n)*\.ends\n} $txt \
    "* \\1: PDK subcircuit from gf180mcu_fd_io.spice\n" txt]
set fh [open ${top}.pex.spice w]; puts -nonewline $fh $txt; close $fh
puts "wrote ${top}.pex.spice ($n pad black-box entries removed)"
quit -noprompt
