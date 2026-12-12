// SPDX-License-Identifier: CERN-OHL-P-2.0
// Copyright 2026 Jason Sperske
// Single outstanding FPM transaction. All timings are whole clock periods.
// Qualified run must deassert on fault and rise synchronously after power-good.
module dram_controller #(
    parameter integer STARTUP = 6250,
    parameter integer REFRESH = 160,
    parameter integer ROW_BITS = 11,
    parameter integer ROW_HOLD = 1,
    parameter integer COL_SETUP = 1,
    parameter integer ACCESS = 3,
    parameter integer PRECHARGE = 3,
    parameter integer REF_LOW = 3
) (
    input wire clk, reset_n, run,
    input wire valid, write, parity,
    input wire [11:0] row, col,
    input wire [8:0] wdata,
    output wire ready, done,
    output reg [8:0] rdata,
    output reg [11:0] addr,
    output reg [8:0] data_out,
    input wire [8:0] data_in,
    output wire ras_n, cas_n, casp_n, we_n,
    output wire ctrl_oe_n, wr_oe_n, rd_oe_n, dp_oe_n, qp_oe_n
);
    localparam BOOT=0, IDLE=1, SET_ROW=2, HOLD_ROW=3, SET_COL=4,
               TRANSFER=5, RELEASE_CAS=6, RECOVER=7, REF_SETUP=8, REF_ACTIVE=9;
    reg [3:0] state, init_left;
    reg [15:0] delay_count, age;
    reg [ROW_BITS-1:0] refresh_row;
    reg [11:0] column;
    reg writing, ninth, refreshing, complete;
    reg ras, cas, we, drive, receive, enabled;
    wire active = reset_n && run;
    wire due = age >= REFRESH-1;
    assign ready = active && state == IDLE && init_left == 0 && !due;
    assign done = active && complete;
    assign ctrl_oe_n = !active || !enabled;
    assign wr_oe_n = ctrl_oe_n || !drive;
    assign rd_oe_n = ctrl_oe_n || !receive;
    assign dp_oe_n = wr_oe_n || !ninth;
    assign qp_oe_n = rd_oe_n || !ninth;
    assign ras_n = ctrl_oe_n || !ras;
    assign cas_n = ctrl_oe_n || !cas;
    assign casp_n = cas_n || !ninth;
    assign we_n = ctrl_oe_n || !we;

    // Reset on loss of permission even if it occurs between clock edges.
    always @(posedge clk or negedge active) begin
        if (!active) begin
            state <= BOOT;
            delay_count <= STARTUP-1;
            init_left <= 8;
            age <= 0;
            refresh_row <= 0;
            refreshing <= 0;
            complete <= 0;
            enabled <= 0;
            ras <= 0;
            cas <= 0;
            we <= 0;
            drive <= 0;
            receive <= 0;
            writing <= 0;
            ninth <= 0;
            addr <= 0;
            column <= 0;
            data_out <= 0;
            rdata <= 0;
        end else begin
            complete <= 0;
            if (!due) age <= age + 1'b1;
            if (delay_count != 0)
                delay_count <= delay_count - 1'b1;
            else case (state)
                BOOT: begin
                    enabled <= 1;
                    state <= IDLE;
                end
                IDLE: begin
                    if (init_left != 0 || due) begin
                        addr <= {{(12-ROW_BITS){1'b0}}, refresh_row};
                        refreshing <= 1;
                        age <= 0;
                        state <= REF_SETUP;
                    end else if (valid) begin
                        addr <= row;
                        column <= col;
                        data_out <= wdata;
                        writing <= write;
                        ninth <= parity;
                        refreshing <= 0;
                        state <= SET_ROW;
                    end
                end
                SET_ROW: begin
                    ras <= 1;
                    delay_count <= ROW_HOLD-1;
                    state <= HOLD_ROW;
                end
                HOLD_ROW: begin
                    addr <= column;
                    we <= writing;
                    drive <= writing;
                    receive <= !writing;
                    delay_count <= COL_SETUP-1;
                    state <= SET_COL;
                end
                SET_COL: begin
                    cas <= 1;
                    delay_count <= ACCESS-1;
                    state <= TRANSFER;
                end
                TRANSFER: begin
                    if (!writing) rdata <= {ninth && data_in[8], data_in[7:0]};
                    cas <= 0;
                    state <= RELEASE_CAS;
                end
                RELEASE_CAS: begin
                    ras <= 0;
                    we <= 0;
                    drive <= 0;
                    receive <= 0;
                    delay_count <= PRECHARGE-1;
                    state <= RECOVER;
                end
                REF_SETUP: begin
                    ras <= 1;
                    refresh_row <= refresh_row + 1'b1;
                    if (init_left != 0) init_left <= init_left - 1'b1;
                    delay_count <= REF_LOW-1;
                    state <= REF_ACTIVE;
                end
                REF_ACTIVE: begin
                    ras <= 0;
                    delay_count <= PRECHARGE-1;
                    state <= RECOVER;
                end
                RECOVER: begin
                    complete <= !refreshing;
                    state <= IDLE;
                end
                default: begin
                    enabled <= 0;
                    state <= BOOT;
                    delay_count <= STARTUP-1;
                    init_left <= 8;
                    ras <= 0;
                    cas <= 0;
                    we <= 0;
                    drive <= 0;
                    receive <= 0;
                end
            endcase
        end
    end
endmodule
