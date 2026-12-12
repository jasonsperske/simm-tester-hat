// SPDX-License-Identifier: CERN-OHL-P-2.0
// 25 MHz FPM sequencer. Bit 32+i is the raw parity contact for byte i.
module simm72 #(
    parameter integer STARTUP=6250, REFRESH=160
)(
    input wire clk, reset_n, run, valid, write, parity, rank,
    input wire [3:0] lanes,
    input wire [9:0] row, col,
    input wire [35:0] wdata, data_in,
    output wire ready, done,
    output reg [35:0] rdata,
    output reg [35:0] data_out,
    output wire [9:0] addr,
    output wire [3:0] ras_n, cas_n,
    output wire we_n, ctrl_oe_n, wr_oe_n, rd_oe_n, dp_oe_n, qp_oe_n
);
    wire available, ras, cas;
    wire [11:0] address;
    reg transaction, bank;
    reg [3:0] bytes;
    wire active = reset_n && run;
    assign ready = available && |lanes;
    assign addr = address[9:0];
    // Both halves of a rank participate. RAS-only refresh covers all ranks.
    assign ras_n = ras ? 4'hf : !transaction ? 4'h0 : bank ? 4'h5 : 4'ha;
    assign cas_n = cas ? 4'hf : ~bytes;
    wire [35:0] mask = {bytes & {4{!qp_oe_n}}, {8{bytes[3]}},
                        {8{bytes[2]}}, {8{bytes[1]}}, {8{bytes[0]}}};

    always @(posedge clk or negedge active) begin
        if (!active) begin
            transaction <= 0;
            bank <= 0;
            bytes <= 0;
            data_out <= 0;
            rdata <= 0;
        end else begin
            if (valid && ready) begin
                transaction <= 1;
                bank <= rank;
                bytes <= lanes;
                data_out <= wdata;
            end else if (done) transaction <= 0;
            // Last active CAS edge is the timing engine's sampling edge.
            if (!cas && !rd_oe_n) rdata <= data_in & mask;
        end
    end

    dram_controller #(.STARTUP(STARTUP), .REFRESH(REFRESH), .ROW_BITS(10)) timing(
        .clk(clk), .reset_n(reset_n), .run(run), .valid(valid && |lanes),
        .write(write), .parity(parity), .row({2'b0,row}), .col({2'b0,col}),
        .wdata(9'b0), .data_in(9'b0), .ready(available), .done(done),
        .addr(address), .ras_n(ras), .cas_n(cas), .we_n(we_n),
        .ctrl_oe_n(ctrl_oe_n), .wr_oe_n(wr_oe_n), .rd_oe_n(rd_oe_n),
        .dp_oe_n(dp_oe_n), .qp_oe_n(qp_oe_n)
    );
endmodule
