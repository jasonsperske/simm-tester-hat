// SPDX-License-Identifier: CERN-OHL-P-2.0
// Rev A. SPI is sampled in the CLK25 domain. See hardware/firmware.md.
module board #(
    parameter STARTUP = 6250,
    parameter POWER_TIMEOUT = 1250000
)(
    input CLK25, PI_RESET_N, PI_CE_N, PI_SCLK, PI_MOSI,
    input MOD_OK, FAULT_N, BUS_BLOCK, ALERT_N,
    output PI_MISO, PI_IRQ, ARM,
    output RAW_CTRL_OE_N, RAW_WR_OE_N, RAW_RD_OE_N, RAW_DP_OE_N, RAW_QP_OE_N,
    output F_A0,F_A1,F_A2,F_A3,F_A4,F_A5,F_A6,F_A7,F_A8,F_A9,F_A10,F_A11,
    output F_RAS_N,F_CAS_N,F_CASP_N,F_WE_N,F_DP,
    output WDQ0,WDQ1,WDQ2,WDQ3,WDQ4,WDQ5,WDQ6,WDQ7,
    input RDQ0,RDQ1,RDQ2,RDQ3,RDQ4,RDQ5,RDQ6,RDQ7,F_QP
);
    reg [2:0] rst_pipe = 0;
    always @(posedge CLK25 or negedge PI_RESET_N)
        if (!PI_RESET_N) rst_pipe <= 0;
        else rst_pipe <= {rst_pipe[1:0],1'b1};
    wire rst_n = rst_pipe[2];
    reg [2:0] cs, sck;
    reg [1:0] mosi, healthy, alert;
    reg [2:0] permit;
    reg armed, online, fault, irq, error, mismatch;
    wire safe = rst_n && armed && MOD_OK && FAULT_N && !BUS_BLOCK;
    // Async isolation, synchronous release. U17 independently gates the bus.
    always @(posedge CLK25 or negedge safe)
        if (!safe) permit <= 0;
        else permit <= {permit[1:0],1'b1};
    assign ARM = armed && rst_n;
    assign PI_IRQ = irq;
    always @(posedge CLK25 or negedge rst_n)
        if (!rst_n) begin
            cs <= 7; sck <= 0; mosi <= 0; healthy <= 0; alert <= 0;
        end else begin
            cs <= {cs[1:0],PI_CE_N};
            sck <= {sck[1:0],PI_SCLK};
            mosi <= {mosi[0],PI_MOSI};
            healthy <= {healthy[0],FAULT_N};
            alert <= {alert[0],!ALERT_N};
        end

    reg [63:0] rx, tx;
    reg [6:0] bits;
    reg [20:0] timeout_count;
    reg [23:0] address;
    reg [8:0] data, actual;
    reg [17:0] last, index;
    reg [2:0] phase;
    reg parity, writing, testing, pending, inflight;
    wire busy = pending || inflight;
    wire ready, done;
    wire [8:0] result;
    wire [7:0] pattern8;
    wire [8:0] pattern9;
    pattern #(18,8) p8(index,{5'd0,phase},pattern8);
    pattern #(18,9) p9(index,{5'd0,phase},pattern9);
    wire [8:0] test_data = parity ? pattern9 : {1'b0,pattern8};
    wire [23:0] target = testing ? {3'b0,index[17:9],3'b0,index[8:0]} : address;
    wire [63:0] snapshot = {8'h51,armed,online,busy,irq,fault,error,mismatch,alert[1],
                             phase,parity,4'd0,target,7'd0,actual};
    assign PI_MISO = !PI_CE_N && rst_n ? tx[63] : 1'bz;
    wire end_frame = cs[2:1] == 2'b01;
    wire command = end_frame && bits == 64;
    wire [7:0] op = rx[63:56];
    always @(posedge CLK25 or negedge rst_n)
        if (!rst_n) begin
            rx <= 0; tx <= 0; bits <= 0;
        end else if (cs[2:1] == 2'b10) begin
            tx <= snapshot; bits <= 0;
        end else if (!cs[1]) begin
            if (sck[2:1] == 2'b01) begin
                rx <= {rx[62:0],mosi[1]};
                if (bits < 65) bits <= bits + 1'b1;
            end
            if (sck[2:1] == 2'b10) tx <= {tx[62:0],1'b0};
        end

    // Four thousand ninety-six refresh addresses, even on smaller modules.
    dram_controller #(.ROW_BITS(12),.REFRESH(80),.STARTUP(STARTUP)) dram(
        .clk(CLK25),.reset_n(rst_n),.run(permit[2] && online),
        .valid(pending),.write(writing),.parity(parity),
        .row(target[23:12]),.col(target[11:0]),.wdata(testing ? test_data : data),
        .ready(ready),.done(done),.rdata(result),
        .addr({F_A11,F_A10,F_A9,F_A8,F_A7,F_A6,F_A5,F_A4,F_A3,F_A2,F_A1,F_A0}),
        .data_out({F_DP,WDQ7,WDQ6,WDQ5,WDQ4,WDQ3,WDQ2,WDQ1,WDQ0}),
        .data_in({F_QP,RDQ7,RDQ6,RDQ5,RDQ4,RDQ3,RDQ2,RDQ1,RDQ0}),
        .ras_n(F_RAS_N),.cas_n(F_CAS_N),.casp_n(F_CASP_N),.we_n(F_WE_N),
        .ctrl_oe_n(RAW_CTRL_OE_N),.wr_oe_n(RAW_WR_OE_N),.rd_oe_n(RAW_RD_OE_N),
        .dp_oe_n(RAW_DP_OE_N),.qp_oe_n(RAW_QP_OE_N));

    always @(posedge CLK25 or negedge rst_n) begin
        if (!rst_n) begin
            armed<=0; online<=0; timeout_count<=0; fault<=0; error<=0; mismatch<=0;
            irq<=0; testing<=0; pending<=0; inflight<=0; phase<=0;
            last<=0; index<=0; address<=0; parity<=0; writing<=0; data<=0; actual<=0;
        end else if (armed && (!healthy[1] || (online && !permit[2]) ||
                     (!online && timeout_count == POWER_TIMEOUT-1))) begin
            armed<=0; online<=0; fault<=1; irq<=1; pending<=0; inflight<=0;
        end else if (command && op == 8'h11) begin
            // Explicit off also acknowledges the latched fault.
            armed<=0; online<=0; irq<=0; fault<=0; pending<=0; inflight<=0; error<=0;
        end else begin
            if (armed && !online) begin
                if (permit[2]) online<=1;
                else timeout_count<=timeout_count+1'b1;
            end
            if (end_frame && bits!=64) begin error<=1; irq<=1; end
            if (command) case (op)
                8'h00: ; // poll, including during a test
                8'h01: begin irq<=0; error<=0; end
                8'h10: if (rx[55:0]==56'h53494d4d41524d && healthy[1] && !fault && !armed) begin
                    armed<=1; timeout_count<=0;
                end else begin error<=1; irq<=1; end
                8'h20,8'h21,8'h30: if (online && !busy && !fault) begin
                    pending<=1; testing<=op==8'h30; writing<=op!=8'h20;
                    address<=rx[39:16]; last<=rx[33:16]; index<=0; phase<=0;
                    parity<=rx[9]; data<=rx[8:0]; irq<=0; mismatch<=0;
                end else begin error<=1; irq<=1; end
                default: begin error<=1; irq<=1; end
            endcase
            if (pending && ready) begin pending<=0; inflight<=1; end
            if (inflight && done) begin
                inflight<=0;
                if (!writing) actual<=result;
                if (!testing) irq<=1;
                else if (!writing && result!=test_data) begin mismatch<=1; irq<=1; end
                else if (!writing && index==last && phase==(parity ? 5 : 6)) irq<=1;
                else begin
                    pending<=1;
                    if (index==last) begin
                        index<=0; writing<=!writing;
                        if (!writing) phase<=phase+1'b1;
                    end else index<=index+1'b1;
                end
            end
        end
    end
endmodule
