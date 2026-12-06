# V2.1c final acceptance record
Date: 2026-12-06. Decision: HOLD V2.2 and production release pending live host validation.

## Verified
- Baseline 4a2c5f1: CI run 47647607508 succeeded (15 Python tests and shell syntax checks).
- Regression commit bce66c0: CI run 47647947075 succeeded (18 Python tests, including concurrent imports, corrupt-state preservation and privacy boundary tests, and shell syntax checks).
- History workflow run 47647947113 succeeded. Remote commit 22e49ca08209e11f7d7b938a39585bc96873d4c1 has parents bce66c0b7b18872343f382f16676c4072d660d13 and 48f585c76dd33bf7cae2c65d6f2778ce8e41eea3. Its tree da2c40a758fc676c4d9f5598b5521c2b1c5801f2 matches its first parent. Both original three-commit histories were returned in the target branch commit list. Original main tips independently checked unchanged: f52157502a8e0b38e851e1b72cdced66a2fdcc47 and 48f585c76dd33bf7cae2c65d6f2778ce8e41eea3.
- Upstream attribution restored in earlier commit e358c36; local CLI and review gate tested.

## Remaining gates
- Local command lookup found neither claude nor codex; GitHub DNS failed locally. No live host session executed. Fixture tests are not live host evidence.
- Free-text imports are not secret-scanned. Privacy tests cover rejected unknown fields, permissions and scope, not arbitrary secret detection. No automatic reviewer authentication or semantic conflict detection.
- Run a disposable project on each actual host, record host/version and supported hook event schema, confirm opt-in metadata only, absence of raw payload, isolation and disabled behavior. Use no real client secrets. Record actual results and failures before release.
- No main merge, archive, or deletion authorized by this stage. V2.2 remains blocked.

Evidence:
https://github.com/Jorgut/continuous-learning-skill/actions/runs/47647947075
https://github.com/Jorgut/continuous-learning-skill/actions/runs/47647947113
