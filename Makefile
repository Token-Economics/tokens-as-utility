.PHONY: snapshot analyze paper arxiv all clean

PDF = tokens-as-utility.pdf
PY ?= python3
export PATH := $(HOME)/.local/bin:$(PATH)

snapshot:
	$(PY) experiments/snapshot.py

analyze:
	$(PY) experiments/analyze.py

paper:
	@if command -v tectonic > /dev/null 2>&1; then \
		tectonic --keep-intermediates --keep-logs paper.tex; \
	elif command -v latexmk > /dev/null 2>&1; then \
		latexmk -pdf -interaction=nonstopmode paper.tex; \
	elif command -v pdflatex > /dev/null 2>&1; then \
		pdflatex -interaction=nonstopmode paper.tex; \
		bibtex paper; \
		pdflatex -interaction=nonstopmode paper.tex; \
		pdflatex -interaction=nonstopmode paper.tex; \
	else \
		echo "Neither tectonic, latexmk, nor pdflatex found."; \
		exit 1; \
	fi
	@test -f paper.pdf && cp -f paper.pdf $(PDF)

# Flat TeX source zip for arXiv. Always named arxiv.zip at repo root.
arxiv: paper
	@mkdir -p dist/arxiv-src/generated
	@rm -f arxiv.zip dist/arxiv.zip
	@test -f paper.bbl || { echo "paper.bbl missing; arXiv needs the compiled bibliography."; exit 1; }
	@cp paper.tex paper.bbl references.bib acmart.cls ACM-Reference-Format.bst dist/arxiv-src/
	@cp generated/stats.tex generated/table_*.tex dist/arxiv-src/generated/
	@printf '%s\n' \
	  '{' \
	  '  "process": { "compiler": "pdflatex" },' \
	  '  "sources": [' \
	  '    { "filename": "paper.tex", "usage": "toplevel" }' \
	  '  ]' \
	  '}' \
	  > dist/arxiv-src/00README.json
	@printf '%s\n' \
	  'arXiv source bundle for:' \
	  '  Tokens as a Utility: Price Dispersion, Metering, and' \
	  '  Where the Kilowatt-Hour Analogy Breaks' \
	  '' \
	  'Primary category: econ.GN. Cross-list: cs.CY, econ.EM.' \
	  'Primary file: paper.tex (pdflatex; see 00README.json)' \
	  'Bibliography: paper.bbl (required; the name must match paper.tex)' \
	  'Also included: references.bib, acmart.cls, ACM-Reference-Format.bst,' \
	  'generated/stats.tex, generated/table_*.tex.' \
	  '' \
	  'Document class: acmart manuscript, nonacm. This upload is a' \
	  'preprint. It is not a conference submission.' \
	  'Upload the full zip. Stripping paper.bbl yields undefined citations.' \
	  > dist/arxiv-src/00README.txt
	@cd dist/arxiv-src && zip -9 -r ../../arxiv.zip \
	  paper.tex paper.bbl references.bib acmart.cls ACM-Reference-Format.bst \
	  generated 00README.json 00README.txt
	@unzip -l arxiv.zip
	@ls -lh arxiv.zip $(PDF)

all: analyze paper arxiv

clean:
	rm -f paper.aux paper.bbl paper.blg paper.log paper.out paper.toc
	rm -f paper.fls paper.fdb_latexmk paper.synctex.gz
	rm -rf dist/arxiv-src
