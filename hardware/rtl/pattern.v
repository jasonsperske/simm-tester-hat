// SPDX-License-Identifier: CERN-OHL-P-2.0
// Copyright 2026 Jason Sperske
// Combinational reference data for both write and compare cycles.
// Address phase numbers start at 4, least significant chunk first.
module pattern #(
    parameter ADDR_BITS = 10,
    parameter DATA_BITS = 8
) (
    input wire [ADDR_BITS-1:0] address,
    input wire [7:0] phase,
    output reg [DATA_BITS-1:0] data
);
    integer bit_index;
    always @* begin
        case (phase)
            0: data = {DATA_BITS{1'b0}};
            1: data = {DATA_BITS{1'b1}};
            2, 3: begin
                for (bit_index = 0; bit_index < DATA_BITS; bit_index = bit_index + 1)
                    data[bit_index] = bit_index[0] ^ address[0] ^ phase[0];
            end
            default: data = address >> ((phase - 4) * DATA_BITS);
        endcase
    end
endmodule
