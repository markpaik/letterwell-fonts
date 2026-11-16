# Build the Letterwell fonts and check them.
#   make            build the fonts (Even static, the four variable families and
#                   their static Regular and Bold), the stylesheet, and the demo copies
#   make check      check the fixed rules in the static files and in the variable
#                   fonts at 400, 500, 600, 700, the GF Latin Core coverage, and
#                   the masters with fontTools' interpolation check
#   make images     redraw the README and documentation images
#   make gf-stage   stage the two Google Fonts families in build/gf/
PYTHON ?= python3
DESIGNSPACES = $(wildcard sources/masters/*.designspace)

.PHONY: all fonts css check images gf-stage clean

all: fonts css

fonts:
	$(PYTHON) sources/build.py

css:
	$(PYTHON) -I tools/companions.py --css-only

check:
	$(PYTHON) tools/check_rules.py
	$(PYTHON) tools/instances.py build/instances
	$(PYTHON) tools/check_rules.py build/instances
	for d in $(DESIGNSPACES); do $(PYTHON) -m fontTools.varLib.interpolatable $$d || exit 1; done

images:
	$(PYTHON) tools/readme_images.py

gf-stage:
	$(PYTHON) tools/gf_stage.py build/gf

clean:
	rm -rf build specimens
