BLEND ?= assets/Casa.blend
SPP ?= 24
BLENDER = blender -b "$(BLEND)" --python-exit-code 1
.PHONY: all master web check references package lighting release
all: lighting
	$(MAKE) local
	python3 build.py
out/%.so: %.cpp
	mkdir -p out
	$(CXX) -O3 -std=c++17 -fopenmp -shared -fPIC $< -o $@
lighting: $(BLEND) out/radiance.so out/sunlight.so
	$(BLENDER) -P export.py -P extract.py
	SPP=$(SPP) $(BLENDER) -P bake.py
	python3 sunlight.py
	python3 transport.py
	PASS=direct SPP=16 $(BLENDER) -P bake.py
	PASS=indirect SPP=16 $(BLENDER) -P bake.py
	python3 reconstruct.py
	python3 volume.py
	python3 field.py
master: source/bed.glb
	python3 scene.py
	python3 textures.py
	python3 bed.py
	blender -b --python-exit-code 1 -P author.py
.PHONY: studio
studio:
	blender -b --python-exit-code 1 -P studio.py
	python3 studio_build.py
	python3 studio_test.py
web:
	python3 build.py
check:
	python3 test_atlas.py
	node test.cjs
	node studio_ui.cjs
	python3 studio_test.py
	python3 mesh_test.py
	PROFILE=light python3 check_visibility.py
	PROFILE=maximum python3 verify.py
	PROFILE=medium python3 verify.py
	PROFILE=light python3 verify.py
LOCAL = blender -b out/Casa.blend --python-exit-code 1
.PHONY: portable local
portable: restore
	mkdir -p out
	cp assets/*.png assets/*.json out/
	$(BLENDER) -P objects.py -P export.py
	python3 restore_refs.py
	python3 build.py

local: $(BLEND) out/radiance.so
	$(BLENDER) -P objects.py -P export.py
	LOCAL_SPP=64 $(LOCAL) -P local_bake.py
	OPAQUE=1 LOCAL_SPP=64 $(LOCAL) -P local_bake.py
	PANORAMA=1 LOCAL_SPP=24 $(LOCAL) -P local_bake.py
	$(LOCAL) -P emitters.py -P thickness.py
	python3 local_ggx.py
	python3 local_maps.py
	python3 contacts.py

references: out/resolve.so
	$(LOCAL) -P reference_base.py -P reference.py -P resolve.py
	VIEWS="objects glass" REF_SPP=64 $(LOCAL) -P reference.py -P resolve.py
	python3 build.py
package:
	python3 package.py
research: out/resolve.so
	HOLDOUT=1 VIEWS="reading linen" $(LOCAL) -P reference_base.py -P reference.py -P resolve.py
	python3 evaluate.py
release: lighting
	$(MAKE) local
	$(MAKE) references
	$(MAKE) check
	$(MAKE) research
	$(MAKE) package

# Split only in the Git checkout. The downloadable project already has both files.
.PHONY: restore research
restore: assets/Casa.blend source/bed.glb
assets/Casa.blend: $(wildcard assets/Casa.blend.??)
source/bed.glb: $(wildcard source/bed.glb.??)
assets/Casa.blend source/bed.glb:
	cat $@.00 $@.01 $@.02 > $@.tmp
	mv $@.tmp $@
