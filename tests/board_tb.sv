`timescale 1ns/1ps
module board_tb;
    reg CLK25=0,PI_RESET_N=0,PI_CE_N=1,PI_MOSI=0,PI_SCLK=0;
    reg MOD_OK=0,FAULT_N=1,BUS_BLOCK=1,ALERT_N=1;
    wire PI_MISO,PI_IRQ,ARM,F_RAS_N,F_CAS_N,F_CASP_N,F_WE_N,F_DP;
    wire RAW_CTRL_OE_N,RAW_WR_OE_N,RAW_RD_OE_N,RAW_DP_OE_N,RAW_QP_OE_N;
    wire [11:0] a;
    wire [7:0] d;
    reg [11:0] row;
    reg [8:0] ram[0:1023];
    reg inject=0;
    wire [8:0] q = !F_CAS_N && F_WE_N && !RAW_RD_OE_N ?
        ram[{row[0],a[8:0]}] ^ (inject && a==3 ? 9'h100 : 0) : 9'bz;
    wire F_QP=q[8];
    always #20 CLK25=!CLK25;
    always @(negedge F_RAS_N) row=a;
    always @(negedge F_CAS_N) begin
        #1;
        if (F_RAS_N || RAW_CTRL_OE_N || !ARM || BUS_BLOCK) $fatal(1,"unsafe transfer");
        if (!F_WE_N) begin
            if (RAW_WR_OE_N || !RAW_RD_OE_N) $fatal(1,"write direction");
            ram[{row[0],a[8:0]}][7:0]=d;
            if (!F_CASP_N && !RAW_DP_OE_N) ram[{row[0],a[8:0]}][8]=F_DP;
        end
    end
    board #(.STARTUP(4),.POWER_TIMEOUT(30000)) dut(
        .F_A0(a[0]),
        .F_A1(a[1]),
        .F_A2(a[2]),
        .F_A3(a[3]),
        .F_A4(a[4]),
        .F_A5(a[5]),
        .F_A6(a[6]),
        .F_A7(a[7]),
        .F_A8(a[8]),
        .F_A9(a[9]),
        .F_A10(a[10]),
        .F_A11(a[11]),
        .WDQ0(d[0]),
        .WDQ1(d[1]),
        .WDQ2(d[2]),
        .WDQ3(d[3]),
        .WDQ4(d[4]),
        .WDQ5(d[5]),
        .WDQ6(d[6]),
        .WDQ7(d[7]),
        .RDQ0(q[0]),
        .RDQ1(q[1]),
        .RDQ2(q[2]),
        .RDQ3(q[3]),
        .RDQ4(q[4]),
        .RDQ5(q[5]),
        .RDQ6(q[6]),
        .RDQ7(q[7]),
        .*);
    reg [63:0] response;
    task spi(input reg [63:0] request);
        integer i;
        begin
            PI_CE_N=0;
            for(i=63;i>=0;i=i-1) begin
                PI_MOSI=request[i]; #500;
                PI_SCLK=1; response[i]=PI_MISO; #500; PI_SCLK=0;
            end
            #500; PI_CE_N=1; #500;
            if (PI_MISO!==1'bz || response[63:56]!==8'h51) $fatal(1,"SPI %h",response);
        end
    endtask
    // Optional transaction bridge for the Python driver. The same SPI task,
    // DRAM model and safety assertions are used in both simulation modes.
    integer count;
    reg [63:0] request;
    initial begin
        if ($test$plusargs("host")) begin
            #500; PI_RESET_N=1; #500;
            while (1) begin
                count = $fscanf(32'h80000000,"%h %d",request,inject);
                if (count != 2) $finish;
                spi(request);
                MOD_OK=ARM; BUS_BLOCK=!ARM;
                #5000;
                $display("reply %016h %b %b",response,PI_IRQ,ARM);
                $fflush();
            end
        end
        #500; PI_RESET_N=1; #500;
        PI_CE_N=0; #500; PI_SCLK=1; #500; PI_SCLK=0; #500; PI_CE_N=1; #500;
        spi(0);
        if (ARM || !response[50] || !response[52]) $fatal(1,"short frame");
        spi(64'h0100000000000000);
        if (PI_IRQ) $fatal(1,"ack");
        spi(64'h1053494d4d41524c);
        if (ARM || !PI_IRQ) $fatal(1,"wrong key");
        spi(64'h1100000000000000);
        spi(64'h1053494d4d41524d);
        if (!ARM || !RAW_CTRL_OE_N) $fatal(1,"arm");
        MOD_OK=1; BUS_BLOCK=0; #5000;
        spi(64'h21000000000503a5);
        #3000; spi(64'h2000000000050200);
        #3000; spi(0);
        if (response[8:0]!==9'h1a5 || response[55:48]!==8'hd0) $fatal(1,"read %h",response);
        spi(64'h3000000000070200); wait(PI_IRQ); spi(0);
        if (response[49]!==0 || response[47:45]!=5) $fatal(1,"pattern %h",response);
        inject=1;
        spi(64'h3000000002010000); wait(PI_IRQ); spi(0);
        if (response[49]!==0 || response[47:45]!==6 || response[8]!==0) $fatal(1,"x8 %h",response);
        spi(64'h3000000000070200); wait(PI_IRQ); spi(0);
        if (!response[49] || response[39:16]!=3 || response[8:0]!=256) $fatal(1,"fault %h",response);
        spi(64'h30000003ffff0000);
        @(negedge F_CAS_N); #6; BUS_BLOCK=1; #1;
        if (!RAW_CTRL_OE_N || !RAW_WR_OE_N || !F_CAS_N) $fatal(1,"isolation");
        #400; BUS_BLOCK=0; #400; spi(0);
        if (ARM || !response[51] || response[53]) $fatal(1,"fault latch");
        spi(64'h1053494d4d41524d);
        if (ARM) $fatal(1,"automatic retry");
        spi(64'h1100000000000000);
        MOD_OK=0; BUS_BLOCK=1;
        spi(64'h1053494d4d41524d);
        #1300000; if (ARM || !PI_IRQ) $fatal(1,"timeout");
        $display("PASS: SPI framing, arm, x8 and x9 I/O, pattern sweep, parity mismatch, isolation, timeout");
        $finish;
    end
    initial #30000000 $fatal(1,"test timed out");
endmodule
