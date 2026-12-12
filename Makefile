KICAD ?= $(shell command -v kicad-cli || command -v kicad.kicad-cli || echo kicad-cli)
BOARD = hardware/simm-tester.kicad_pcb
SHEET = hardware/simm-tester.kicad_sch

.PHONY: test simulate validate drawings erc drc render
test:
	python3 -m unittest -v
	python3 software/tester.py --simulate-kib 256 --parity

simulate:
	python3 check_rtl.py

validate: test simulate erc drc

drawings:
	python3 tools/generate_hardware.py

build:
	mkdir -p build

erc: | build
	$(KICAD) sch erc --exit-code-violations -o build/erc.rpt $(SHEET)

drc: | build
	$(KICAD) pcb drc --exit-code-violations -o build/drc.rpt $(BOARD)

render: | build
	$(KICAD) sch export pdf -o build/interface.pdf $(SHEET)
	$(KICAD) pcb export pdf --layers Edge.Cuts,Dwgs.User -o build/board.pdf $(BOARD)
