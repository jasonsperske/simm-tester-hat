module pattern_tb;
    parameter A = 10, D = 8;
    reg [A-1:0] addr;
    reg [7:0] phase;
    wire [D-1:0] data;
    pattern #(A, D) dut(addr, phase, data);
    integer i;
    initial begin
        for (phase = 0; phase < 4 + (A+D-1)/D; phase = phase + 1)
            for (i = 0; i < (1 << A); i = i + 1) begin
                addr = i;
                #1;
                $display("%h", data);
            end
    end
endmodule
