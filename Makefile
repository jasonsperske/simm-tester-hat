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
	python3 tools/generate72.py
	python3 tools/generate_hardware.py

build:
	mkdir -p build

erc: | build
	$(KICAD) sch erc --exit-code-violations -o build/erc.rpt $(SHEET)

drc: | build
	$(KICAD) pcb drc --schematic-parity --exit-code-violations -o build/drc.rpt $(BOARD)

render: | build
	$(KICAD) sch export pdf -o build/interface.pdf $(SHEET)
	$(KICAD) pcb export pdf --mode-multipage --layers F.Fab,F.Cu,In1.Cu,In2.Cu,B.Cu,B.Fab --common-layers Edge.Cuts --crossout-DNP-footprints-on-fab-layers -o build/layers/ $(BOARD)

.PHONY: controller synth
simulate: controller board-sim
controller: | build
	iverilog -g2012 -s controller_tb -o build/controller hardware/rtl/dram_controller.v tests/controller_tb.sv
	vvp build/controller

synth: board-synth | build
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

BOARD_RTL = hardware/rtl/board.v hardware/rtl/dram_controller.v hardware/rtl/pattern.v
.PHONY: board-sim board-synth firmware
board-sim: | build
	iverilog -g2012 -s board_tb -o build/board_tb $(BOARD_RTL) tests/board_tb.sv
	vvp build/board_tb
	python3 check_host.py

board-synth: | build
	yosys -ql build/board-synth.log -p 'read_verilog $(BOARD_RTL); synth_ecp5 -top board -json build/board.json; check -assert'

firmware: board-synth
	nextpnr-ecp5 --25k --package CABGA256 --speed 6 --freq 25 --lpf hardware/constraints/board.lpf --json build/board.json --textcfg build/board.config --write build/routed.json --report build/timing.json --log build/nextpnr.log
	python3 tools/check_routed.py
	ecppack $(ECPPACK_FLAGS) build/board.config build/board.bit

# Rebuild in isolation so manual layout changes are never overwritten.
.PHONY: pcb-candidate
pcb-candidate: netlist
	cp hardware/fp-lib-table build/
	ln -sfn ../hardware/Tester.pretty build/Tester.pretty
	KICAD_FOOTPRINT_DIR="$(KICAD_FOOTPRINT_DIR)" python3 tools/layout.py
	$(CXX) -O3 -std=c++17 tools/route.cpp -o build/route
	build/route
	python3 -X faulthandler tools/copper.py
	$(KICAD) pcb drc --exit-code-violations -o build/candidate.rpt build/copper.kicad_pcb

.PHONY: previews
previews: | build
	python3 tools/preview.py
	$(KICAD) pcb render --width 1800 --height 1160 --quality high --perspective --rotate 324,0,337 --zoom 0.79 --background opaque -o hardware/angled.png build/preview.kicad_pcb
	$(KICAD) pcb render --width 1500 --height 1160 --quality high --zoom 0.98 --background opaque -o hardware/board.png build/preview.kicad_pcb
	$(KICAD) pcb render --width 1500 --height 1160 --quality high --side bottom --rotate 338,0,12 --zoom 0.85 --background opaque -o hardware/underside.png build/preview.kicad_pcb

.PHONY: board-review plane-drop
board-review: drc
	python3 tools/review_board.py

plane-drop: | build
	python3 tools/plane_drop.py > build/plane-drop.csv
	cat build/plane-drop.csv

.PHONY: site
site:
	python3 tools/site.py
	node tests/site.test.cjs

RTL72 = hardware/rtl/dram_controller.v hardware/rtl/simm72.v
.PHONY: sim72 synth72
simulate: sim72
synth: synth72
sim72: | build
	iverilog -g2012 -s simm72_tb -o build/simm72 $(RTL72) tests/simm72_tb.sv
	vvp build/simm72
synth72: | build
	yosys -ql build/synth72.log -p 'read_verilog $(RTL72); synth_ecp5 -top simm72 -json build/simm72.json; check -assert'

.PHONY: check72
validate: check72
check72: | build
	$(KICAD) sch erc --exit-code-violations -o build/erc72.txt hardware/72/simm-tester.kicad_sch
	$(KICAD) sch export netlist --format kicadxml -o build/interface72.xml hardware/72/simm-tester.kicad_sch
	python3 tools/check_pads.py build/interface72.xml "$(KICAD_FOOTPRINT_DIR)"
	python3 tools/check72.py

.PHONY: previews72
previews72: check72
	python3 tools/preview72.py
	$(KICAD) pcb render --width 1600 --height 1200 --quality high --zoom 1.06 --background opaque -o hardware/72/board.png build/preview72.kicad_pcb
	$(KICAD) pcb render --width 1800 --height 1200 --quality high --perspective --rotate 324,0,342 --zoom 0.75 --background opaque -o hardware/72/angled.png build/preview72.kicad_pcb
	$(KICAD) pcb render --width 1500 --height 1100 --quality high --side bottom --rotate 338,0,12 --zoom 0.9 --background opaque -o hardware/72/underside.png build/preview72.kicad_pcb

BOARD72 = hardware/72/simm-tester.kicad_pcb
.PHONY: drc72 pcb-candidate72 layers72
validate: drc72
drc72: | build
	$(KICAD) pcb drc --schematic-parity --exit-code-violations -o build/drc72.rpt $(BOARD72)

# Always regenerate separately so that edits in the working board survive.
pcb-candidate72: check72
	KICAD_FOOTPRINT_DIR="$(KICAD_FOOTPRINT_DIR)" python3 tools/layout72.py
	python3 tools/pads72.py
	$(CXX) -O3 -std=c++17 -DSIMM72 tools/route.cpp -o build/route72
	build/route72
	python3 tools/copper72.py
	$(KICAD) pcb drc --schematic-parity --exit-code-violations -o build/candidate72.rpt build/candidate72/simm-tester.kicad_pcb

layers72: | build
	$(KICAD) pcb export pdf --mode-multipage --layers F.Fab,F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,B.Fab --common-layers Edge.Cuts -o build/layers72/ $(BOARD72)
	cp build/layers72/simm-tester.pdf hardware/72/layers.pdf

.PHONY: review72
review72: drc72
	python3 tools/review72.py
	diff -u hardware/72/critical.csv build/critical72.csv
