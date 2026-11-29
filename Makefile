.PHONY: all html pdf clean

all:
	python3 scripts/build.py all

html:
	python3 scripts/build.py html

pdf:
	python3 scripts/build.py pdf

clean:
	rm -rf docs