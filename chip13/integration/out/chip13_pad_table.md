# chip13: pad table (88 slots)

Checks per pad: cell type, orientation/FLIP, PDK LEF, GDS pad marker, DEF project ports, Verilog cell + DVDD/DVSS. Result: 88/88 OK.

## A13 (A13)

| # | slot | pin | io_type | cell | orient | DVDD seg | project-side terminals | check |
|---|---|---|---|---|---|---|---|---|
| 1 | W12 | `VSS` | ground | dvss | E  | W13 | VSS | OK |
| 2 | W13 | `VDD` | power | dvdd | E  | W13 | VDD | OK |
| 3 | W14 | `CLK` | input_schmitt | in_s | E  | W13 | CLK_PU CLK_PD CLK | OK |
| 4 | W15 | `RST_N` | input_cmos | in_c | E  | W13 | RST_N_PU RST_N_PD RST_N | OK |
| 5 | W16 | `EOC` | bidirectional | bi_t | E  | W13 | EOC_CS EOC_SL EOC_IE EOC_OE EOC_PU EOC_PD EOC_OUT EOC_PDRV0 EOC_PDRV1 EOC_IN | OK |
| 6 | W17 | `BIT_0` | bidirectional | bi_t | E  | W13 | BIT_0_CS BIT_0_SL BIT_0_IE BIT_0_OE BIT_0_PU BIT_0_PD BIT_0_OUT BIT_0_PDRV0 BIT_0_PDRV1 BIT_0_IN | OK |
| 7 | W18 | `BIT_1` | bidirectional | bi_t | E  | W13 | BIT_1_CS BIT_1_SL BIT_1_IE BIT_1_OE BIT_1_PU BIT_1_PD BIT_1_OUT BIT_1_PDRV0 BIT_1_PDRV1 BIT_1_IN | OK |
| 8 | W19 | `BIT_2` | bidirectional | bi_t | E  | W13 | BIT_2_CS BIT_2_SL BIT_2_IE BIT_2_OE BIT_2_PU BIT_2_PD BIT_2_OUT BIT_2_PDRV0 BIT_2_PDRV1 BIT_2_IN | OK |
| 9 | W20 | `BIT_3` | bidirectional | bi_t | E  | W13 | BIT_3_CS BIT_3_SL BIT_3_IE BIT_3_OE BIT_3_PU BIT_3_PD BIT_3_OUT BIT_3_PDRV0 BIT_3_PDRV1 BIT_3_IN | OK |
| 10 | W21 | `BIT_4` | bidirectional | bi_t | E  | W13 | BIT_4_CS BIT_4_SL BIT_4_IE BIT_4_OE BIT_4_PU BIT_4_PD BIT_4_OUT BIT_4_PDRV0 BIT_4_PDRV1 BIT_4_IN | OK |
| 11 | W22 | `BIT_5` | bidirectional | bi_t | E  | W13 | BIT_5_CS BIT_5_SL BIT_5_IE BIT_5_OE BIT_5_PU BIT_5_PD BIT_5_OUT BIT_5_PDRV0 BIT_5_PDRV1 BIT_5_IN | OK |
| 12 | N01 | `BIT_6` | bidirectional | bi_t | S  | W13 | BIT_6_CS BIT_6_SL BIT_6_IE BIT_6_OE BIT_6_PU BIT_6_PD BIT_6_OUT BIT_6_PDRV0 BIT_6_PDRV1 BIT_6_IN | OK |
| 13 | N02 | `BIT_7` | bidirectional | bi_t | S  | W13 | BIT_7_CS BIT_7_SL BIT_7_IE BIT_7_OE BIT_7_PU BIT_7_PD BIT_7_OUT BIT_7_PDRV0 BIT_7_PDRV1 BIT_7_IN | OK |
| 14 | N03 | `VIN` | analog | asig_5p0 | S  | W13 | VIN | OK |

## E03 (E03)

| # | slot | pin | io_type | cell | orient | DVDD seg | project-side terminals | check |
|---|---|---|---|---|---|---|---|---|
| 1 | N07 | `vss` | ground | dvss | S  | N13 | vss | OK |
| 2 | N08 | `reset_n` | input_cmos | in_c | S  | N13 | reset_n_PU reset_n_PD reset_n | OK |
| 3 | N09 | `clk` | input_schmitt | in_s | S  | N13 | clk_PU clk_PD clk | OK |
| 4 | N10 | `clk_fdbk` | bidirectional | bi_t | S  | N13 | clk_fdbk_CS clk_fdbk_SL clk_fdbk_IE clk_fdbk_OE clk_fdbk_PU clk_fdbk_PD clk_fdbk_OUT clk_fdbk_PDRV0 clk_fdbk_PDRV1 clk_fdbk_IN | OK |
| 5 | N11 | `Tx` | input_cmos | in_c | S  | N13 | Tx_PU Tx_PD Tx | OK |
| 6 | N12 | `ANT` | analog | asig_5p0 | S  | N13 | ANT | OK |
| 7 | N13 | `vdd` | power | dvdd | S  | N13 | vdd | OK |

## E02 (E02)

| # | slot | pin | io_type | cell | orient | DVDD seg | project-side terminals | check |
|---|---|---|---|---|---|---|---|---|
| 1 | E12 | `E[3]` | analog | asig_5p0 | FE FLIP | E22 | E[3] | OK |
| 2 | E13 | `IPG[2]` | analog | asig_5p0 | FE FLIP | E22 | IPG[2] | OK |
| 3 | E14 | `REC[2]` | analog | asig_5p0 | FE FLIP | E22 | REC[2] | OK |
| 4 | E15 | `E[2]` | analog | asig_5p0 | FE FLIP | E22 | E[2] | OK |
| 5 | E16 | `VSS` | ground | dvss | FE FLIP | E22 | VSS | OK |
| 6 | E17 | `RSTN` | input_schmitt | in_s | FE FLIP | E22 | RSTN_PU RSTN_PD RSTN | OK |
| 7 | E18 | `SCLK` | input_schmitt | in_s | FE FLIP | E22 | SCLK_PU SCLK_PD SCLK | OK |
| 8 | E19 | `DIN` | input_cmos | in_c | FE FLIP | E22 | DIN_PU DIN_PD DIN | OK |
| 9 | E20 | `CS` | input_cmos | in_c | FE FLIP | E22 | CS_PU CS_PD CS | OK |
| 10 | E21 | `DOUT` | bidirectional | bi_t | FE FLIP | E22 | DOUT_CS DOUT_SL DOUT_IE DOUT_OE DOUT_PU DOUT_PD DOUT_OUT DOUT_PDRV0 DOUT_PDRV1 DOUT_IN | OK |
| 11 | E22 | `VDD` | power | dvdd | FE FLIP | E22 | VDD | OK |
| 12 | N22 | `E[0]` | analog | asig_5p0 | FS FLIP | E22 | E[0] | OK |
| 13 | N21 | `REC[0]` | analog | asig_5p0 | FS FLIP | E22 | REC[0] | OK |
| 14 | N20 | `IPG[0]` | analog | asig_5p0 | FS FLIP | E22 | IPG[0] | OK |
| 15 | N19 | `E[1]` | analog | asig_5p0 | FS FLIP | E22 | E[1] | OK |
| 16 | N18 | `REC[1]` | analog | asig_5p0 | FS FLIP | E22 | REC[1] | OK |
| 17 | N17 | `IPG[1]` | analog | asig_5p0 | FS FLIP | E22 | IPG[1] | OK |
| 18 | N16 | `REF` | analog | asig_5p0 | FS FLIP | E22 | REF | OK |
| 19 | N15 | `IPG[3]` | analog | asig_5p0 | FS FLIP | E22 | IPG[3] | OK |
| 20 | N14 | `REC[3]` | analog | asig_5p0 | FS FLIP | E22 | REC[3] | OK |

## E01 (E01)

| # | slot | pin | io_type | cell | orient | DVDD seg | project-side terminals | check |
|---|---|---|---|---|---|---|---|---|
| 1 | W11 | `VDDD` | power | dvdd | FW FLIP | W11 | VDDD | OK |
| 2 | W10 | `VSSD` | ground | dvss | FW FLIP | W11 | VSSD | OK |
| 3 | W09 | `clk` | input_schmitt | in_s | FW FLIP | W11 | clk_PU clk_PD clk | OK |
| 4 | W08 | `rst` | input_cmos | in_c | FW FLIP | W11 | rst_PU rst_PD rst | OK |
| 5 | W07 | `data[0]` | input_cmos | in_c | FW FLIP | W11 | data_PU[0] data_PD[0] data[0] | OK |
| 6 | W06 | `data[1]` | input_cmos | in_c | FW FLIP | W11 | data_PU[1] data_PD[1] data[1] | OK |
| 7 | W05 | `data[2]` | input_cmos | in_c | FW FLIP | W11 | data_PU[2] data_PD[2] data[2] | OK |
| 8 | W04 | `data[3]` | input_cmos | in_c | FW FLIP | W11 | data_PU[3] data_PD[3] data[3] | OK |
| 9 | W03 | `addr[0]` | input_cmos | in_c | FW FLIP | W11 | addr_PU[0] addr_PD[0] addr[0] | OK |
| 10 | W02 | `addr[1]` | input_cmos | in_c | FW FLIP | W11 | addr_PU[1] addr_PD[1] addr[1] | OK |
| 11 | W01 | `addr[2]` | input_cmos | in_c | FW FLIP | W11 | addr_PU[2] addr_PD[2] addr[2] | OK |
| 12 | S01 | `addr[3]` | input_cmos | in_c | FN FLIP | W11 | addr_PU[3] addr_PD[3] addr[3] | OK |
| 13 | S02 | `out[0]` | bidirectional | bi_t | FN FLIP | W11 | out_CS[0] out_SL[0] out_IE[0] out_OE[0] out_PU[0] out_PD[0] out_OUT[0] out_PDRV0[0] out_PDRV1[0] out_IN[0] | OK |
| 14 | S03 | `out[1]` | bidirectional | bi_t | FN FLIP | W11 | out_CS[1] out_SL[1] out_IE[1] out_OE[1] out_PU[1] out_PD[1] out_OUT[1] out_PDRV0[1] out_PDRV1[1] out_IN[1] | OK |
| 15 | S04 | `out[2]` | bidirectional | bi_t | FN FLIP | W11 | out_CS[2] out_SL[2] out_IE[2] out_OE[2] out_PU[2] out_PD[2] out_OUT[2] out_PDRV0[2] out_PDRV1[2] out_IN[2] | OK |
| 16 | S05 | `out[3]` | bidirectional | bi_t | FN FLIP | W11 | out_CS[3] out_SL[3] out_IE[3] out_OE[3] out_PU[3] out_PD[3] out_OUT[3] out_PDRV0[3] out_PDRV1[3] out_IN[3] | OK |
| 17 | S06 | `out[4]` | bidirectional | bi_t | FN FLIP | W11 | out_CS[4] out_SL[4] out_IE[4] out_OE[4] out_PU[4] out_PD[4] out_OUT[4] out_PDRV0[4] out_PDRV1[4] out_IN[4] | OK |
| 18 | S07 | `VDDA` | power | dvdd | FN FLIP | S07 | VDDA | OK |
| 19 | S08 | `VSSA` | ground | dvss | FN FLIP | S07 | VSSA | OK |
| 20 | S09 | `Imon` | analog | asig_5p0 | FN FLIP | S07 | Imon | OK |
| 21 | S10 | `VT` | analog | asig_5p0 | FN FLIP | S07 | VT | OK |

## D16 (D16)

| # | slot | pin | io_type | cell | orient | DVDD seg | project-side terminals | check |
|---|---|---|---|---|---|---|---|---|
| 1 | E11 | `VDD` | power | dvdd | W  | E11 | VDD | OK |
| 2 | E10 | `uart_tx_o` | bidirectional | bi_t | W  | E11 | uart_tx_o_CS uart_tx_o_SL uart_tx_o_IE uart_tx_o_OE uart_tx_o_PU uart_tx_o_PD uart_tx_o_OUT uart_tx_o_PDRV0 uart_tx_o_PDRV1 uart_tx_o_IN | OK |
| 3 | E09 | `qspi_io_o[3]` | bidirectional | bi_t | W  | E11 | qspi_io_o_CS[3] qspi_io_o_SL[3] qspi_io_o_IE[3] qspi_io_o_OE[3] qspi_io_o_PU[3] qspi_io_o_PD[3] qspi_io_o_OUT[3] qspi_io_o_PDRV0[3] qspi_io_o_PDRV1[3] qspi_io_o_IN[3] | OK |
| 4 | E08 | `qspi_io_o[2]` | bidirectional | bi_t | W  | E11 | qspi_io_o_CS[2] qspi_io_o_SL[2] qspi_io_o_IE[2] qspi_io_o_OE[2] qspi_io_o_PU[2] qspi_io_o_PD[2] qspi_io_o_OUT[2] qspi_io_o_PDRV0[2] qspi_io_o_PDRV1[2] qspi_io_o_IN[2] | OK |
| 5 | E07 | `qspi_io_o[0]` | bidirectional | bi_t | W  | E11 | qspi_io_o_CS[0] qspi_io_o_SL[0] qspi_io_o_IE[0] qspi_io_o_OE[0] qspi_io_o_PU[0] qspi_io_o_PD[0] qspi_io_o_OUT[0] qspi_io_o_PDRV0[0] qspi_io_o_PDRV1[0] qspi_io_o_IN[0] | OK |
| 6 | E06 | `uart_tx_en_o` | bidirectional | bi_t | W  | E11 | uart_tx_en_o_CS uart_tx_en_o_SL uart_tx_en_o_IE uart_tx_en_o_OE uart_tx_en_o_PU uart_tx_en_o_PD uart_tx_en_o_OUT uart_tx_en_o_PDRV0 uart_tx_en_o_PDRV1 uart_tx_en_o_IN | OK |
| 7 | E05 | `qspi_io_o[1]` | bidirectional | bi_t | W  | E11 | qspi_io_o_CS[1] qspi_io_o_SL[1] qspi_io_o_IE[1] qspi_io_o_OE[1] qspi_io_o_PU[1] qspi_io_o_PD[1] qspi_io_o_OUT[1] qspi_io_o_PDRV0[1] qspi_io_o_PDRV1[1] qspi_io_o_IN[1] | OK |
| 8 | E04 | `qspi_io_oe_o` | bidirectional | bi_t | W  | E11 | qspi_io_oe_o_CS qspi_io_oe_o_SL qspi_io_oe_o_IE qspi_io_oe_o_OE qspi_io_oe_o_PU qspi_io_oe_o_PD qspi_io_oe_o_OUT qspi_io_oe_o_PDRV0 qspi_io_oe_o_PDRV1 qspi_io_oe_o_IN | OK |
| 9 | E03 | `qspi_cs_n_o` | bidirectional | bi_t | W  | E11 | qspi_cs_n_o_CS qspi_cs_n_o_SL qspi_cs_n_o_IE qspi_cs_n_o_OE qspi_cs_n_o_PU qspi_cs_n_o_PD qspi_cs_n_o_OUT qspi_cs_n_o_PDRV0 qspi_cs_n_o_PDRV1 qspi_cs_n_o_IN | OK |
| 10 | E02 | `qspi_sclk_o` | bidirectional | bi_t | W  | E11 | qspi_sclk_o_CS qspi_sclk_o_SL qspi_sclk_o_IE qspi_sclk_o_OE qspi_sclk_o_PU qspi_sclk_o_PD qspi_sclk_o_OUT qspi_sclk_o_PDRV0 qspi_sclk_o_PDRV1 qspi_sclk_o_IN | OK |
| 11 | E01 | `rst_ni` | input_cmos | in_c | W  | E11 | rst_ni_PU rst_ni_PD rst_ni | OK |
| 12 | S22 | `qspi_io_i[3]` | bidirectional | bi_t | N  | E11 | qspi_io_i_CS[3] qspi_io_i_SL[3] qspi_io_i_IE[3] qspi_io_i_OE[3] qspi_io_i_PU[3] qspi_io_i_PD[3] qspi_io_i_OUT[3] qspi_io_i_PDRV0[3] qspi_io_i_PDRV1[3] qspi_io_i_IN[3] | OK |
| 13 | S21 | `qspi_io_i[2]` | bidirectional | bi_t | N  | E11 | qspi_io_i_CS[2] qspi_io_i_SL[2] qspi_io_i_IE[2] qspi_io_i_OE[2] qspi_io_i_PU[2] qspi_io_i_PD[2] qspi_io_i_OUT[2] qspi_io_i_PDRV0[2] qspi_io_i_PDRV1[2] qspi_io_i_IN[2] | OK |
| 14 | S20 | `qspi_io_i[0]` | bidirectional | bi_t | N  | E11 | qspi_io_i_CS[0] qspi_io_i_SL[0] qspi_io_i_IE[0] qspi_io_i_OE[0] qspi_io_i_PU[0] qspi_io_i_PD[0] qspi_io_i_OUT[0] qspi_io_i_PDRV0[0] qspi_io_i_PDRV1[0] qspi_io_i_IN[0] | OK |
| 15 | S19 | `qspi_io_i[1]` | bidirectional | bi_t | N  | E11 | qspi_io_i_CS[1] qspi_io_i_SL[1] qspi_io_i_IE[1] qspi_io_i_OE[1] qspi_io_i_PU[1] qspi_io_i_PD[1] qspi_io_i_OUT[1] qspi_io_i_PDRV0[1] qspi_io_i_PDRV1[1] qspi_io_i_IN[1] | OK |
| 16 | S18 | `clk_i` | input_schmitt | in_s | N  | E11 | clk_i_PU clk_i_PD clk_i | OK |
| 17 | S17 | `uart_rx_i` | input_cmos | in_c | N  | E11 | uart_rx_i_PU uart_rx_i_PD uart_rx_i | OK |
| 18 | S16 | `VSS` | ground | dvss | N  | E11 | VSS | OK |

## Unused slots (asig_5p0 placeholder)

N04 (OK), N05 (OK), N06 (OK), S11 (OK), S12 (OK), S13 (OK), S14 (OK), S15 (OK)

