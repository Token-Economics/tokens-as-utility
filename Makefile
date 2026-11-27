.PHONY: snapshot analyze paper all clean

PDF = tokens-as-utility.pdf
PY ?= python3

snapshot:
	$(PY) experiments/snapshot.py

analyze:
	$(PY) experiments/analyze.py

paper:
	@if command -v latexmk > /dev/null 2>&1; then \
		latexmk -pdf -interaction=nonstopmode paper.tex; \
	elif command -v pdflatex > /dev/null 2>&1; then \
		pdflatex -interaction=nonstopmode paper.tex; \
		bibtex paper; \
		pdflatex -interaction=nonstopmode paper.tex; \
		pdflatex -interaction=nonstopmode paper.tex; \
	else \
		echo "Neither latexmk nor pdflatex found."; \
		exit 1; \
	fi
	@test -f paper.pdf && cp -f paper.pdf $(PDF)

all: analyze paper

clean:
	rm -f paper.aux paper.bbl paper.blg paper.log paper.out paper.toc
	rm -f paper.fls paper.fdb_latexmk paper.synctex.gz
