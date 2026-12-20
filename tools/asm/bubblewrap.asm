; Word wrap for the dialogue renderer 0x08070EB0 (tools/bubblewrap.py; docs/re/engine.md "Word wrap").
; fit.py wraps dialogue for the 108-px bubble (96 px of text), but some scenes open a smaller bubble
; (bubble image table 0x08AB1C6C by style/size: e.g. 128x88 outer, text surface 84 px, so 72 px of
; text and 3 lines) and the renderer then broke lines mid-word ("Just leave me a|lone,").
; Site 0x08070F8A, right after the text-surface width call: "ldr r0,[sp,#8]; lsls r0,#16;
; asrs r6,r0,#16". It now calls here (veneer 0x08040150, r3) and gets r6 = width, or r6 = 0 (=
; break before this char) when r7 is a space and the word after it does not fit on this line;
; the space then gets width 0 ([caller sp+4] = 0) so the new line has no indent.
; Renderer: r5 = text object; [r5+0x1C] x; [r5+0x26] letter spacing; [r5+0x28] -> u16 queue of the
; chars still to draw (next char first), u16 [r5+0x2E] = count; font [r5+0x14], measure fn =
; vtable [font+4] +0x1C (adj +0x18): fn(out, font+adj, char) -> out.w.
.gba
.thumb
.create OUTFILE, BASE

FRAME equ 28                    ; push 5 regs + sub sp,#8 (caller sp = sp + FRAME)

wrap:
    push {r4,r5,r7,lr}
    push {r0}
    sub  sp,#8
    ldr  r0,[sp,#FRAME+8]       ; caller [sp+8]: width in the low half
    lsl  r0,r0,#16
    asr  r6,r0,#16
    cmp  r7,#0x20
    bne  @@ret
    ; right edge after the space: x + w(space); tested with the renderer's margin
    mov  r0,#0x1C
    ldsh r4,[r5,r0]
    add  r0,sp,#FRAME+4
    mov  r1,#0
    ldsh r0,[r0,r1]
    add  r4,r4,r0
    mov  r0,r7
    bl   addsp
    cmp  r0,r6
    bgt  @@brk
    ldr  r7,[r5,#0x28]          ; next char
    mov  r0,#0x2E
    ldsh r0,[r5,r0]
    str  r0,[sp,#8]             ; chars left (the pushed r0 slot)
@@word:
    ldr  r0,[sp,#8]
    cmp  r0,#0
    ble  @@fits
    sub  r0,#1
    str  r0,[sp,#8]
    ldrh r2,[r7]
    cmp  r2,#0x20               ; space, newline, controls end the word; SJIS (the ~ glyph,
    ble  @@fits                 ; ellipsis, hearts) belongs to it
    add  r7,#2
    ldr  r1,[r5,#0x14]
    ldr  r3,[r1,#4]
    mov  r0,#0x18
    ldsh r0,[r3,r0]
    add  r1,r1,r0
    ldr  r3,[r3,#0x1C]
    mov  r0,sp
    bl   callr3
    mov  r0,sp
    mov  r1,#0
    ldsh r0,[r0,r1]
    add  r4,r4,r0
    sub  r0,r7,#2               ; the char again (measure fills more than 4 bytes at sp)
    ldrh r0,[r0]
    bl   addsp
    cmp  r0,r6
    ble  @@word
@@brk:
    mov  r0,#0
    add  r1,sp,#FRAME+4
    strh r0,[r1]
    mov  r6,#0
@@fits:
@@ret:
    add  sp,#8
    pop  {r0}
    pop  {r4,r5,r7}
    pop  {r1}
    bx   r1

; r0 = r4 + margin [r5+0x26] when it is set and 0x08094510(char r0) returns 0, else r4: the
; renderer's own overflow test (0x08070F90..0x08070FC8: x + w [+ margin] > width; the margin,
; 12 in the bubbles, is in the test only, not in the advance)
addsp:
    push {lr}
    mov  r1,#0x26
    ldsh r1,[r5,r1]
    cmp  r1,#0
    beq  @@plain
    ldr  r3,=0x08094511
    bl   callr3
    lsl  r0,r0,#24
    cmp  r0,#0
    bne  @@plain
    mov  r1,#0x26
    ldsh r1,[r5,r1]
    add  r0,r4,r1
    b    @@done
@@plain:
    mov  r0,r4
@@done:
    pop  {r1}
    bx   r1

callr3:
    bx   r3

.pool
.close
