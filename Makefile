BLEND ?= assets/Casa.blend
SPP ?= 14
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
	$(BLENDER) -P baked_reference.py
	$(BLENDER) -P reference.py
	python3 compare.py
package:
	python3 package.py
