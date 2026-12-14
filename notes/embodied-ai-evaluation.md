# Notes on Embodied AI Evaluation

## Evaluating robot-use agents

[Code as Policies](https://code-as-policies.github.io/) shows how language models can write robot programs that compose perception and control APIs. [PyRUA-Lean](https://arxiv.org/abs/2610.01939) puts code execution inside an interactive loop. The agent can inspect selected observations, compose robot primitives or learned policies, and retry or replan using execution feedback. That design makes the quality of the execution record part of the evaluation. A success flag says whether the task completed. The trace can show which observations and actions contributed, how many retries were needed, and how much time or model usage the episode consumed.

A practical test for an evaluation tool is to represent the same episodes in several supported formats and check that scoring stays consistent. In [PyRUA-Lean PR #18](https://github.com/DAGroup-PKU/PyRUA-Lean/pull/18), the same two synthetic v2 episodes produced a valid pair as separate files but failed as a JSON array or a `runs` bundle. The proposed fix makes those inputs yield the same pair and adds regression coverage. Keeping episode identity consistent is especially important when results are aggregated across workers or reruns.

## Reproducible robustness benchmarks

[LIBERO-PRO](https://arxiv.org/abs/2510.03827) tests robustness to changes such as object or initial-state perturbations. [LIBERO-Pro2.0](https://arxiv.org/abs/2610.24587) adds interventions during execution, making it possible to ask how a policy responds after an episode begins. For a paired comparison, record the task, initial-state ID, seed, and the actual intervention and its timing. Also save the benchmark and simulator versions, the episode budget, and the effective runtime configuration. A seed identifies a run within a protocol. An initial-state fingerprint can show whether two environments actually started in the same state.

In an [independent LIBERO-Pro2.0 replay](https://github.com/Caviarofficial/robot-eval-inspector/tree/main/docs/libero-issue-3), the same recorded action sequence succeeded in both JIT-off replays of one trajectory and in neither JIT-on replay. The initial-state fingerprints already differed before the first action. That observation helps narrow down where the runs diverged. It leaves the implementation cause and behavior on other trajectories open.

An expected-run manifest makes missing episodes visible before scoring. Report how many runs were planned, completed, and eligible for comparison, and keep the original logs accessible. In the [paired FetchReach-v4 experiment](https://github.com/Caviarofficial/mujoco-reach-robustness#protocol-and-results), all three conditions reached 100% final success across 100 shared seeds. Median first-hit time still moved from four steps in the clean condition to five under action delay. Completion, time to goal, and final error answer different questions about the same controller.

## Verifying success criteria

A simulator's success predicate is part of the benchmark protocol. [RoboTwin 2.0](https://proceedings.mlr.press/v306/chen26j.html) covers randomized bimanual manipulation tasks. In an [independent CPU check of its `click_bell` task](https://github.com/RoboTwin-Platform/RoboTwin/issues/577#issuecomment-7685600023), the predicate accepted both scripted contact-confirmed trajectories and matched short descents that stopped before contact. Across 20 held-out seeds, rescoring the recorded traces with a zero-separation threshold rejected all 20 near-stops while retaining all 20 expert runs. The counts apply to the pinned reproduction setup and these traces.

To check a task judge, start with a positive example and a near miss from the same initial state. Record the first frame marked successful and the signals the predicate depends on. Re-score the original traces, then check whether a changed predicate affects early stopping during execution. If it does, document the scoring revision with any published results so future comparisons can use the same rule.
