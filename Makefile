.PHONY: all check audit isolation contacts gallery portable scenes publish
all: scenes
	$(MAKE) publish

scenes:
	python3 restore.py
	python3 compile.py examples/aurea/scene.json build/scenes/Aurea.rw --cached
	python3 compile.py examples/atrium/scene.json build/scenes/Casa.rw --cached

publish:
	python3 -m distribution.web_package build/scenes/Aurea.rw dist --manifest examples/aurea/scene.json
	python3 -m distribution.web_package build/scenes/Casa.rw dist --manifest examples/atrium/scene.json

portable: all
	$(MAKE) derivatives

.PHONY: derivatives
derivatives:
	python3 -m distribution.bundle build/scenes/Aurea.rw build/Aurea.html --manifest examples/aurea/scene.json
	python3 -m distribution.web_package build/scenes/Aurea.rw build/portable --manifest examples/aurea/scene.json --portable
	python3 -m distribution.web_package build/scenes/Aurea.rw build/viewer --manifest examples/aurea/scene.json --no-inspector
	python3 -m distribution.bundle build/scenes/Casa.rw build/Casa.html --manifest examples/atrium/scene.json
	python3 -m distribution.web_package build/scenes/Casa.rw build/portable --manifest examples/atrium/scene.json --portable
	python3 -m distribution.web_package build/scenes/Casa.rw build/viewer --manifest examples/atrium/scene.json --no-inspector

audit:
	python3 tests/architecture.py
	python3 tests/contracts.py
	node tests/navigation.cjs examples/*/scene.json
	node tests/lighting.cjs
	node tests/lifecycle.cjs
	node tests/headless.cjs
	node tests/instances.cjs
	node tests/visor.cjs
	node tests/gallery.cjs

isolation:
	python3 tests/isolation.py
	python3 tests/alternate.py
	python3 tests/rebake.py

check: portable
	python3 tests/resources.py
	python3 tests/variants.py
	python3 tests/reuse.py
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

gallery: portable
	python3 tests/visual.py

.PHONY: variants
variants:
	python3 -m tools.variants build/scenes/Casa.rw build/scenes/Casa-move.rw --rig examples/atrium/move.json --origin 29.5 -71.25 3 --yaw 62
	python3 -m tools.variants build/scenes/Aurea.rw build/scenes/Aurea-move.rw --rig examples/aurea/move.json --origin 29.5 -71.25 3 --yaw 62
	python3 -m distribution.web_package build/scenes/Casa-move.rw dist
	python3 -m distribution.web_package build/scenes/Aurea-move.rw dist
