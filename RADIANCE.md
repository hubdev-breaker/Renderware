# Adaptive Radiance 3.10

A small offline compiler for prefiltered, equirectangular reflection probes. Run it independently of Casa or Blender with Python 3, NumPy and Pillow.

```sh
python3 test_atlas.py
python3 radiance_demo.py
python3 radiance_demo.py --input probes.npy --log-range 8 --out my_atlas
```

The first demo synthesizes three probes and four roughness bands. The second takes your own unsigned 8-bit NumPy array in **probe, band, height, width, RGB** order. Encode linear radiance L as `round(255 * log2(1 + 16 * L) / logRange)`. Choose one range covering every channel. Input has no padding. Azimuth wraps horizontally. Elevation is clamped. Input bands must already be filtered for the target material response.

## WebGL 2

1. Upload the generated atlas.png as RGB8. Disable colour conversion and vertical flipping, use unpack alignment 1, linear minification and magnification, clamp both axes and skip mipmaps.
2. Insert lookup.glsl after your fragment shader precision declarations. Bind environmentMap and call `sampleRadiance(uv, probeIndex, band)` with normalized angular coordinates and valid zero-based indices. Both indices are discrete. Choose projection, parallax, blending and material response in your renderer.
3. Use layout.json to track the dimensions, log range and error statistics. Rectangles are x, y, width, height in texels from the first interior texel. Flatten using probeIndex × bands + band. For large fields test shader compiler limits or page the field.

## What the compiler measures

The compiler tests factors 1, 2, 3 and 4 independently per axis where divisible. It corrects a box estimate with two residual projections. Selection uses the first admissible candidate in descending order of area reduction, with preference for similar scale on both axes. The mean absolute error at the source sample centres must be at most 0.50 per channel. The peak over the union of both bilinear grids must be at most 8. These are **log codes** on a 0–255 scale. They do not bound displayed RGB, highlights after decoding or temporal error on a particular GPU.

The difference of two bilinear reconstructions is bilinear on each cell cut by the combined knot sets. Its extrema occur at corners. Horizontal wrap and constant vertical extension complete the domain. The compiler checks the extra intersections for even decimation factors. Same-probe layers may share a rectangle only after checking each original directly. The packer includes horizontal gutters and uses vertical coordinate clamping.

The compiler uses no camera images or scene names. It assumes a single texture up to 4096². Fit quality depends on the content. High-frequency data may offer no savings. Include padding and address overhead when comparing memory. The WebGL driver may pad RGB8 to RGBA8.

## Reproduction

In the full repository run `python3 radiance_atlas.py` with the prepared field and lighting metadata in out. The control selects one resolution per roughness satisfying both limits for every probe, using the same reconstruction and packing. This is an internal comparison. No benchmark against an external engine has been performed.
