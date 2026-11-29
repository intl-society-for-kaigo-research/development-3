.PHONY: all html pdf clean

all:
	python3 scripts/build.py all
	touch docs/.nojekyll

html:
	python3 scripts/build.py html
	touch docs/.nojekyll

pdf:
	python3 scripts/build.py pdf

clean:
	rm -rf docs