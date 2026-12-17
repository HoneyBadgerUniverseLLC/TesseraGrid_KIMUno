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
