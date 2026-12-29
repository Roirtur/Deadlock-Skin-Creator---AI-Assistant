# Model: export test

Export the unchanged hero from the setup file (`tools/names.py latest --step setup`) as DMX with Blender Source 2 Tools (DMX, Binary 9,
Model 22), one collection per original mesh, from a background Blender, into work/export_test/. Read the files back
(`tools/model/dmx_counts.py`) and compare bones, vertices and triangles with the originals. Don't change the work file.

Report: any warning, and the counts side by side.
