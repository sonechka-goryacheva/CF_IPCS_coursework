`timescale 1ns/1ps
// tb_fuzz.v: выполняет программу из файла (+rom=файл), затем печатает R1-R7, флаги, LED/SEG и всю RAM.
// Используется tools/fuzz_cpu.py (make fuzz).
module tb_fuzz;
  reg clk=0, rst=1; wire halted, kv; wire [15:0] led, seg;
  reg kp=0; reg [3:0] kc=0;
  always #5 clk=~clk;
  soc_top dut(.clk(clk),.rst(rst),.key_press(kp),.key_code(kc),.key_valid(kv),.led(led),.seg(seg),.halted(halted));
  reg [1023:0] fn; integer i, cyc;
  initial begin
    #1;
    if ($value$plusargs("rom=%s", fn)) $readmemb(fn, dut.u_rom.mem);
    repeat(3) @(posedge clk); rst=0;
    cyc=0; while(!halted && cyc<5000) begin @(posedge clk); cyc=cyc+1; end
    @(posedge clk);
    $display("HALT %0d", halted);
    $display("REGS %0d %0d %0d %0d %0d %0d %0d", dut.u_cpu.dbg_r1,dut.u_cpu.dbg_r2,dut.u_cpu.dbg_r3,dut.u_cpu.dbg_r4,dut.u_cpu.dbg_r5,dut.u_cpu.dbg_r6,dut.u_cpu.dbg_r7);
    $display("FLAGS %0d %0d", dut.u_cpu.dbg_z, dut.u_cpu.dbg_c);
    $display("IO %0d %0d", led, seg);
    for (i=0;i<256;i=i+1) $display("M %0d", dut.u_mem.u_ram.mem[i]);
    $finish;
  end
endmodule
