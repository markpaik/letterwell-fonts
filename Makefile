# Build the Letterwell fonts and check them.
#   make            build the fonts (the eight variable families and their static
#                   Regular and Bold), the stylesheet, and the demo copies
#   make check      check the fixed rules in the static files and in the variable
#                   fonts at 400, 500, 600, 700, the GF Latin Core coverage, the
#                   shapes that letters share (tools/overlay_check.py), and the
#                   masters with fontTools' interpolation check
#   make images     redraw the README and documentation images
#   make gf-stage   stage the two Google Fonts families in build/gf/
#   make dist       fetch the full companion fonts, then write the manual-install
#                   ZIP in dist/ and, on a Mac, the macOS pkg. It packages the
#                   fonts already in fonts/ and does not rebuild them. The
#                   Windows installer is built by .github/workflows/release.yml.
PYTHON ?= python3
DESIGNSPACES = $(wildcard sources/masters/*.designspace)

.PHONY: all fonts css check images gf-stage companions dist-stage dist-zip dist-pkg dist clean

all: fonts css

fonts:
	$(PYTHON) sources/build.py

css:
	$(PYTHON) -I tools/companions.py --css-only

check:
	$(PYTHON) tools/check_rules.py
	$(PYTHON) tools/instances.py build/instances
	$(PYTHON) tools/check_rules.py build/instances
	$(PYTHON) tools/overlay_check.py
	for d in $(DESIGNSPACES); do $(PYTHON) -m fontTools.varLib.interpolatable $$d || exit 1; done

images:
	$(PYTHON) tools/readme_images.py

gf-stage:
	$(PYTHON) tools/gf_stage.py build/gf

companions:
	$(PYTHON) -I tools/fetch_companions.py build/companions

dist-stage: companions
	$(PYTHON) -I tools/dist.py stage build/companions

dist-zip: dist-stage
	$(PYTHON) -I tools/dist.py zip

dist-pkg: dist-stage
	PYTHON=$(PYTHON) sh installer/macos/build_pkg.sh

dist: dist-zip
	@if [ "$$(uname)" = Darwin ]; then $(MAKE) dist-pkg; else echo "skipping the macOS pkg (needs macOS)"; fi

clean:
	rm -rf build specimens
