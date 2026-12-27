BLEND ?= assets/Casa.blend
SPP ?= 24
BLENDER = blender -b "$(BLEND)" --python-exit-code 1
.PHONY: all master web check references package lighting release
all: lighting
	python3 build.py
out/%.so: %.cpp
	mkdir -p out
	$(CXX) -O3 -std=c++17 -fopenmp -shared -fPIC $< -o $@
lighting: out/radiance.so out/sunlight.so
	$(BLENDER) -P export.py -P extract.py
	SPP=$(SPP) $(BLENDER) -P bake.py
	python3 sunlight.py
	python3 transport.py
	python3 volume.py
	python3 field.py
master:
	python3 scene.py
	python3 textures.py
	blender -b --python-exit-code 1 -P author.py
web:
	python3 build.py
check:
	node test.cjs
	PROFILE=maximum python3 verify.py
	PROFILE=medium python3 verify.py
	PROFILE=light python3 verify.py
references: out/resolve.so
	python3 framing.py
	$(BLENDER) -P baked_reference.py
	$(BLENDER) -P reference.py
	$(BLENDER) -P resolve.py
	python3 build.py
	$(MAKE) check
	python3 compare.py
package:
	python3 package.py
release: lighting
	$(MAKE) references
	$(MAKE) package
