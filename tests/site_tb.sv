// Capture 24 rising-edge states of the production controller for the static bench.
`timescale 1ns/1ps
module site_tb;
    reg clk=0, reset_n=0;
    integer mode, i;
    wire ready, ras_n, cas_n, we_n, wr_oe_n, rd_oe_n;
    wire [11:0] addr;
    always #20 clk=!clk;
    dram_controller #(.ROW_BITS(12),.REFRESH(80),.STARTUP(4)) dut(
        .clk(clk),.reset_n(reset_n),.run(1'b1),.valid(mode < 2),.write(mode == 1),
        .parity(1'b1),.row(12'h155),.col(12'h0aa),.wdata(9'h1a5),.data_in(9'h1a5),
        .ready(ready),.ras_n(ras_n),.cas_n(cas_n),.we_n(we_n),
        .wr_oe_n(wr_oe_n),.rd_oe_n(rd_oe_n),.addr(addr));
    initial begin
        for(mode=0; mode<4; mode=mode+1) begin
            reset_n=0;
            repeat (2) @(negedge clk);
            reset_n=1;
            if (mode==2) wait(!ras_n); // first startup refresh burst
            else wait(ready);
            for(i=0;i<24;i=i+1) begin
                @(negedge clk);
                $display("%0d %b%b%b%b%b %0d",mode,ras_n,cas_n,we_n,wr_oe_n,rd_oe_n,addr);
            end
        end
        $finish;
    end
    initial #30000 $fatal(1,"Capture timeout");
endmodule
