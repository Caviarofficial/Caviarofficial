# Evaluating Robot-Use Agents

Robot-use agents can make several decisions inside one episode. They might inspect part of a scene, choose a motion primitive, check whether a grasp worked, and retry before asking the model to replan. The success flag captures the final outcome. Episode traces help explain how the agent got there, and paired comparisons help attribute a difference to the system being evaluated.

## What to measure

In [Code as Policies](https://code-as-policies.github.io/), a language model generates programs that can call perception and control APIs. [PyRUA-Lean](https://arxiv.org/abs/2610.01939) runs generated Python interactively. The agent can compose primitives and learned policies, perform local checks or retries, and request selected images or state for replanning. The PyRUA-Lean paper reports success across 700 simulated task instances and measures model calls and input tokens on the subset both systems solved. Those denominators answer different questions. Overall success measures task coverage, while the jointly solved subset compares resource use on tasks both systems could complete.

For a paired evaluation, I would report native environment success alongside environment steps and, where available, model calls, token counts, and wall time. I would also publish the number of eligible pairs and explain how early stops, timeouts, and retries were handled. A useful trace keeps the task and seed alongside tool calls, observations requested, errors, and the final environment signal. For runtime-related sources of variation, see [Reproducible Robustness Benchmarks](reproducible-robustness-benchmarks.md).

## PyRUA-Lean PR #18

I found that the comparison CLI produced a valid pair when two `pyrualean-episode-v2` records arrived as separate files. The same records failed when collected into one JSON array or a `runs` bundle. In the bundled path, records were already decoded. The comparison code needed to normalize those objects directly and preserve each record's location for diagnostics. My PR shares the conversion logic with the standalone loader. [PR #18 and verification](https://github.com/DAGroup-PKU/PyRUA-Lean/pull/18) · [Patch](https://github.com/DAGroup-PKU/PyRUA-Lean/pull/18/files)

### Reproduce the comparison

Use Python 3.10 or newer. From an upstream clone, first check out the [base revision](https://github.com/DAGroup-PKU/PyRUA-Lean/tree/264862317e9957ae2f44c859acb7802142692b89) (`2648623`) and install it in a virtual environment with `python -m pip install -e .`. Generate the four fixture files in that checkout. The records are synthetic, so the comparison requires no simulator, checkpoint, or model API.

```bash
python - <<'PY'
import json
from pathlib import Path

left = {
    "schema": "pyrualean-episode-v2",
    "system": "rpent",
    "backend": "libero",
    "suite": "libero_10",
    "task": 0,
    "seed": 19,
    "environment_success": False,
    "status": "finished",
    "env_steps": 300,
}
right = dict(left, system="pyrualean", environment_success=True, env_steps=180)

for name, payload in {
    "left.json": left,
    "right.json": right,
    "array.json": [left, right],
    "runs.json": {"runs": [left, right]},
}.items():
    Path(name).write_text(json.dumps(payload), encoding="utf-8")
PY

pyrualean compare left.json right.json
pyrualean compare array.json
pyrualean compare runs.json
```

Run the same commands at the [PR revision](https://github.com/DAGroup-PKU/PyRUA-Lean/pull/18/commits/9f66464fe2374a7c619e30954cab6188b1404363) (`9f66464`). In the PR verification, the results were:

| Input layout | Upstream base | PR revision |
| --- | --- | --- |
| Two standalone files | One valid pair | One valid pair |
| Top-level array | `AttributeError` | One valid pair |
| Object containing `runs` | `FileNotFoundError` | One valid pair |

All three successful reports at the PR revision matched seed 19, with a native success delta of +1 and an environment-step delta of −120 for the right record relative to the left. These values are fixture checks. Duplicate and unmatched inputs still returned exit code 2. Four new regression cases cover arrays, the supported wrapper keys, per-record source locations, and the preservation of diagnostic and metric fields. The PR records 16 passing evaluation tests and 301 passed with two skipped in the full suite, with PyYAML installed for the existing RoboDojo tests. [PR test report](https://github.com/DAGroup-PKU/PyRUA-Lean/pull/18)

A small serialization test can catch a reporting problem before a long evaluation. I would keep one known pair in every supported layout and require the same outcomes and metrics across layouts. Duplicate or missing counterparts are separate fixtures so the test also exercises the rules for excluding pairs.
