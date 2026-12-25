.PHONY: build test release check

build:
	npm --prefix web ci --ignore-scripts --no-fund --no-audit
	npm --prefix web run build

test:
	npm --prefix web test
	python3 -m unittest discover -s tests -v
	desktop-file-validate packaging/desktop/*.desktop
	sh -n install.sh
	sh -n uninstall.sh

check:
	./install.sh --check

release: test
	python3 scripts/package.py
