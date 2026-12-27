SAMPLES ?= 144
.PHONY: all check
all:
	python3 scene.py
	g++ -O3 -std=c++17 -fopenmp bake.cpp -l:libembree4.so.4 -o out/bake
	out/bake $(SAMPLES)
	python3 textures.py
	python3 build.py
check:
	node test.cjs
	python3 verify.py

