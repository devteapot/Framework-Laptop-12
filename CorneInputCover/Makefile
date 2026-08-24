PYTHON ?= python3

.PHONY: all check clean

all:
	$(PYTHON) mechanical/generate_design.py

check: all
	$(PYTHON) scripts/validate.py

clean:
	rm -f mechanical/fw12_corne42_layout.csv \
		mechanical/fw12_corne42_layout.svg \
		mechanical/fw12_corne42_carrier_concept.dxf \
		mechanical/fw12_corne42_carrier_concept.step \
		mechanical/fw12_corne42_carrier_concept.stl \
		electrical/fw12_corne42_flex_concept.svg \
		electrical/fw12_corne42_matrix.csv \
		zmk/fw12_corne42-layouts.dtsi

