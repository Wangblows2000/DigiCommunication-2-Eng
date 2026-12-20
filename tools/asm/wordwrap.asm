; Word wrap for the text renderer (tools/wordwrap.py; docs/re/engine.md "Word wrap").
; The per-character draw loop (0x08070EB0) breaks a line when x + w + spacing > box width
; (check at 0x08070FC8), i.e. in the middle of words. Dialogue is pre-wrapped by fit.py, but
; strings built at run time (UI formats with %s/%d, names, mission goals) are not. This check
; replaces "cmp r0,r6; ble; movs r2,#1" and returns the break flag in r0:
;   - the original test (x + w + sp > box) still breaks;
;   - at a space, the following word (chars > 0x20 still queued at [obj+0x28], count
;     [obj+0x2E]) is measured with the window's font; if it does not fit, the line breaks at
;     the space and the space gets width 0 (no indent on the new line).
; In: r0 = x + w + sp, r5 = text object, r6 = box width, r7 = char, r8 = &glyph (w, h).
; Keeps r5-r8 (r0-r4 are free at the call site).
.gba
.thumb
.create OUTFILE, BASE

wrap:
    push {r4-r7,lr}
    sub  sp,#8
    cmp  r0,r6
    bgt  @@yes
    cmp  r7,#0x20
    bne  @@no
    mov  r4,r0                  ; running right edge
    ldr  r7,[r5,#0x28]          ; queued chars (u16)
    mov  r0,r5
    add  r0,#0x2E
    mov  r1,#0
    ldsh r1,[r0,r1]
    str  r1,[sp,#4]             ; count
@@word:
    ldr  r1,[sp,#4]
    cmp  r1,#0
    ble  @@fits
    sub  r1,#1
    str  r1,[sp,#4]
    ldrh r2,[r7]
    add  r7,#2
    cmp  r2,#0x20
    ble  @@fits
    ; measure(font, out, char): font = [obj+0x14], vtable [font+4]: +0x18 adj, +0x1C fn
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
    cmp  r4,r6
    ble  @@word
    ; the word does not fit: break at this space, which then takes no room
    mov  r0,#0
    mov  r1,r8
    strh r0,[r1]
@@yes:
    mov  r0,#1
    b    @@ret
@@fits:
@@no:
    mov  r0,#0
@@ret:
    add  sp,#8
    pop  {r4-r7}
    pop  {r1}
    bx   r1

callr3:
    bx   r3

.pool
.close
