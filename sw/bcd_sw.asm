; =============================================================================
; bcd_sw.asm : преобразование двоичного числа в упакованный BCD ПРОГРАММНО
;              (повторным вычитанием 1000, 100, 10). Служит для сравнения с
;              аппаратной инструкцией BIN2BCD (sw/bcd_hw.asm).
;   Вход:  RAM[value]  - число 0..9999
;   Выход: RAM[result] - упакованный BCD (4 тетрады)
; =============================================================================
        .data
value:  .word 0
result: .word 0

        .text
        LOAD  R1, [R0+value]        ; R1 = число
        LDI   R2, 0                 ; R2 = накапливаемый BCD

        LDI   R3, 0                 ; --- тысячи ---
        LI    R4, 1000
th:     CMP   R1, R4
        BLO   th_done
        SUB   R1, R1, R4
        ADDI  R3, R3, 1
        JUMP  th
th_done:
        SHL   R2, R2
        SHL   R2, R2
        SHL   R2, R2
        SHL   R2, R2                ; R2 <<= 4
        ADD   R2, R2, R3            ; + цифра

        LDI   R3, 0                 ; --- сотни ---
        LDI   R4, 100
hu:     CMP   R1, R4
        BLO   hu_done
        SUB   R1, R1, R4
        ADDI  R3, R3, 1
        JUMP  hu
hu_done:
        SHL   R2, R2
        SHL   R2, R2
        SHL   R2, R2
        SHL   R2, R2
        ADD   R2, R2, R3

        LDI   R3, 0                 ; --- десятки ---
        LDI   R4, 10
te:     CMP   R1, R4
        BLO   te_done
        SUB   R1, R1, R4
        ADDI  R3, R3, 1
        JUMP  te
te_done:
        SHL   R2, R2
        SHL   R2, R2
        SHL   R2, R2
        SHL   R2, R2
        ADD   R2, R2, R3

        SHL   R2, R2                ; --- единицы: остаток в R1 ---
        SHL   R2, R2
        SHL   R2, R2
        SHL   R2, R2
        ADD   R2, R2, R1

        STORE R2, [R0+result]
        HLT
