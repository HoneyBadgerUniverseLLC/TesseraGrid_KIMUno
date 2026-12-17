; TesseraGrid KIM Uno / KIM-1, NMOS 6502, MIT.
; 8 x 8 toroidal B3/S23 and B36/S23.
; All program bytes at $0200-$03FF; two byte-per-cell boards in safe zero page.
.cpu "6502"
.weak
KEYPAD_ONLY = 0
.endweak
board    = $20
nextbuf  = $60
gen      = $a0
row      = $a1
rule     = $a2       ; 0 Conway, $80 HighLife
base     = $a3
col      = $a4
left     = $a5
right    = $a6
up       = $a7
down     = $a8
count    = $a9
scanbase = $aa
key      = $ab
seedpos  = $ac
F9       = $f9
FA       = $fa
FB       = $fb
SCANDS   = $1f1f
GETKEY   = $1f6a
GETCH    = $1e5a
OUTCH    = $1ea0
PRTBYT   = $1e3b
    * = $0200
    .if !KEYPAD_ONLY
    jmp keypad_entry
    jmp serial_entry   ; $0203, with KIM monitor in serial mode
    .endif
keypad_entry:
    cld
    jsr init
keypad_loop:
    jsr make_display
keypad_poll:
    jsr SCANDS
    jsr GETKEY
    cmp #$10
    bcs keypad_poll
    sta key
keypad_release:
    jsr SCANDS
    jsr GETKEY
    cmp #$10
    bcc keypad_release
    lda key
    jsr command
    jmp keypad_loop

    .if !KEYPAD_ONLY
serial_entry:
    cld
    jsr init
serial_loop:
    jsr print_board
serial_input:
    jsr GETCH
    and #$7f
    cmp #'0'
    bcc serial_input
    cmp #'9'+1
    bcc digit
    and #$df
    cmp #'A'
    bcc serial_input
    cmp #'F'+1
    bcs serial_input
    sec
    sbc #'A'-10
    bne serial_cmd
digit:
    sec
    sbc #'0'
serial_cmd:
    jsr command
    jmp serial_loop

    .endif

init:
    lda #0
    sta rule
    sta row
    ldx #0
    jmp load_pattern

; A = keypad code 0..15, also serial commands.
command:
    cmp #8
    bcc toggle
    beq step
    cmp #9
    beq nextrow
    cmp #10
    beq prevrow
    cmp #11
    beq glider
    cmp #12
    beq blinker
    cmp #13
    beq block
    cmp #14
    beq clear
    lda rule
    eor #$80
    sta rule
    rts
toggle:
    sta col
    lda row
    asl a
    asl a
    asl a
    ora col
    tax
    lda board,x
    eor #1
    sta board,x
    rts
nextrow:
    lda row
    clc
    adc #1
    bne saverow
prevrow:
    lda row
    sec
    sbc #1
saverow:
    and #7
    sta row
    rts
glider:
    ldx #0
    beq load_pattern
blinker:
    ldx #6
    bne load_pattern
block:
    ldx #10
load_pattern:
    stx seedpos
    jsr clear
    ldx seedpos
seedloop:
    lda patterns,x
    bmi done
    tay
    lda #1
    sta board,y
    inx
    bne seedloop
done:
    rts
clear:
    lda #0
    sta gen
    ldx #63
clearloop:
    sta board,x
    sta nextbuf,x
    dex
    bpl clearloop
    rts
patterns:
    .byte 10,19,25,26,27,$ff ; glider
    .byte 26,27,28,$ff       ; blinker
    .byte 27,28,35,36,$ff    ; block

; All 64 cells read the unchanged current board. Count 3 rows of 3
; (including self), subtract self, then apply the selected rule.
step:
    ldx #0
cell:
    txa
    and #7
    sta col
    clc
    adc #7
    and #7
    sta left
    lda col
    clc
    adc #1
    and #7
    sta right
    txa
    and #$38
    sta base
    sec
    sbc #8
    and #$3f
    sta up
    lda base
    clc
    adc #8
    and #$3f
    sta down
    lda #0
    sta count
    lda up
    jsr countrow
    lda base
    jsr countrow
    lda down
    jsr countrow
    lda count
    sec
    sbc board,x
    cmp #3
    beq alive
    cmp #2
    beq unchanged
    cmp #6
    bne dead
    bit rule
    bpl dead
    lda board,x
    bne dead
alive:
    lda #1
    bne storecell
unchanged:
    lda board,x
    jmp storecell
dead:
    lda #0
storecell:
    sta nextbuf,x
    inx
    cpx #64
    bne cell
    ldx #63
copyloop:
    lda nextbuf,x
    sta board,x
    dex
    bpl copyloop
    inc gen
    rts
countrow:
    sta scanbase
    ora left
    tay
    lda board,y
    clc
    adc count
    sta count
    lda scanbase
    ora col
    tay
    lda board,y
    clc
    adc count
    sta count
    lda scanbase
    ora right
    tay
    lda board,y
    clc
    adc count
    sta count
    rts

; Six hex digits GG RR MM: generation, selected row + rule flag, mask.
; Bit 7 is leftmost cell (column 0); bit 0 rightmost (column 7).
make_display:
    lda gen
    sta FB
    lda row
    ora rule
    sta FA
    lda row
    asl a
    asl a
    asl a
    tax
    ldy #8
    lda #0
    sta F9
maskloop:
    lda board,x
    lsr a
    rol F9
    inx
    dey
    bne maskloop
    rts

; Serial: generation/rule/selected row header, then the entire 8x8 board.
; Monitor OUTCH preserves X on original KIM-1. Save it anyway for clones.
    .if !KEYPAD_ONLY
print_board:
    jsr newline
    lda gen
    jsr PRTBYT
    lda #' '
    jsr OUTCH
    lda row
    ora rule
    jsr PRTBYT
    jsr newline
    ldx #0
printcell:
    lda board,x
    beq dot
    lda #'#'
    bne emit
dot:
    lda #'.'
emit:
    jsr out_preserve_x
    inx
    txa
    and #7
    bne printcell
    jsr newline_x
    cpx #64
    bne printcell
    rts
newline_x:
    txa
    pha
    jsr newline
    pla
    tax
    rts
newline:
    lda #13
    jsr OUTCH
    lda #10
    jmp OUTCH
out_preserve_x:
    tay
    txa
    pha
    tya
    jsr OUTCH
    pla
    tax
    rts
    .endif
program_end:
.cerror program_end > $0400, "program exceeds 1 KiB KIM main RAM"
