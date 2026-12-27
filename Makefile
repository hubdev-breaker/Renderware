BLEND ?= assets/Casa.blend
SPP ?= 16
BLENDER = blender -b "$(BLEND)" --python-exit-code 1
.PHONY: all master web check references package
all:
	mkdir -p out
	$(BLENDER) -P export.py
	SPP=$(SPP) $(BLENDER) -P bake.py
	python3 transport.py
	python3 build.py
master:
	python3 scene.py
	python3 textures.py
	blender -b --python-exit-code 1 -P author.py
web:
	python3 build.py
check:
	node test.cjs
	python3 verify.py
references: check
	python3 framing.py
	$(BLENDER) -P baked_reference.py
	$(BLENDER) -P reference.py
	python3 compare.py
	python3 build.py
package:
	python3 package.py
