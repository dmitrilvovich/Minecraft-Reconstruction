# Original Minecraft Java 1.21.1 mixed-material capture

`original.png` is the user's original F2 PNG from `setup_mixed` in kit commit
`0098f672b4796066420c1ad638354f5783bfa941`, not a synthetic fixture.
SHA-256: `56289b633a833f4bd47c7d53621d3d20d0c29e370d7792c31dcaa310187a4b13`.

`camera.json` retains the command-derived nominal world eye `(1.5,81,14.5)`,
model eye `(0.5,1,14.5)`. **Never replace it with the corrected future kit camera.**
`capture-context.json` binds this camera and image, original integer teleport
tokens, crop and world reflection. `calibration.json` is a versioned, same-image
exploratory RGB allowlist. The pipeline never reads `kit/truth.json`.

See [the command and limitations](https://github.com/dmitrilvovich/Minecraft-Reconstruction/blob/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/docs/minecraft-capture-interpretation.md)
and [executed outputs](https://github.com/dmitrilvovich/Minecraft-Reconstruction/tree/5af4b39ddb6d02d8ecbda861c2f4e7f3e4e716cb/results/minecraft-capture-interpretation/real).
No RGB values were repaired. The partial-observation result is conditional and
ambiguous, and requires a second independently held-out real capture before
reliable compatibility can be claimed.
