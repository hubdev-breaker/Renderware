"""Hold the established wide-angle comparison at the source scene bounce budget."""
import bpy as B
s=B.context.scene.cycles
s.max_bounces=2
s.diffuse_bounces=1
s.glossy_bounces=4
s.transmission_bounces=12
