; Detail-window pager (tools/pager.py assembles this with armips and writes it at BASE).
; The character/card detail window (docs/re/boxes.md detail20) already pages: its object keeps
; up to 16 string pointers (+0x5C), count +0x5A, index +0x58; A/RIGHT next page, LEFT back,
; "%d/%d" drawn when count > 1 (0x0804155C, 0x08041504). Pages are added one per description
; string by add_page 0x080414B0(obj, str). The text surface holds 5 lines, and a 6th+ line
; draws past it and corrupts the screen, so long English descriptions carry 0x0C page breaks
; (tools/fit.py) and this wrapper adds one page per 0x0C-separated part. The string lives in
; the decoded script block in EWRAM, so each break is NUL-ed for the copy and restored.
.gba
.thumb
.create OUTFILE, BASE

ADD_PAGE    equ 0x080414B0
MAX_PAGES   equ 16

; add_page entry is patched to "ldr r2,=wrap; bx r2" (8 bytes)
wrap:
    push {r4-r6,lr}
    mov  r4,r0                ; window object
    mov  r5,r1                ; string
@@next:
    mov  r6,r5
@@scan:
    ldrb r0,[r6]
    cmp  r0,#0
    beq  @@last
    cmp  r0,#0x0C
    beq  @@split
    add  r6,#1
    b    @@scan
@@split:
    mov  r0,r4
    add  r0,#0x5A
    ldrh r0,[r0]
    cmp  r0,#MAX_PAGES-1
    bge  @@last               ; no slot left: the rest stays in this page (break is ignored)
    mov  r0,#0
    strb r0,[r6]
    mov  r0,r4
    mov  r1,r5
    bl   orig
    mov  r0,#0x0C
    strb r0,[r6]
    add  r5,r6,#1
    b    @@next
@@last:
    mov  r0,r4
    add  r0,#0x5A
    ldrh r0,[r0]
    cmp  r0,#MAX_PAGES
    bge  @@done
    mov  r0,r4
    mov  r1,r5
    bl   orig
@@done:
    pop  {r4-r6}
    pop  {r0}
    bx   r0

; the 8 overwritten bytes of add_page, then jump back into it
orig:
    push {r4-r7,lr}
    mov  r7,r8
    push {r7}
    add  r6,r0,#0
    ldr  r7,=ADD_PAGE+8+1
    bx   r7

.pool
.close
