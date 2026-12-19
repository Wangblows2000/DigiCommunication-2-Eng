; Latin name entry (tools/nameentry.py assembles this with armips and writes it at NAME_HOOK).
; The grid (0x15BEDC) holds full-width SJIS codes so its own 8x8 font can draw them; these two
; handlers replace the game's "add character" (0x080500C4) and "delete character" (0x08050118)
; so full-width Latin, digits and ASCII punctuation are stored as ONE half-width byte (drawn by
; the 6x12 VWF font in dialogue and on the profile card), other codes as two SJIS bytes.
.gba
.thumb
.create OUTFILE, BASE

STRLEN      equ 0x0807A84D
CURSOR_CHAR equ 0x0804FCFD
RENDER_NAME equ 0x08071311
PLAY_SFX    equ 0x08056475
LATIN_MAX   equ 10            ; at most 10 bytes when adding a 1-byte character

; ---- add the character under the cursor: r0 = name-entry object
input:
    push {r4-r7,lr}
    mov  r5,r0
    ldr  r0,[r5,#0x3c]
    ldr  r3,=STRLEN
    bl   callr3
    mov  r4,r0                ; r4 = current length in bytes
    mov  r0,r5
    add  r0,#0x40
    mov  r1,#0
    ldrsh r6,[r0,r1]
    lsl  r6,r6,#1             ; r6 = max bytes (16)
    cmp  r4,r6
    bge  @@done
    mov  r0,r5
    ldr  r3,=CURSOR_CHAR
    bl   callr3               ; r0 = SJIS code of the cell
    bl   convert
    ldr  r1,[r5,#0x3c]
    add  r1,r1,r4
    lsr  r2,r0,#8
    beq  @@single
    add  r3,r4,#1
    cmp  r3,r6
    bge  @@done               ; no room for a 2-byte character
    strb r2,[r1]
    strb r0,[r1,#1]
    mov  r2,#0
    strb r2,[r1,#2]
    b    @@drawn
@@single:
    cmp  r4,#LATIN_MAX
    bge  @@done
    strb r0,[r1]
    mov  r2,#0
    strb r2,[r1,#1]
@@drawn:
    mov  r0,r5
    add  r0,#0x80
    ldr  r0,[r0]
    ldr  r1,[r5,#0x3c]
    ldr  r3,=RENDER_NAME
    bl   callr3
    mov  r0,#2
    ldr  r3,=PLAY_SFX
    bl   callr3
@@done:
    pop  {r4-r7}
    pop  {r0}
    bx   r0

; ---- delete the last character (1 or 2 bytes): r0 = name-entry object
back:
    push {r4-r6,lr}
    mov  r5,r0
    ldr  r0,[r5,#0x3c]
    ldr  r3,=STRLEN
    bl   callr3
    cmp  r0,#0
    ble  @@out
    mov  r4,r0
    ldr  r1,[r5,#0x3c]
    mov  r2,#0
    mov  r6,#0
@@scan:
    cmp  r2,r4
    bge  @@cut
    mov  r6,r2                ; r6 = start of the current character
    ldrb r3,[r1,r2]
    add  r2,#1
    cmp  r3,#0x80
    blo  @@scan
    cmp  r3,#0xA0
    blo  @@dbl
    cmp  r3,#0xE0
    blo  @@scan               ; half-width kana: 1 byte
@@dbl:
    add  r2,#1
    b    @@scan
@@cut:
    mov  r3,#0
    strb r3,[r1,r6]
    mov  r0,r5
    add  r0,#0x80
    ldr  r0,[r0]
    ldr  r1,[r5,#0x3c]
    ldr  r3,=RENDER_NAME
    bl   callr3
    mov  r0,#5
    ldr  r3,=PLAY_SFX
    bl   callr3
@@out:
    pop  {r4-r6}
    pop  {r0}
    bx   r0

; ---- full-width -> half-width: r0 in/out
convert:
    ldr  r1,=0x824F
    sub  r2,r0,r1
    cmp  r2,#0x2A             ; 0x824F..0x8279: digits and A-Z
    bhi  @@low
    ldr  r1,=0x821F
    sub  r0,r0,r1
    bx   lr
@@low:
    ldr  r1,=0x8281
    sub  r2,r0,r1
    cmp  r2,#0x19             ; 0x8281..0x829A: a-z
    bhi  @@tab
    ldr  r1,=0x8220
    sub  r0,r0,r1
    bx   lr
@@tab:
    ldr  r1,=table
@@loop:
    ldrh r2,[r1]
    cmp  r2,#0
    beq  @@ret
    cmp  r2,r0
    beq  @@hit
    add  r1,#4
    b    @@loop
@@hit:
    ldrh r0,[r1,#2]
@@ret:
    bx   lr

callr3:
    bx   r3

.pool
.align 4
table:
    .halfword 0x8140, 0x20    ; space
    .halfword 0x8149, 0x21    ; !
    .halfword 0x8168, 0x22    ; "
    .halfword 0x8194, 0x23    ; #
    .halfword 0x8195, 0x26    ; &
    .halfword 0x8166, 0x27    ; '
    .halfword 0x8169, 0x28    ; (
    .halfword 0x816A, 0x29    ; )
    .halfword 0x8196, 0x2A    ; *
    .halfword 0x817B, 0x2B    ; +
    .halfword 0x8143, 0x2C    ; ,
    .halfword 0x817C, 0x2D    ; -
    .halfword 0x8144, 0x2E    ; .
    .halfword 0x815E, 0x2F    ; /
    .halfword 0x8146, 0x3A    ; :
    .halfword 0x8147, 0x3B    ; ;
    .halfword 0x8181, 0x3D    ; =
    .halfword 0x8148, 0x3F    ; ?
    .halfword 0x8197, 0x40    ; @
    .halfword 0x8151, 0x5F    ; _
    .halfword 0x8160, 0x7E    ; ~
    .halfword 0, 0
.close
