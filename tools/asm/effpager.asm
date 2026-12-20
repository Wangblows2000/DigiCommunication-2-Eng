; Card explanation window pager (deck edit, R on a card; tools/effpager.py; docs/re/boxes.md effect90).
; The window (ctor 0x0803C1FC) shows script 0 of the card record: TEXT 0 = name, TEXT 1.. = one
; page each; count(card) 0x08039AE4 = TEXTs - 1, get(card, page) 0x08039AF8 = TEXT page+1;
; "<-n/m->" drawn when count > 1. The text surface is 90x94 px (h5x10, 7 lines of 12 px) and the
; drawer 0x08051914 does not stop at its bottom: a longer English text wrote past it and wrecked
; the screen. tools/fit.py puts 0x0C between pages; these two replacements count and return the
; 0x0C-separated parts, and the drawer loop (tools/effpager.py, site 0x08051AB2) ends a string
; at 0x0C as well as at NUL.
.gba
.thumb
.create OUTFILE, BASE

GETSCRIPT   equ 0x08039A00      ; (card, n) -> script n
NTEXT       equ 0x08057218      ; (script) -> TEXT count
GETTEXT     equ 0x080571EC      ; (script, k) -> TEXT k string

; count(card): sum over TEXT 1..n-1 of (1 + number of 0x0C)
count:
    push {r4-r7,lr}
    mov  r1,#0
    ldr  r3,=GETSCRIPT|1
    bl   callr3
    mov  r4,r0                  ; script
    ldr  r3,=NTEXT|1
    bl   callr3
    mov  r5,r0                  ; TEXT count
    mov  r6,#1                  ; k
    mov  r7,#0                  ; pages
@@text:
    cmp  r6,r5
    bge  @@done
    mov  r0,r4
    mov  r1,r6
    ldr  r3,=GETTEXT|1
    bl   callr3
    add  r7,#1
@@scan:
    ldrb r1,[r0]
    cmp  r1,#0
    beq  @@next
    add  r0,#1
    cmp  r1,#0x0C
    bne  @@scan
    add  r7,#1
    b    @@scan
@@next:
    add  r6,#1
    b    @@text
@@done:
    mov  r0,r7
    pop  {r4-r7}
    pop  {r1}
    bx   r1

; get(card, page): start of the page-th part (parts end at 0x0C or NUL)
get:
    push {r4-r7,lr}
    mov  r7,r1                  ; parts left to skip
    mov  r1,#0
    ldr  r3,=GETSCRIPT|1
    bl   callr3
    mov  r4,r0
    ldr  r3,=NTEXT|1
    bl   callr3
    mov  r5,r0
    mov  r6,#1
@@text:
    mov  r0,r4
    mov  r1,r6
    ldr  r3,=GETTEXT|1
    bl   callr3
    cmp  r6,r5
    bge  @@ret                  ; past the last TEXT: return the last one we have
@@part:
    cmp  r7,#0
    beq  @@ret
    mov  r2,r0
@@scan:
    ldrb r1,[r2]
    add  r2,#1
    cmp  r1,#0x0C
    beq  @@brk
    cmp  r1,#0
    bne  @@scan
    sub  r7,#1                  ; end of this TEXT: next TEXT
    add  r6,#1
    cmp  r6,r5
    blt  @@text
    b    @@ret
@@brk:
    sub  r7,#1
    mov  r0,r2
    b    @@part
@@ret:
    pop  {r4-r7}
    pop  {r1}
    bx   r1

callr3:
    bx   r3

.pool
.close
