// SPDX-License-Identifier: CERN-OHL-P-2.0
`timescale 1ns/1ps
module simm72_tb;
    bit clk, reset_n, run, valid, write, parity, rank;
    bit [3:0] lanes;
    bit [9:0] row, col;
    bit [35:0] wdata;
    wire ready, done, we_n, ctrl_oe_n, wr_oe_n, rd_oe_n, dp_oe_n, qp_oe_n;
    wire [35:0] data_out, rdata;
    wire [9:0] addr;
    wire [3:0] ras_n, cas_n;
    reg [35:0] mem [0:1];
    wire [35:0] data_in = (!rd_oe_n && cas_n!=15) ? (ras_n==5 ? mem[1] : mem[0]) : 36'bx;
    simm72 #(.STARTUP(3),.REFRESH(30)) dut(.*);
    always #20 clk = ~clk;
    integer refreshes=0, cycles=0, prev=0;
    bit refreshing;
    always @(negedge clk) if (run) begin
        cycles++;
        if (!wr_oe_n && !rd_oe_n) $fatal(1,"contention");
        if (!ras_n) begin
            if ({cas_n,we_n,wr_oe_n,rd_oe_n} !== 7'h7f) $fatal(1,"refresh drive");
            if (!refreshing) begin
                if (addr !== refreshes[9:0] || cycles-prev>45) $fatal(1,"refresh sequence");
                prev=cycles;
                refreshes++;
            end
        end
        refreshing = !ras_n;
        if (cycles>40000) $fatal(1,"timeout");
    end

    task automatic access(input bit wr, b, p, input bit [3:0] m);
        integer i, samples;
        reg [35:0] expected, payload;
        begin
            lanes=m; valid=1; write=wr; rank=b; parity=p;
            row=10'h3aa; col=10'h355;
            payload=b ? 36'ha87654321 : 36'h512345678;
            wdata=payload;
            do @(posedge clk); while(!ready);
            @(negedge clk);
            valid=0; rank=!b; lanes=0; parity=!p; wdata=0; row=0; col=0; write=!wr;
            samples=0; expected=0;
            while (!done) begin
                if ($test$plusargs("trace"))
                    $display("T %b %b %b %d %d %d %d %d %d %d %d %h",wr,b,p,m,addr,ras_n,cas_n,we_n,wr_oe_n,rd_oe_n,dp_oe_n,wr ? data_out : data_in);
                if (ras_n!=15 && ras_n!==(b ? 4'h5 : 4'ha)) $fatal(1,"rank");
                if (ras_n!=15 && wr_oe_n && rd_oe_n && addr!==10'h3aa) $fatal(1,"row");
                if (cas_n!=15) begin
                    samples++;
                    if (addr!==10'h355 || cas_n!==~m || we_n!==!wr ||
                        wr_oe_n!==!wr || rd_oe_n!==wr || dp_oe_n!==!(p&&wr) ||
                        qp_oe_n!==!(p&&!wr) || ctrl_oe_n) $fatal(1,"cycle");
                    if (wr && data_out!==payload) $fatal(1,"write latch");
                    for (i=0;i<4;i++) if(m[i]) begin
                        if(wr) begin
                            mem[b][i*8+:8]=data_out[i*8+:8];
                            if(p) mem[b][32+i]=data_out[32+i];
                        end
                        expected[i*8+:8]=payload[i*8+:8];
                        expected[32+i]=p && payload[32+i];
                    end
                end
                @(negedge clk);
            end
            if(samples!=3 || (!wr && rdata!==expected)) $fatal(1,"readback");
        end
    endtask
    integer b,p,m;
    initial begin
        mem[0]=0; mem[1]=0;
        repeat(2) @(negedge clk);
        reset_n=1; run=1; valid=1;
        wait(refreshes==9);
        if(ready || done) $fatal(1,"zero lanes");
        @(negedge clk);
        for(p=0;p<2;p++) for(m=1;m<16;m++) begin
            for(b=0;b<2;b++) access(1,b,p,m);
            for(b=0;b<2;b++) access(0,b,p,m);
        end
        wait(refreshes==1025);
        lanes=15; valid=1; write=1;
        wait(!wr_oe_n); #3 run=0; #1;
        if ({ras_n,cas_n,we_n,ctrl_oe_n,wr_oe_n,rd_oe_n,dp_oe_n,qp_oe_n}!==14'h3fff)
            $fatal(1,"fault isolation");
        $display("PASS SIMM72: 120 transactions, refresh wrap, asynchronous isolation");
        $finish;
    end
endmodule
