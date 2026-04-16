# BodyPaint V0.1 Engineering Spec

V0.1 establishes the smallest useful loop:

1. `toy-yard` exports a BodyPaint packet.
2. `bodypaint process` converts or copies the source model into `outputs/model.glb`.
3. The processor writes `outputs/bodypaint.analysis.json`.
4. The processor writes `outputs/model.bodypaint.glb` with vertex color partitions.
5. The viewer loads the painted GLB, falling back to the normalized GLB.
6. `toy-yard import bodypaint-results` registers outputs as warehouse artifacts.

## Supported Inputs

- `.glb`: copied directly.
- `.fbx`: converted through Blender headless.
- `.obj`: converted through Blender headless.
- `.pmx`: rejected with `unsupported_pmx_without_addon`.

## Analysis Output

The first analysis is intentionally conservative:

- bounds and centroid
- canonical world axes
- confidence values
- upper/lower, left/right, front/back split definitions

The output is designed for debugging, not anatomical segmentation.

