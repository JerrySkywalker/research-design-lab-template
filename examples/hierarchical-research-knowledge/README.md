# Synthetic instrument-log example

This example shows a lab root, its required focus bench and an optional second bench. Its simulated candidate files describe a made-up log review. The root project memory remains inactive.

| Mode | Ordered read |
| --- | --- |
| Cold start | Lab MEMORY, BASELINES and LINEAGE, then the same three views for the focus bench |
| Routine | Lab MEMORY, then focus bench MEMORY. Use their companion views when the task needs them |
| Topic review for the comparison bench | Routine route, relevant companion views for the explicit topic, and the comparison bench MEMORY with its fixed sources |

Start with the lab [MEMORY](candidates/lab/MEMORY.md), [BASELINES](candidates/lab/BASELINES.md) and [LINEAGE](candidates/lab/LINEAGE.md). Follow the [focus bench](candidates/focus/MEMORY.md) and [comparison bench](candidates/comparison/MEMORY.md). The lab lineage can be reconstructed with these views before checking the [synthetic log](evidence/INSTRUMENT-LOG.md).

[hierarchy.example.json](hierarchy.example.json) gives the portable declarations and exact candidate byte digests. The compatibility tests set up an isolated temporary repository, copy the fixture to its declared paths, commit the synthetic evidence, bind that commit and the candidate digests to simulated approval records, and exercise all three modes. This creates actual fixed sources without depending on a template branch name or how the example was merged. Fixture approvals apply only to the test repository.

From the template root, run:

```sh
python -m unittest discover -s tests -p "test_hrk_memory.py" -v
```

The example uses [the optional HRK contract](../../docs/RESEARCH_MEMORY.md).
