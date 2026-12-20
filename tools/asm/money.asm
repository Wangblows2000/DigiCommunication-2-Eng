; Money in English (tools/money.py assembles this with armips; docs/re/engine.md "Numbers").
; The game prints money in 万 (10,000 yen) units: "%d万", "%2d億%04d万", "%d万円稼げ！".
; English shows the full amount with commas ("3,000,000"), so these helpers replace the
; formatting code at each site (money.py patches the entries / call sites).
.gba
.thumb
.create OUTFILE, BASE

SPRINTF     equ 0x0807A71D
; s_goal_once / s_goal_times: English formats written by money.py (passed with -equ)

    .word yen10k+1              ; yen10k(dst, v_10k, suffix): v*10000 with commas + suffix
    .word fmt10k+1              ; replaces 0x0800B3FC(dst, v_10k): v clamped to 999,999
    .word goal_once+1           ; replaces 0x08090500(obj, dst)
    .word goal_times+1          ; replaces 0x080900F4 / 0x080902F8(obj, dst)

; ---- 0x0800B3FC(dst, v): original clamps v to 999,999 and prints 万/億; no suffix
fmt10k:
    ldr  r2,=999999
    cmp  r1,r2
    ble  @@ok
    mov  r1,r2
@@ok:
    mov  r2,#0
    ; fall through
; ---- yen10k(dst, v, suffix): v <= 0 -> "" (as the profile card did); suffix may be 0
yen10k:
    push {r4-r6,lr}
    sub  sp,#20
    mov  r4,r0
    mov  r6,r2
    cmp  r1,#0
    bgt  @@pos
    mov  r0,#0
    strb r0,[r4]
    b    @@ret
@@pos:
    mov  r0,r1
    mov  r1,sp
    bl   digits                 ; r1 = end
    mov  r0,#0x30
    strb r0,[r1]
    strb r0,[r1,#1]
    strb r0,[r1,#2]
    strb r0,[r1,#3]
    mov  r0,#0
    strb r0,[r1,#4]
    mov  r0,sp
    mov  r1,r4
    bl   group                  ; r1 = end of dst
    cmp  r6,#0
    beq  @@ret
@@suf:
    ldrb r0,[r6]
    strb r0,[r1]
    add  r1,#1
    add  r6,#1
    cmp  r0,#0
    bne  @@suf
@@ret:
    add  sp,#20
    pop  {r4-r6}
    pop  {r0}
    bx   r0

; ---- mission goal texts: value [obj+0x14] in yen, count [obj+0x18]
goal_once:
    ldr  r2,=s_goal_once
    b    goal
goal_times:
    ldr  r2,=s_goal_times
goal:
    push {r4-r6,lr}
    sub  sp,#32
    mov  r4,r0
    mov  r5,r1
    mov  r6,r2
    ldr  r0,[r4,#0x14]
    cmp  r0,#0
    bge  @@nonneg
    mov  r0,#0
@@nonneg:
    mov  r1,sp
    bl   digits                 ; sp+0..: plain digits
    mov  r0,#0
    strb r0,[r1]
    mov  r0,sp
    add  r1,sp,#16
    bl   group                  ; sp+16..: grouped
    mov  r0,r5
    mov  r1,r6
    add  r2,sp,#16
    ldr  r3,[r4,#0x18]
    ldr  r4,=SPRINTF
    bl   callr4
    add  sp,#32
    pop  {r4-r6}
    pop  {r0}
    bx   r0

; r0 = value >= 0, r1 = buffer -> plain decimal digits, r1 = end (no NUL). Keeps r4-r7.
digits:
    push {r4-r6,lr}
    ldr  r4,=pow10
    mov  r5,#0
    mov  r6,#10
@@d:
    ldr  r2,[r4]
    mov  r3,#0x30
@@s:
    cmp  r0,r2
    blo  @@sd
    sub  r0,r0,r2
    add  r3,#1
    b    @@s
@@sd:
    cmp  r6,#1
    beq  @@e
    cmp  r5,#0
    bne  @@e
    cmp  r3,#0x30
    beq  @@n
@@e:
    strb r3,[r1]
    add  r1,#1
    mov  r5,#1
@@n:
    add  r4,#4
    sub  r6,#1
    bne  @@d
    pop  {r4-r6}
    pop  {r0}
    bx   r0

; r0 = NUL-terminated digit string, r1 = dst -> grouped with commas, NUL; r1 = end (at NUL)
group:
    push {r4-r5,lr}
    mov  r2,r0
@@len:
    ldrb r3,[r2]
    cmp  r3,#0
    beq  @@got
    add  r2,#1
    b    @@len
@@got:
    sub  r4,r2,r0               ; digits left
@@g:
    ldrb r3,[r0]
    cmp  r3,#0
    beq  @@end
    strb r3,[r1]
    add  r1,#1
    add  r0,#1
    sub  r4,#1
    beq  @@g
    mov  r5,r4
@@m3:
    cmp  r5,#3
    blt  @@m3d
    sub  r5,#3
    b    @@m3
@@m3d:
    cmp  r5,#0
    bne  @@g
    mov  r3,#0x2C
    strb r3,[r1]
    add  r1,#1
    b    @@g
@@end:
    mov  r3,#0
    strb r3,[r1]
    pop  {r4-r5}
    pop  {r0}
    bx   r0

callr4:
    bx   r4

.align 4
pow10:
    .word 1000000000, 100000000, 10000000, 1000000, 100000, 10000, 1000, 100, 10, 1
.pool
.close
