.PHONY: all check audit isolation contacts gallery portable
all:
	python3 restore.py
	python3 compile.py examples/aurea/scene.json build/Aurea.html --cached
	python3 compile.py examples/atrium/scene.json build/Casa.html --cached
	python3 -m distribution.web_package build/Aurea.html dist
	python3 -m distribution.web_package build/Casa.html dist

portable: all
	python3 -m distribution.web_package build/Aurea.html build/portable --portable
	python3 -m distribution.web_package build/Casa.html build/portable --portable
	python3 -m distribution.web_package build/Aurea.html build/viewer --no-inspector
	python3 -m distribution.web_package build/Casa.html build/viewer --no-inspector

audit:
	python3 tests/architecture.py
	python3 tests/contracts.py
	node tests/navigation.cjs examples/*/scene.json
	node tests/lighting.cjs
	node tests/headless.cjs
	node tests/visor.cjs
	node tests/gallery.cjs

isolation:
	python3 tests/isolation.py
	python3 tests/alternate.py
	python3 tests/rebake.py

check: portable
	$(MAKE) audit
	$(MAKE) isolation
	python3 tests/check.py build/Aurea.html build/Casa.html
	python3 tests/package.py build dist build/portable
	node tests/bundle.cjs
	node tests/bundle.cjs --faults
	PORTABLE=build/portable node tests/bundle.cjs
	VIEWER=build/viewer node tests/bundle.cjs
	node tests/hybrid.cjs
	python3 tests/all_profiles.py build/Aurea.html build/profiles-aurea.json
	python3 tests/all_profiles.py build/Casa.html build/profiles-casa.json
	python3 tests/finish_check.py
	node tests/compare.cjs

contacts:
	CONTACTS=docs/contacts.json blender -b examples/aurea/salon.blend --python-exit-code 1 -P examples/aurea/contacts.py

gallery: all
	python3 tests/visual.py
