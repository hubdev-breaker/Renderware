.PHONY: all check
all:
	python3 restore.py
	python3 compile.py examples/aurea/scene.json dist/Aurea.html --cached
	python3 compile.py examples/atrium/scene.json dist/Casa.html --cached
check: all
	python3 tests/isolation.py
	python3 tests/check.py dist/Aurea.html dist/Casa.html
	node tests/navigation.cjs examples/*/scene.json
	python3 tests/all_profiles.py dist/Aurea.html docs/profiles.json
