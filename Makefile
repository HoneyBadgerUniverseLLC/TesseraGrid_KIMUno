AS = 64tass
PYTHON = .venv/bin/python
.PHONY: all test clean
all: build/tessera-kim.bin build/tessera-kim.ptp
build/tessera-kim.bin: src/tessera.asm
	mkdir -p build
	$(AS) --nostart --labels=build/tessera-kim.labels --list=build/tessera-kim.lst -o $@ $<
build/tessera-kim.ptp: build/tessera-kim.bin tools/paper_tape.py
	$(PYTHON) tools/paper_tape.py $< $@
test: all
	$(PYTHON) tests/test_6502.py
clean:
	rm -f build/tessera-kim.{bin,ptp,labels,lst}

.PHONY: manual test-rom
manual: build/TesseraGrid-KIMUno-Manual-Entry.txt
build/tessera-keypad.bin: src/tessera.asm
	mkdir -p build
	$(AS) --nostart --labels=build/tessera-keypad.labels --list=build/tessera-keypad.lst -D KEYPAD_ONLY=1 -o $@ $<
build/TesseraGrid-KIMUno-Manual-Entry.txt: build/tessera-keypad.bin tools/manual_sheet.py
	$(PYTHON) tools/manual_sheet.py
test-rom: all manual
	$(PYTHON) tests/test_monitor_rom.py
	$(PYTHON) tests/test_keypad_variant.py
