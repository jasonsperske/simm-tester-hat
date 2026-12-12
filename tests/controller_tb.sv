`timescale 1ns/1ps
module controller_tb;
    reg clk=0, reset_n=1, run=1, valid=0, write=0, parity=0;
    reg [11:0] row, col, latched_row;
    reg [8:0] wdata;
    wire ready, done, ras_n, cas_n, casp_n, we_n;
    wire ctrl_oe_n, wr_oe_n, rd_oe_n, dp_oe_n, qp_oe_n;
    wire [11:0] addr;
    wire [8:0] data_out, rdata;
    reg [8:0] mem [0:255];
    wire [7:0] index = {latched_row[3:0], addr[3:0]};
    // Delayed read bus. Poison undriven inputs to expose early sampling.
    wire [8:0] data_in;
    assign #65 data_in = (!cas_n && we_n && !rd_oe_n) ?
        {qp_oe_n ? 1'bx : mem[index][8], mem[index][7:0]} : 9'bx;
    dram_controller dut (.*);
    always #20 clk = !clk;
    integer refreshes=0, accesses=0, last_refresh=0, first_ready=0;
    integer ras_start, ras_end=0, cas_start, cas_end, col_start;
    reg saw_cas;
    always @(addr) col_start=$time;
    always @(negedge ras_n) begin
        if (!cas_n || $time-ras_end < 120) $fatal(1,"precharge or CAS order");
        latched_row=addr;
        ras_start=$time;
        saw_cas=0;
    end
    always @(negedge cas_n) begin
        #1;
        if (ras_n || saw_cas || $time-ras_start < 80 || $time-col_start < 40)
            $fatal(1,"RAS or column setup");
        saw_cas=1;
        cas_start=$time-1;
        if (we_n !== wr_oe_n || we_n === rd_oe_n || casp_n !== !parity)
            $fatal(1,"bus direction or parity");
        if (!we_n) begin
            mem[index][7:0]=data_out[7:0];
            if (!casp_n) mem[index][8]=data_out[8];
        end
        accesses=accesses+1;
    end
    always @(posedge cas_n) if (run && reset_n) begin
        cas_end=$time;
        if (cas_end-cas_start < 120) $fatal(1,"CAS width");
    end
    always @(posedge ras_n) if (run && reset_n) begin
        ras_end=$time;
        if (saw_cas) begin
            if ($time-cas_end < 40) $fatal(1,"CAS release");
        end else begin
            if (ras_end-ras_start < 120 || !we_n || latched_row !== (refreshes % 2048))
                $fatal(1,"RAS-only refresh");
            if (refreshes && $time-last_refresh > 6840) $fatal(1,"late refresh");
            last_refresh=$time;
            refreshes=refreshes+1;
        end
    end
    always @(negedge clk) if (run && reset_n) begin
        if (!wr_oe_n && !rd_oe_n) $fatal(1,"overlap");
        if (!wr_oe_n && we_n) $fatal(1,"drive without early WE");
        if (!cas_n && (dp_oe_n !== (wr_oe_n || !parity) ||
                       qp_oe_n !== (rd_oe_n || !parity))) $fatal(1,"parity enables");
        if (ready && !first_ready) begin
            if (refreshes != 8 || $time < 250000) $fatal(1,"startup");
            first_ready=1;
        end
    end
    task automatic transfer(input bit wr, input bit p, input [7:0] a, input [8:0] d);
        begin
            valid=1; write=wr; parity=p; row=a[7:4]; col=a[3:0]; wdata=d;
            do @(posedge clk); while (!ready);
            @(negedge clk);
            valid=0; row='x; col='x; wdata='x; write=!wr;
            while (!done) @(negedge clk);
            if (!wr && rdata !== d) $fatal(1,"read %h got %h expected %h",a,rdata,d);
        end
    endtask
    integer i, count;
    initial begin
        #2 reset_n=0;
        #40 reset_n=1;
        @(negedge clk);
        for (i=0;i<256;i=i+1) transfer(1,1,i,{i[0],i[7:0]});
        for (i=255;i>=0;i=i-1) transfer(0,1,i,{i[0],i[7:0]});
        transfer(1,0,8'hff,9'h024);
        transfer(0,0,8'hff,9'h024);
        transfer(0,1,8'hff,9'h124);
        if (accesses != 515 || refreshes <= 8) $fatal(1,"traffic coverage");
        count=refreshes;
        repeat(330000) @(negedge clk);
        if (refreshes-count < 2048) $fatal(1,"idle refresh coverage");
        valid=1; write=1; parity=1; row=0; col=0; wdata=0;
        @(negedge cas_n);
        #7 run=0; valid=0;
        #1;
        if ({ctrl_oe_n,wr_oe_n,rd_oe_n,dp_oe_n,qp_oe_n,ras_n,cas_n,casp_n,we_n}
            !== 9'h1ff || done || ready) $fatal(1,"isolation");
        refreshes=0; first_ready=0;
        #3 run=1;
        wait(ready);
        if (done || refreshes!=8) $fatal(1,"abort recovery");
        $display("PASS: FPM x8/x9, full refresh wrap, power fault and restart");
        $finish;
    end
    initial #16000000 $fatal(1,"timeout");
endmodule
