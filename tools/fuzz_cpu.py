#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fuzz_cpu.py - тест ядра на случайных программах (instruction-level).
Генерируется случайная программа (все команды ISA, кроме JR; ветвления и JUMP только вперёд),
выполняется на RTL (tb/tb_fuzz.v) и на эталонной модели ISA на Python (написана по docs/ISA.md).
Сравниваются итоговые R1-R7, флаги Z/C, RAM, LED и SEG.

Использование: python3 tools/fuzz_cpu.py [число_программ]     (make fuzz)
"""
import random, subprocess, sys
M=0xFFFF
def enc_r(op,rd,rs,rt): return (op<<11)|(rd<<8)|(rs<<5)|(rt<<2)
def enc_i(op,rd,rs,imm): return (op<<11)|(rd<<8)|(rs<<5)|(imm&0x1F)
def enc_l(op,rd,imm8): return (op<<11)|(rd<<8)|(imm8&0xFF)
def enc_j(op,f): return (op<<11)|(f&0x7FF)
def sx(v,bits): return v-(1<<bits) if v&(1<<(bits-1)) else v

class Model:
    def __init__(s,prog):
        s.rom=prog+[0xA000]*(2048-len(prog)); s.r=[0]*8; s.pc=0; s.z=0; s.c=0
        s.ram=[0]*256; s.led=0; s.seg=0xFFFF; s.halt=False
    def rd_(s,a): return 0 if a==0 else s.r[a]
    def setr(s,a,v):
        if a!=0: s.r[a]=v&M
    def setf(s,y,c): s.z=int((y&M)==0); s.c=int(c)
    def load(s,a):
        a&=M
        if a<0x100: return s.ram[a]
        if a==0xFF00: return 0
        if a==0xFF01: return 0
        if a==0xFF02: return s.led
        if a==0xFF03: return s.seg
        return 0
    def store(s,a,v):
        a&=M
        if a<0x100: s.ram[a]=v&M
        elif a==0xFF02: s.led=v&M
        elif a==0xFF03: s.seg=v&M
    def step(s):
        ins=s.rom[s.pc]; op=ins>>11; rd=(ins>>8)&7; rs=(ins>>5)&7; rt=(ins>>2)&7
        i5=ins&31; i8=ins&255; f=ins&0x7FF
        A=s.rd_(rs); B=s.rd_(rt); nxt=(s.pc+1)&0x7FF
        if op==0: t=A+B; y=t&M; s.setr(rd,y); s.setf(y,t>>16)
        elif op==1: t=A+((~B)&M)+1; y=t&M; s.setr(rd,y); s.setf(y,t>>16)
        elif op in(2,3,4):
            y={2:A&B,3:A|B,4:A^B}[op]; s.setr(rd,y); s.setf(y,0)
        elif op==5: y=(~A)&M; s.setr(rd,y); s.setf(y,0)
        elif op==6: y=(A<<1)&M; s.setr(rd,y); s.setf(y,A>>15)
        elif op==7: y=A>>1; s.setr(rd,y); s.setf(y,A&1)
        elif op==8: t=A+((~B)&M)+1; s.setf(t&M,t>>16)
        elif op==9:
            y=A%10000; bcd=0
            for k in range(4): bcd|=((y//10**k)%10)<<(4*k)
            s.setr(rd,bcd); s.setf(bcd,int(A>=10000))
        elif op==0xA: t=A+(sx(i5,5)&M); y=t&M; s.setr(rd,y); s.setf(y,t>>16)
        elif op==0xB: s.setr(rd,i8)
        elif op==0xC: s.setr(rd,(i8<<8)|(s.rd_(rd)&0xFF))
        elif op==0xD: s.setr(rd,s.load(A+sx(i5,5)))
        elif op==0xE: s.store(A+sx(i5,5),s.rd_(rd))
        elif op==0xF: nxt=f
        elif op in(0x10,0x11,0x12,0x13):
            cond={0x10:s.z==1,0x11:s.z==0,0x12:s.c==0,0x13:s.c==1}[op]
            if cond: nxt=(s.pc+1+sx(f,11))&0x7FF
        elif op==0x15: nxt=A&0x7FF
        else: s.halt=True; return
        s.pc=nxt
    def run(s,maxn=5000):
        n=0
        while not s.halt and n<maxn: s.step(); n+=1
        return n

def gen(rng,n):
    prog=[]
    for k in range(n):
        remaining=n-k
        c=rng.random()
        rd=rng.randrange(8); rs=rng.randrange(8); rt=rng.randrange(8)
        if c<0.45: prog.append(enc_r(rng.choice([0,1,2,3,4,5,6,7,8,9]),rd if True else 0,rs,rt))
        elif c<0.60: prog.append(enc_i(0xA,rd,rs,rng.randrange(32)))
        elif c<0.72: prog.append(enc_l(0xB,rd,rng.randrange(256)))
        elif c<0.80: prog.append(enc_l(0xC,rd,rng.randrange(256)))
        elif c<0.88: prog.append(enc_i(rng.choice([0xD,0xE]),rd,rs,rng.randrange(32)))
        elif c<0.97:
            op=rng.choice([0x10,0x11,0x12,0x13]); off=rng.randrange(0,min(6,remaining))
            prog.append(enc_j(op,off))
        else:
            tgt=min(n,k+1+rng.randrange(0,min(6,remaining)))
            prog.append(enc_j(0xF,tgt))
    prog.append(0xA000)
    return prog

def run_rtl(prog,name):
    with open(name,'w') as fh:
        for w in prog: fh.write(format(w,'016b')+'\n')
    out=subprocess.run(['vvp','sim/fuzz.vvp','+rom='+name],capture_output=True,text=True).stdout.split('\n')
    d={'M':[]}
    for l in out:
        p=l.split()
        if not p: continue
        if p[0]=='M': d['M'].append(int(p[1]))
        elif p[0] in('HALT','REGS','FLAGS','IO'): d[p[0]]=list(map(int,p[1:]))
    return d

rng=random.Random(12345); bad=0; N=int(sys.argv[1]) if len(sys.argv)>1 else 100
for t in range(N):
    prog=gen(rng,rng.randrange(20,80))
    m=Model(prog); m.run()
    d=run_rtl(prog,'sim/fuzz_prog.mem')
    exp={'HALT':[1],'REGS':m.r[1:],'FLAGS':[m.z,m.c],'IO':[m.led,m.seg],'M':m.ram}
    for k in exp:
        if d.get(k)!=exp[k]:
            bad+=1; print('MISMATCH test',t,k,'rtl',d.get(k) if k!='M' else '...', 'model',exp[k] if k!='M' else '...'); break
print('tests',N,'mismatches',bad)
sys.exit(int(bad != 0))
