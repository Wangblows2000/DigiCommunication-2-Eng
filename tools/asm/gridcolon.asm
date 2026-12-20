; Text grid "set string" 0x08071310 (class 0x08071310 set / 0x08071348 draw, vtable 0x08FBEAC4;
; docs/re/boxes.md "Card window title"). Fixed 6-px cells, glyphs left-aligned, so a narrow ':'
; already leaves a gap in its own cell and ": " read as a double space ("Helper:  Gema").
; Same copy as the original (r0 = grid, r1 = string; strh 1 -> [grid+0x1E]; copy up to
; [grid+0x1A] chars to [grid+0x24], pad with spaces), but a space right after ':' is skipped.
; The text keeps "Helper: Gema" for the proportional (VWF) windows.
; Fits the original 54 bytes (0x08071310..0x08071346).
.gba
.thumb
.create OUTFILE, BASE

set:
    push {r4,lr}
    add  r3,r1,#0
    mov  r1,#1
    strh r1,[r0,#0x1E]
    mov  r2,#0x1A
    ldsh r1,[r0,r2]
    ldr  r2,[r0,#0x24]
@@loop:
    ldrb r0,[r3]
    cmp  r0,#0
    beq  @@pad
    add  r3,#1
    cmp  r0,#0x3A               ; ':'
    bne  @@store
    ldrb r4,[r3]
    cmp  r4,#0x20
    bne  @@store
    add  r3,#1                  ; drop the space after ':'
@@store:
    strb r0,[r2]
    add  r2,#1
    sub  r1,#1
    bgt  @@loop
    pop  {r4}
    pop  {r0}
    bx   r0
@@pad:
    mov  r0,#0x20
    b    @@store
.pool
.close
