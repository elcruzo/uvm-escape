# uvm-escape: entry points. Every target below is exercised; see AGENTS.md section 5.
#
#   make help        list the targets
#   make setup       fetch the pinned OpenTitan sources, create .venv, render the PWM RTL
#   make rtl-trace   simulate the real pwm_core under Verilator and print a trace
#                    [VARIANT=master|eg] [N_CYCLES=120] [CNTR_EN_AT=8] [EN_WR_AT=12]
#                    [CFG="dc_resn=3 dc_a=0x8000"] [OUT=build/examples/<variant>_trace.txt]
#   make lint        verilator --lint-only -Wall -Wno-fatal on rtl_harness/ [VARIANT=master|eg]
#   make clean       remove the outputs of rtl-trace and Python caches
#
# `make clean` leaves build/ipgen, build/rtl_* and third_party/ in place: other tools in this
# repository read them. To start from nothing: rm -rf build third_party .venv && make setup

PYTHON     ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
VARIANT    ?= master
N_CYCLES   ?= 120
CNTR_EN_AT ?= 8
EN_WR_AT ?= 12
CFG        ?= dc_resn=3 dc_a=0x8000
OUT        ?= build/examples/$(VARIANT)_trace.txt

OT_PRIM    := third_party/opentitan/hw/ip/prim/rtl
RTL_master := build/ipgen/pwm/rtl
RTL_eg     := artifacts/opentitan_pwm/earlgrey_1.0.0/rtl
RTL_DIR    := $(RTL_$(VARIANT))

.PHONY: help setup rtl-trace lint clean

help:
	@sed -n '2,13p' Makefile | sed 's/^# \{0,1\}//'

setup:
	bash scripts/setup.sh

rtl-trace:
	@test -n "$(RTL_DIR)" || (echo "VARIANT must be master or eg" && false)
	@test -d $(OT_PRIM) || (echo "third_party/ is missing: run 'make setup' first" && false)
	@mkdir -p $(dir $(OUT))
	$(PYTHON) rtl_harness/run_rtl.py --out $(OUT) --variant $(VARIANT) --n-cycles $(N_CYCLES) \
	  --cntr-en-at $(CNTR_EN_AT) --en-wr-at $(EN_WR_AT) $(CFG)
	@echo "trace written to $(OUT)"

lint:
	@test -n "$(RTL_DIR)" || (echo "VARIANT must be master or eg" && false)
	@test -d $(OT_PRIM) || (echo "third_party/ is missing: run 'make setup' first" && false)
	verilator --lint-only -Wall -Wno-fatal --timing --top-module trace_tb -I$(OT_PRIM) \
	  rtl_harness/lint_waivers.vlt \
	  $(RTL_DIR)/pwm_reg_pkg.sv $(RTL_DIR)/pwm_chan.sv $(RTL_DIR)/pwm_core.sv \
	  rtl_harness/pwm_rtl_wrap.sv rtl_harness/trace_tb.sv

clean:
	rm -rf build/examples obj_dir tools/__pycache__ rtl_harness/__pycache__

.PHONY: demo
demo:
	bash scripts/demo.sh
