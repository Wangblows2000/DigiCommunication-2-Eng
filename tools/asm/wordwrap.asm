; Word wrap for the bitmap text drawer 0x08051914 (tools/wordwrap.py; docs/re/engine.md "Word wrap").
; That loop (stage select "Win Condition: %-s", detail window, other run-time strings) breaks a
; line when x + w > surface width, i.e. in the middle of words ("Earn 3,000,|000 yen").
; Site 0x08051A16: "bl 0x0806F6B4 (surface width); cmp r4,r0; ble draw". The bl now comes here:
;   r0 = surface (arg of 0x0806F6B4), r4 = x + w of this char, r7 = char.
; Returns the width in r0, or 0 to force the line break when r7 is a space and the word after
; it (bytes 0x21..0x7F up to the next space, newline, NUL or SJIS char) does not fit on this
; line; the space then gets width 0 ([caller sp+0x10] = 0) so the new line has no indent.
; Caller frame (sp at the bl): +0x10 glyph w (u16), +0x2C text object, +0x30 next byte ptr.
.gba
.thumb
.create OUTFILE, BASE

FRAME equ 28                    ; push 5 regs + sub sp,#8

wrap:
    push {r4-r7,lr}
    sub  sp,#8
    ldr  r3,=0x0806F6B5
    bl   callr3                 ; r0 = surface width
    mov  r6,r0
    cmp  r7,#0x20
    bne  @@ret
    cmp  r4,r6
    bgt  @@brk                  ; the space itself does not fit: break, no indent
    mov  r5,r4                  ; running right edge
    ldr  r7,[sp,#FRAME+0x30]    ; next byte
@@word:
    ldrb r2,[r7]
    cmp  r2,#0x20
    ble  @@fits
    cmp  r2,#0x7F
    bhi  @@fits
    add  r7,#1
    ; measure(out, font + adj, char): font = [obj+0x14], vtable [font+4]: +0x18 adj, +0x1C fn
    ldr  r0,[sp,#FRAME+0x2C]
    ldr  r1,[r0,#0x14]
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
    add  r5,r5,r0
    ldr  r0,[sp,#FRAME+0x2C]
    mov  r1,#0x18
    ldsh r0,[r0,r1]             ; letter spacing [obj+0x18]
    add  r5,r5,r0
    cmp  r5,r6
    ble  @@word
    ; the word does not fit: break before it; the space takes no room
@@brk:
    mov  r0,#0
    add  r1,sp,#FRAME+0x10
    strh r0,[r1]
    mov  r6,#0
@@fits:
@@ret:
    mov  r0,r6
    add  sp,#8
    pop  {r4-r7}
    pop  {r1}
    bx   r1

callr3:
    bx   r3

.pool
.close
