; Big banner (MBM 0xD7CBC4, docs/re/graphics-banner.md), assembled by tools/banner.py with armips.
; The game draws two centred lines ("あと" / "300万円") from a glyph sheet of 16x32 cells; the
; line bytes are glyph indices. English needs letters, commas and full numbers, so:
;  compose  replaces 0x0802402C: draws an ASCII line with a per-character (column, width) table
;           (TABLE, 96 entries for 0x20..0x7F, written by banner.py; column 0xFF = blank advance)
;           in tile units; bytes < 0x20 draw nothing. Centred like the original: x = (12 - W) / 2.
;  text     replaces 0x08040144: builds the two lines (16-byte buffers 0x03001110 + idx*32 and
;           +16) as  "SUDDEN" / "DEATH",  "BANKRUPT" / "IN n DAY(S)",  or
;           "<value with commas><unit part 1>" / "<unit part 2>"  where the mission's unit string
;           is "plural|line2" or "singular^plural|line2" (repointed getters, banner.py UNITS).
.gba
.thumb
.create OUTFILE, BASE

GETRES      equ 0x08056BF5
STRLEN      equ 0x0807A84D
SPRINTF     equ 0x0807A71D
BMP_A       equ 0x08069F59
BMP_B       equ 0x08069F9D
BLIT        equ 0x0806052D
IS_SUDDEN   equ 0x08040139
PLAYER      equ 0x0804195D
DEBT_DAYS   equ 0x0803F741
LINEBUF     equ 0x03001110
LINEMAX     equ 15

; entry addresses for banner.py
    .word compose+1
    .word text+1

; ------------------------------------------------------------------ compose(obj, pos, str)
; entry patch at 0x0802402C: ldr r3,[pc,#0]; bx r3; .word compose|1
compose:
    push {r4-r7,lr}
    mov  r4,r8
    mov  r5,r9
    mov  r6,r10
    mov  r7,r11
    push {r4-r7}
    sub  sp,#0x28
    str  r0,[sp,#0x1c]          ; obj
    str  r1,[sp,#0x20]          ; packed pos (x | y << 16)
    str  r2,[sp,#0x24]          ; string
    mov  r0,#12
    ldr  r3,=GETRES
    bl   callr3
    mov  r10,r0                 ; sheet
    ; total width in tiles
    ldr  r5,[sp,#0x24]
    mov  r6,#0
@@measure:
    ldrb r0,[r5]
    cmp  r0,#0
    beq  @@measured
    bl   glyph
    add  r6,r6,r1
    add  r5,#1
    b    @@measure
@@measured:
    mov  r0,#12
    sub  r0,r0,r6
    asr  r0,r0,#1
    mov  r9,r0                  ; running x (tiles, relative to pos.x)
    ldr  r5,[sp,#0x24]
@@loop:
    ldrb r0,[r5]
    cmp  r0,#0
    beq  @@end
    bl   glyph                  ; r0 = column (0xFF = none), r1 = width
    mov  r8,r1
    cmp  r0,#0xFF
    beq  @@advance
    mov  r7,r0                  ; column
    mov  r0,r10
    ldr  r3,=BMP_A
    bl   callr3
    mov  r6,r0
    add  r0,sp,#0xc
    mov  r1,r10
    ldr  r3,=BMP_B
    bl   callr3
    ; rect (x0, 0, x0 + w, 4) at sp+0x10
    add  r0,sp,#0x10
    strh r7,[r0]
    mov  r1,#0
    strh r1,[r0,#2]
    mov  r1,r8
    add  r1,r7,r1
    strh r1,[r0,#4]
    mov  r1,#4
    strh r1,[r0,#6]
    ; destination: (pos.x + x, pos.y)
    add  r0,sp,#0x20
    ldrh r1,[r0]
    add  r1,r9
    add  r0,sp,#0x18
    strh r1,[r0]
    add  r1,sp,#0x20
    ldrh r1,[r1,#2]
    strh r1,[r0,#2]
    ldr  r0,[sp,#0x18]
    str  r0,[sp,#4]
    ldr  r0,[sp,#0x1c]
    ldr  r0,[r0,#0x3c]
    mov  r1,#0x12
    ldsh r1,[r0,r1]
    str  r1,[sp,#8]
    ldr  r0,[sp,#0x14]
    str  r0,[sp]
    ldr  r0,[sp,#0x1c]
    ldr  r0,[r0,#0x34]
    mov  r1,r6
    ldr  r2,[sp,#0xc]
    ldr  r3,[sp,#0x10]
    ldr  r4,=BLIT
    bl   callr4
@@advance:
    add  r9,r8
    add  r5,#1
    b    @@loop
@@end:
    add  sp,#0x28
    pop  {r4-r7}
    mov  r8,r4
    mov  r9,r5
    mov  r10,r6
    mov  r11,r7
    pop  {r4-r7}
    pop  {r0}
    bx   r0

; r0 = byte -> r0 = column (0xFF none), r1 = width (tiles). Keeps r2-r7.
glyph:
    cmp  r0,#0x20
    blt  @@ctl
    cmp  r0,#0x7F
    bgt  @@ctl
    sub  r0,#0x20
    lsl  r0,r0,#1
    ldr  r1,=TABLE
    add  r1,r1,r0
    ldrb r0,[r1]
    ldrb r1,[r1,#1]
    bx   lr
@@ctl:
    mov  r0,#0xFF
    mov  r1,#0
    bx   lr

; ------------------------------------------------------------------ text(obj, idx, &l1, &l2)
; entry patch at 0x08040144: push {r4}; ldr r4,[pc,#4]; bx r4; nop; .word text|1
text:
    pop  {r4}
    push {r4-r7,lr}
    sub  sp,#8
    mov  r4,r0
    mov  r6,r1
    lsl  r1,r6,#5
    ldr  r5,=LINEBUF
    add  r5,r5,r1
    str  r5,[r2]
    mov  r7,r5
    add  r7,#16
    str  r7,[r3]
    mov  r0,r4
    ldr  r3,=IS_SUDDEN
    bl   callr3
    lsl  r0,r0,#24
    cmp  r0,#0
    beq  @@notsudden
    mov  r0,r5
    ldr  r1,=s_sudden1
    bl   copyz
    mov  r0,r7
    ldr  r1,=s_sudden2
    bl   copyz
    b    @@ret
@@notsudden:
    ldr  r0,[r4]
    mov  r1,r6
    ldr  r3,=PLAYER
    bl   callr3
    ldr  r3,=DEBT_DAYS
    bl   callr3
    cmp  r0,#0
    beq  @@goal
    mov  r1,#3
    sub  r0,r1,r0
    bge  @@days_ok
    mov  r0,#0
@@days_ok:
    mov  r6,r0
    mov  r0,r5
    ldr  r1,=s_bankrupt1
    bl   copyz
    ldr  r1,=s_bankrupt_n
    cmp  r6,#1
    bne  @@plural
    ldr  r1,=s_bankrupt_1
@@plural:
    mov  r0,r7
    mov  r2,r6
    ldr  r3,=SPRINTF
    bl   callr3
    b    @@ret
@@goal:
    ; value = vcall(+0x58)(obj, idx)
    ldr  r1,[r4,#0x10]
    add  r1,#0x58
    mov  r2,#0
    ldsh r0,[r1,r2]
    add  r0,r4,r0
    ldr  r2,[r1,#4]
    mov  r1,r6
    mov  r3,r2
    bl   callr3
    str  r0,[sp]
    ; unit = vcall(+0x60)(obj)
    ldr  r1,[r4,#0x10]
    add  r1,#0x60
    mov  r2,#0
    ldsh r0,[r1,r2]
    add  r0,r4,r0
    ldr  r3,[r1,#4]
    bl   callr3
    str  r0,[sp,#4]
    ; line 1: number with commas
    ldr  r0,[sp]
    mov  r1,r5
    bl   commas                 ; r0 = end of the number in line 1
    ; unit part 1: singular part (before '^') if value == 1, else the plural part
    ldr  r1,[sp,#4]
    mov  r2,r1
@@findcaret:
    ldrb r3,[r2]
    cmp  r3,#0
    beq  @@nocaret
    cmp  r3,#0x7C               ; '|'
    beq  @@nocaret
    cmp  r3,#0x5E               ; '^'
    beq  @@caret
    add  r2,#1
    b    @@findcaret
@@caret:
    ldr  r3,[sp]
    cmp  r3,#1
    beq  @@part1                ; singular: r1 = start, stops at '^'
    add  r1,r2,#1               ; plural part follows '^'
    b    @@part1
@@nocaret:
@@part1:
    ; copy r1 -> r0 until NUL, '|' or '^', at most line 1 + 15
    mov  r2,r5
    add  r2,#LINEMAX
@@c1:
    ldrb r3,[r1]
    cmp  r3,#0
    beq  @@c1end
    cmp  r3,#0x7C
    beq  @@c1end
    cmp  r3,#0x5E
    beq  @@c1end
    cmp  r0,r2
    bge  @@c1end
    strb r3,[r0]
    add  r0,#1
    add  r1,#1
    b    @@c1
@@c1end:
    mov  r3,#0
    strb r3,[r0]
    ; line 2: after '|' (skip the rest of part 1 first)
    strb r3,[r7]
@@skip:
    ldrb r3,[r1]
    cmp  r3,#0
    beq  @@ret
    add  r1,#1
    cmp  r3,#0x7C
    bne  @@skip
    mov  r0,r7
    bl   copyz
@@ret:
    add  sp,#8
    pop  {r4-r7}
    pop  {r0}
    bx   r0

; copy NUL-terminated r1 -> r0, at most LINEMAX bytes + NUL. Keeps r4-r7.
copyz:
    mov  r2,r0
    add  r2,#LINEMAX
@@l:
    ldrb r3,[r1]
    cmp  r0,r2
    blt  @@ok
    mov  r3,#0
@@ok:
    strb r3,[r0]
    cmp  r3,#0
    beq  @@x
    add  r0,#1
    add  r1,#1
    b    @@l
@@x:
    bx   lr

; r0 = value (clamped to 0..999,999,999), r1 = buffer -> r0 = end (NUL written). Keeps r4-r7.
commas:
    push {r4-r6,lr}
    cmp  r0,#0
    bge  @@pos
    mov  r0,#0
@@pos:
    ldr  r2,=999999999
    cmp  r0,r2
    ble  @@inrange
    mov  r0,r2
@@inrange:
    ldr  r4,=pow10
    mov  r5,#0                  ; started
    mov  r6,#9                  ; digits left
@@digit:
    ldr  r2,[r4]
    mov  r3,#0x30
@@sub:
    cmp  r0,r2
    blt  @@subdone
    sub  r0,r0,r2
    add  r3,#1
    b    @@sub
@@subdone:
    cmp  r6,#1
    beq  @@emit                 ; last digit always
    cmp  r5,#0
    bne  @@emit
    cmp  r3,#0x30
    beq  @@next
@@emit:
    strb r3,[r1]
    add  r1,#1
    mov  r5,#1
    cmp  r6,#7
    beq  @@comma
    cmp  r6,#4
    bne  @@next
@@comma:
    mov  r3,#0x2C
    strb r3,[r1]
    add  r1,#1
@@next:
    add  r4,#4
    sub  r6,#1
    bne  @@digit
    mov  r3,#0
    strb r3,[r1]
    mov  r0,r1
    pop  {r4-r6}
    pop  {r1}
    bx   r1

callr3:
    bx   r3
callr4:
    bx   r4

.align 4
pow10:
    .word 100000000, 10000000, 1000000, 100000, 10000, 1000, 100, 10, 1
s_sudden1:
    .asciiz "SUDDEN"
.align 4
s_sudden2:
    .asciiz "DEATH"
.align 4
s_bankrupt1:
    .asciiz "BANKRUPT"
.align 4
s_bankrupt_n:
    .asciiz "IN %d DAYS"
.align 4
s_bankrupt_1:
    .asciiz "IN %d DAY"
.align 4
.pool
.close
