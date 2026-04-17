# BodyPaint

BodyPaint V0.1 is a geometry-first 3D asset debugging pipeline.

The first milestone connects `toy-yard` BodyPaint packets to a local processor and a lightweight Three.js viewer:

- read `bodypaint_input_manifest.json`
- normalize supported source models to GLB
- write `bodypaint.analysis.json`
- write `model.bodypaint.glb` with vertex colors
- inspect the result in a Vite + Three.js viewer

## Processor

```powershell
cd C:\Projects\BodyPaint
pip install -e .\services\processor
bodypaint process --manifest C:\path\to\bodypaint_input_manifest.json --blender-exe "C:\path\to\blender.exe"
```

Blender resolution order:

1. `--blender-exe`
2. `BODYPAINT_BLENDER_EXE`
3. `blender` on `PATH`

GLB inputs are copied directly. FBX and OBJ use Blender headless conversion. PMX returns an explicit V0.1 unsupported blocker.

## Viewer

```powershell
npm --prefix apps/viewer install
npm --prefix apps/viewer run dev
```

Open with one of:

```text
http://localhost:5173/?registry=C:\path\to\bodypaint_packet_registry.json
http://localhost:5173/?manifest=C:\path\to\bodypaint_input_manifest.json
```

## License

Apache-2.0.
