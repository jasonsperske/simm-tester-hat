KICAD ?= $(shell command -v kicad-cli || command -v kicad.kicad-cli || echo kicad-cli)
BOARD = hardware/simm-tester.kicad_pcb
SHEET = hardware/simm-tester.kicad_sch

.PHONY: test simulate validate drawings erc drc render
test:
	python3 -m unittest -v
	python3 software/tester.py --simulate-kib 256 --parity

simulate:
	python3 check_rtl.py

validate: test simulate synth pads erc drc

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
	$(KICAD) pcb export pdf --layers Edge.Cuts,Dwgs.User,F.Cu,F.Silkscreen -o build/board.pdf $(BOARD)

.PHONY: controller synth
simulate: controller
controller: | build
	iverilog -g2012 -s controller_tb -o build/controller hardware/rtl/dram_controller.v tests/controller_tb.sv
	vvp build/controller

synth: | build
	yosys -ql build/synth.log -p 'read_verilog hardware/rtl/dram_controller.v; synth_ecp5 -top dram_controller -json build/controller.json; check -assert'

.PHONY: hardware-check netlist
test: hardware-check
hardware-check:
	python3 tools/check_hardware.py

netlist: | build
	$(KICAD) sch export netlist --format kicadxml -o build/interface.xml $(SHEET)
	python3 tools/check_hardware.py --xml build/interface.xml

KICAD_FOOTPRINT_DIR ?= $(firstword $(wildcard /usr/share/kicad/footprints /snap/kicad/current/usr/share/kicad/footprints))
.PHONY: pads schematic-pdf
pads: netlist
	python3 tools/check_pads.py build/interface.xml "$(KICAD_FOOTPRINT_DIR)"

schematic-pdf:
	$(KICAD) sch export pdf --exclude-pdf-property-popups -o hardware/schematic.pdf $(SHEET)
