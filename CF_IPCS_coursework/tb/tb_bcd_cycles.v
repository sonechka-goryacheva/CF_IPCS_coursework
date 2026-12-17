`timescale 1ns/1ps
// =============================================================================
// tb_bcd_cycles.v : сравнение аппаратной инструкции BIN2BCD с программным
//   преобразованием (sw/bcd_sw.asm и sw/bcd_hw.asm). Для каждого значения
//   запускаются две одинаковые SoC; считается число тактов от снятия сброса до
//   останова, результат проверяется по эталону, вычисленному в тестбенче.
// =============================================================================
module tb_bcd_cycles;
    reg clk = 1'b0;
    reg rst = 1'b1;
    always #5 clk = ~clk;

    wire        h_sw, h_hw, kv_sw, kv_hw;
    wire [15:0] led_sw, led_hw, seg_sw, seg_hw;

    soc_top #(.ROM_FILE("sw/bcd_sw.rom.mem"), .RAM_FILE("sw/bcd_sw.ram.mem")) u_sw (
        .clk(clk), .rst(rst), .key_press(1'b0), .key_code(4'd0), .key_valid(kv_sw),
        .led(led_sw), .seg(seg_sw), .halted(h_sw));
    soc_top #(.ROM_FILE("sw/bcd_hw.rom.mem"), .RAM_FILE("sw/bcd_hw.ram.mem")) u_hw (
        .clk(clk), .rst(rst), .key_press(1'b0), .key_code(4'd0), .key_valid(kv_hw),
        .led(led_hw), .seg(seg_hw), .halted(h_hw));

    integer vals [0:6];
    integer i, c_sw, c_hw, errors, v;
    reg [15:0] expected;

    function [15:0] to_bcd(input integer n);
        to_bcd = ((n / 1000) % 10) << 12 | ((n / 100) % 10) << 8 | ((n / 10) % 10) << 4 | (n % 10);
    endfunction

    initial begin
        vals[0] = 0;    vals[1] = 7;    vals[2] = 42;   vals[3] = 999;
        vals[4] = 1234; vals[5] = 5678; vals[6] = 9999;
        errors = 0;
        $display("Значение | Программно, тактов | BIN2BCD, тактов | Ускорение");
        $display("---------+--------------------+-----------------+----------");
        for (i = 0; i < 7; i = i + 1) begin
            v = vals[i];
            rst <= 1'b1;
            repeat (3) @(posedge clk);
            u_sw.u_mem.u_ram.mem[0] = v;           // входное число (во время сброса)
            u_hw.u_mem.u_ram.mem[0] = v;
            rst <= 1'b0;
            c_sw = 0; c_hw = 0;
            while (!(h_sw && h_hw)) begin
                @(posedge clk);
                if (!h_sw) c_sw = c_sw + 1;
                if (!h_hw) c_hw = c_hw + 1;
            end
            repeat (2) @(posedge clk);
            expected = to_bcd(v);
            if (u_sw.u_mem.u_ram.mem[1] !== expected || u_hw.u_mem.u_ram.mem[1] !== expected) begin
                errors = errors + 1;
                $display("ОШИБКА: значение %0d: sw=%h hw=%h ожидалось %h", v,
                         u_sw.u_mem.u_ram.mem[1], u_hw.u_mem.u_ram.mem[1], expected);
            end
            $display("%8d | %18d | %15d | %0d.%0d", v, c_sw, c_hw, c_sw / c_hw, (c_sw * 10 / c_hw) % 10);
        end
        if (errors == 0) $display("TEST PASSED: оба способа дают верный BCD");
        else             $display("TEST FAILED: ошибок = %0d", errors);
        $finish;
    end
endmodule
