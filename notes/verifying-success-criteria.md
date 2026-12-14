# Verifying Success Criteria

A success predicate translates simulator state into a benchmark result. For contact tasks, a collision engine can expose a candidate contact while the surfaces still have positive separation. If a task judge treats every such record as a completed interaction, an episode can stop before the robot touches the target. I checked that behavior in the `click_bell` task from [RoboTwin 2.0](https://proceedings.mlr.press/v306/chen26j.html). [Upstream issue #577](https://github.com/RoboTwin-Platform/RoboTwin/issues/577#issuecomment-7685600023)

## Matched contact and near-stop controls

I used RoboTwin commit `11702113eb0ef07d57222e2de88770d020b925c5`, the official `demo_clean` bell and Aloha-AgileX assets, and SAPIEN 3.0.0b1 with PhysX on CPU. I used the upstream expert waypoints with a local Pinocchio joint-path adapter because cuRobo was unavailable. For each seed, I ran two trajectories after independent resets with matching initial-state fingerprints. One used the expert path. The other ended the commanded descent 12 mm short of the expert target. In the held-out near-stops, the measured minimum gap over each trajectory was 4.39–7.15 mm and the recorded impulse was zero. The commanded target change and the measured gap describe different points in the protocol. [CPU probe, manifest, and trace excerpts](https://gist.github.com/Caviarofficial/10300a49c85af29419a0a1f222832622)

To repeat the check, use the pinned checkout and official `050_bell` and `aloha-agilex` assets. Download the probe, summarizer, and entry-point check from the linked evidence bundle. The adapter uses Pinocchio and MPLib for scripted trajectories, so a policy checkpoint is unnecessary. From the checkout, replace `/path/to/probe-files` with the directory containing the scripts.

```bash
probe_dir=/path/to/probe-files
PYTHONPATH="$PWD" python "$probe_dir/probe.py" --planner mplib --retreat-mm 12 --preset pilot --out ./click-bell-pilot
PYTHONPATH="$PWD" python "$probe_dir/probe.py" --planner mplib --retreat-mm 12 --preset validation --out ./click-bell-validation
python "$probe_dir/summarize.py" ./click-bell-validation
PYTHONPATH="$PWD" python "$probe_dir/verify_entry.py" ./click-bell-entry
```

The pilot used seeds 0–4. I froze the zero-separation rule before checking held-out seeds 100000–100019, then applied the upstream and candidate predicates to the same full traces. I also compared a 1 mm threshold as a sensitivity check. [Validation inputs, summary, and candidate diff](https://gist.github.com/Caviarofficial/10300a49c85af29419a0a1f222832622)

| Scripted trajectory | Accepted upstream | Accepted at separation ≤ 0 | Accepted at separation ≤ 1 mm |
| --- | ---: | ---: | ---: |
| Expert with observed physical contact | 20/20 | 20/20 | 20/20 |
| Near-stop with no observed contact | 20/20 | 0/20 | 0/20 |

On held-out seed 100000, the original predicate first accepted the near-stop at step 1350. The corresponding gripper–bell separation was about 19.9 mm and the impulse was zero. Each observed shape had a contact offset of 10 mm. On the matched expert trace, the original predicate first accepted at step 1342. The zero threshold accepted at step 1369, when the trace showed negative separation and nonzero impulse. These frames show why I inspected separation and impulse alongside the boolean success flag. [Issue report and raw trace links](https://github.com/RoboTwin-Platform/RoboTwin/issues/577#issuecomment-7685600023)

## Checking early stopping

Rescoring a complete trace isolates the effect of the predicate on recorded frames. I also exercised the upstream `take_action` loop using fixed descent joint paths on pilot seed 0. Its usual early return matters because a predicate change can affect which later frames an actual rollout reaches.

| Seed 0 descent | Original early return | Zero-separation rule |
| --- | --- | --- |
| Expert | Step 39, before physical contact | Step 67, at physical contact |
| Near-stop | Step 44, before physical contact | Completed all 80 descent steps without being accepted |

The evidence concerns scripted controls on the pinned CPU setup. Released policy scores would need a policy-level re-evaluation with the revised judge before they could be compared. In the issue discussion, I proposed limiting the change to `click_bell` and asked maintainers how it should affect comparisons with historical scores. [Entry-point results and patch](https://gist.github.com/Caviarofficial/10300a49c85af29419a0a1f222832622) · [Upstream discussion](https://github.com/RoboTwin-Platform/RoboTwin/issues/577#issuecomment-7685600023)
