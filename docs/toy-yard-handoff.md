# toy-yard BodyPaint Handoff

`toy-yard` owns source lineage, package identity, and result registration.
BodyPaint owns model normalization, geometric analysis, painted GLB output, and viewer inspection.

The processor reads:

```text
bodypaint_input_manifest.json
```

Required outputs:

```text
outputs/model.glb
outputs/model.bodypaint.glb
outputs/bodypaint.analysis.json
```

Optional V0.1 outputs:

```text
outputs/bodypaint.manual-overrides.json
outputs/bodypaint.engineering-mask.png
```

After processing, run:

```powershell
toyyard import bodypaint-results --profile <profile>
```

