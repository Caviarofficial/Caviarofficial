# Reproducible Robustness Benchmarks

[LIBERO-PRO](https://arxiv.org/abs/2510.03827) evaluates changes to objects, initial states, instructions, and environments. [LIBERO-Pro2.0](https://arxiv.org/abs/2610.24587) also intervenes during execution. A shift present at reset tests performance under a different starting condition. An intervention after reset can test recovery from a change the policy encounters mid-episode. In both cases, a seed is useful only alongside the reset protocol, environment version, and other inputs that determine the state.

## LIBERO-Pro2.0 replay and runtime configuration

For [upstream issue #3](https://github.com/LIBERO-Pro-Team/LIBERO-Pro2.0/issues/3#issuecomment-7685114557), I replayed the soup-baseline trajectory `libero_10/task_0/BASE/data/demo_1` from the published HDF5 through the upstream adapter. It contains 460 recorded actions. I used seed 500002, initial-state ID 2, two 128 × 128 cameras, and ten settling steps. The upstream snapshot was `210fdf054333e22472406218d53c76bde7edf64a`. The Linux software-EGL environment used Python 3.8.10, MuJoCo 3.2.3, robosuite 1.4.0, and Numba 0.58.1. [Pinned environment, replay command, and diagnostic traces](https://github.com/Caviarofficial/robot-eval-inspector/blob/7ccd09a08130e6ccededc97923598dbcd1b051a1/docs/libero-issue-3/README.md)

To repeat it, check out the pinned benchmark revision, verify the HDF5 checksum and the BDDL scene hash, and set up the Python and software-EGL environment documented in the replay bundle. Run the bundle's replay command twice per mode using distinct output directories. Set `NUMBA_DISABLE_JIT=1` for JIT off and `NUMBA_DISABLE_JIT=0` for JIT on. Compare the initial-state and perturbation-plan fingerprints before looking at the final outcomes. Each run writes a result summary and one diagnostic record per action. [Replay setup and current evidence directory](https://github.com/Caviarofficial/robot-eval-inspector/tree/main/docs/libero-issue-3)

| Numba mode | Success and terminal signal at action 460 | Pre-action end-effector position error at action 460 |
| --- | ---: | ---: |
| JIT off | 2/2 | 7.34 mm |
| JIT on | 0/2 | 199.43 mm |

The JIT-on runs exhausted the source actions without succeeding or emitting a terminal signal. Traces agreed byte for byte within each mode, and the perturbation-plan fingerprint matched across all four runs. The initial-state fingerprint differed before the first recorded action. The scene file hash matched the dataset metadata, but the full manifest digest differed and the dataset did not include a complete simulator state for the episode. The earliest observed divergence was in initialization for this trajectory and runtime. Its implementation cause and frequency across the benchmark remain open. [Replay results and provenance](https://github.com/Caviarofficial/robot-eval-inspector/blob/7ccd09a08130e6ccededc97923598dbcd1b051a1/docs/libero-issue-3/README.md)

## A paired FetchReach experiment

In my CPU-only [MuJoCo Reach Robustness Demo](https://github.com/Caviarofficial/mujoco-reach-robustness#protocol-and-results), a proportional controller ran on the same 100 `FetchReach-v4` seeds (1000–1099) under three conditions. Condition order was randomized within each seed. Each run lasted 50 controller steps. Observation noise had a standard deviation of 20 mm per Cartesian axis, and the action-delay condition used a two-step FIFO (80 ms) cleared on reset. Final success used the environment's true `is_success` at step 50. First hit measured when that flag first became true. [FetchReach environment documentation](https://robotics.farama.org/envs/fetch/reach/) · [Formal results](https://github.com/Caviarofficial/mujoco-reach-robustness/blob/main/examples/formal/summary.json)

From a clone of the demo repository, run the locked formal preset. It generates the run manifest, episode records, traces, and summary.

```bash
MUJOCO_GL=disable uv run --locked reach-robustness run --preset formal --out out/formal
```

| Condition | Successful / valid | Median first hit | Mean final error |
| --- | ---: | ---: | ---: |
| Clean | 100/100 | 4 steps | 2.20 mm |
| Observation noise | 100/100 | 4 steps | 12.85 mm |
| Action delay | 100/100 | 5 steps | 2.20 mm |

All 300 planned runs completed, giving 100 usable pairs for each comparison with the clean condition. Final success reached the ceiling in all three conditions. Delay mainly showed up in first-hit timing in these runs, while observation noise raised mean final error. These are descriptive results for the tested controller and perturbation levels. [Frozen manifest](https://github.com/Caviarofficial/mujoco-reach-robustness/blob/main/examples/formal/manifest.json) · [Episode logs](https://github.com/Caviarofficial/mujoco-reach-robustness/blob/main/examples/formal/episodes.jsonl)

## What I keep with a benchmark report

I use an expected-run manifest to enumerate task IDs, conditions, seeds, and initial-state identities. The accompanying records should identify the simulator and benchmark revisions, the effective runtime settings, the intervention timing, and the episode budget. I keep planned, observed, and valid counts separate so a runtime error or missing run stays visible when readers inspect the success rate. [Robot Eval Inspector](https://github.com/Caviarofficial/robot-eval-inspector) generates an offline report with coverage, paired comparisons, exclusions, and links to raw logs. For an example where the definition of success changes the reported count, see [Verifying Success Criteria](verifying-success-criteria.md).
