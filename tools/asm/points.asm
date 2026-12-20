; Results screen "Shop Points" value (tools/points.py; docs/re/engine.md "Numbers").
; 0x0800B9D4 draws [obj+0xA0] (points in units of 10,000, capped at 999,999) with the 12x16
; digit font g12x16 (MFM 0xD823EC, codes 0x20..0x3F, fixed 12 px cells) as "%8s" of
; "%d<0x3B>%d<0x3A>" (億 / 万 glyphs). The surface holds 8 cells, so full digits with commas
; ("9,999,990,000") cannot fit. English: "%d,000" below 1 M, "%d.%02dM" below 1 B, "%d.%02dB".
; 'M' and 'B' are glyph codes 0x3C / 0x3D (blank slots redrawn by the graphics side).
; Entered from 0x0800B9F2 with r6 = value, r8 = obj; returns to 0x0800BA6E (draws sp+8).
.gba
.thumb
.create OUTFILE, BASE

SPRINTF     equ 0x0807A71C
DIV         equ 0x08073FDC      ; r0 / r1
MOD         equ 0x08073FE4      ; r0 % r1
BACK        equ 0x0800BA6E

points:
    ldr  r0,=100000
    cmp  r6,r0
    blt  @@mill
    mov  r0,r6
    ldr  r1,=100000
    ldr  r3,=DIV|1
    bl   callr3
    mov  r4,r0                  ; billions
    mov  r0,r6
    ldr  r1,=100000
    ldr  r3,=MOD|1
    bl   callr3
    ldr  r1,=1000
    ldr  r3,=DIV|1
    bl   callr3
    mov  r5,r0                  ; hundredths
    ldr  r7,=fmtB
    b    @@two
@@mill:
    cmp  r6,#100
    blt  @@thou
    mov  r0,r6
    mov  r1,#100
    ldr  r3,=DIV|1
    bl   callr3
    mov  r4,r0
    mov  r0,r6
    mov  r1,#100
    ldr  r3,=MOD|1
    bl   callr3
    mov  r5,r0
    ldr  r7,=fmtM
@@two:
    add  r0,sp,#0x28
    mov  r1,r7
    mov  r2,r4
    mov  r3,r5
    ldr  r4,=SPRINTF|1
    bl   callr4
    b    @@pad
@@thou:
    ldr  r1,=fmtK
    cmp  r6,#0
    bne  @@k
    ldr  r1,=fmt0
@@k:
    mov  r2,#10
    mul  r2,r6
    add  r0,sp,#0x28
    ldr  r4,=SPRINTF|1
    bl   callr4
@@pad:
    add  r0,sp,#8
    ldr  r1,=fmt8
    add  r2,sp,#0x28
    ldr  r4,=SPRINTF|1
    bl   callr4
    ldr  r0,=BACK|1
    bx   r0

callr3:
    bx   r3
callr4:
    bx   r4

.pool
fmtB: .ascii "%d.%02d", 0x3D, 0
fmtM: .ascii "%d.%02d", 0x3C, 0
fmtK: .ascii "%d,000", 0
fmt0: .ascii "%d", 0
fmt8: .ascii "%8s", 0
.align 4
.close
