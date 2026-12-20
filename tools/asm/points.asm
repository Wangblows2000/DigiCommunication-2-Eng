; Results screen "Shop Points" value (tools/points.py; docs/re/engine.md "Numbers").
; 0x0800B9D4 draws [obj+0xA0] (points in units of 10,000, capped at 999,999) with the 12x16
; digit font g12x16 (MFM 0xD823EC, fixed 12 px cells) as "%8s" of "%d<0x3B>%d<0x3A>"
; (億 / 万 glyphs) into a text grid (0x08071310). The surface holds 8 cells, so full digits with
; commas ("9,999,990,000") cannot fit. English: always millions, "%d.%02dM" ("118.95M",
; "9999.99M", "0.99M"; 0 -> "0").
; The grid draws only codes 0x20 and 0x30..0x3B of this font (seen in game, engine9: ',' '.'
; '<' '=' draw nothing even with glyphs in their slots), so '.' is code 0x3A and 'M' 0x3B:
; points.py copies the '.' / 'M' glyphs (slots 0x2E / 0x3C, drawn by tools/gfx/g12x16.py) over
; the unused 万 / 億 slots after the graphics insert.
; Entered from 0x0800B9F2 with r6 = value, r8 = obj; returns to 0x0800BA6E (draws sp+8).
.gba
.thumb
.create OUTFILE, BASE

SPRINTF     equ 0x0807A71C
DIV         equ 0x08073FDC      ; r0 / r1
MOD         equ 0x08073FE4      ; r0 % r1
BACK        equ 0x0800BA6E

points:
    cmp  r6,#0
    beq  @@zero
    mov  r0,r6
    mov  r1,#100
    ldr  r3,=DIV|1
    bl   callr3
    mov  r4,r0                  ; millions
    mov  r0,r6
    mov  r1,#100
    ldr  r3,=MOD|1
    bl   callr3
    mov  r3,r0                  ; hundredths
    add  r0,sp,#0x28
    ldr  r1,=fmtM
    mov  r2,r4
    ldr  r4,=SPRINTF|1
    bl   callr4
    b    @@pad
@@zero:
    add  r0,sp,#0x28
    ldr  r1,=fmt0
    mov  r2,#0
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
fmtM: .ascii "%d", 0x3A, "%02d", 0x3B, 0
fmt0: .ascii "%d", 0
fmt8: .ascii "%8s", 0
.align 4
.close
