# Research Design Lab Agent Contract

Read [the governance contract](docs/GOVERNANCE.md) before changing research state. Classify each mutation as `CAPTURE`, `ROUTINE_UPDATE`, or `CANONICAL_CHANGE`; a commit or passing check never grants scientific authority. Human review is required for evidence admission and canonical meaning; only an explicit Owner decision adopts project state. Nested `AGENTS.md` files may narrow these rules but cannot weaken them.

## Canonical state

This repository is canonical for this project's executable research state. The Research Vault is a knowledge consumer and promotion destination, not a replacement for project evidence, code, or decisions.

`hypotheses/` contains candidate research. `project/` contains explicitly Owner-adopted design only. No result, directory name, score, ranking, recommendation, or synthesis promotes a hypothesis. Promotion requires an explicit Owner decision and traceable evidence.

`terminology/` contains project-local wording and context. Use [terminology guidance](docs/TERMINOLOGY.md) for optional canonical Vault references and reviewed promotion. A reference or proposal does not make a local term cross-project canonical; no Vault connection is required for project validation.

## Claim and experiment discipline

Material statements distinguish **SOURCE FACT**, **OWNER-PROVIDED**, **INFERENCE**, **ASSUMPTION**, **DESIGN CHOICE**, and **CALCULATION / RESULT**. Unknowns remain explicit.

Every material experiment or run records a stable identifier, method/configuration reference, input/source identity, relevant tool or environment versions, output inventory or hash where relevant, status, failure or block record, and interpretation boundary. Preserve failures. Do not overwrite sealed evidence.

## Git and output boundary

Commit source code, methods, configuration, tests, source metadata, compact manifests, compact canonical datasets, selected decision-relevant figures, reviews, and verification/decision records. Do not normally commit raw parameter sweeps, dense histories, large data or simulations, tool databases, large media, or rebuildable output.

`generated/` is ignored local output. `scratch/` is ignored disposable work. Neither is authoritative until compact evidence is deliberately promoted; never force-add either merely because a run succeeded.

Heavy work uses a machine-local external workspace. A local convention may be documented as an example, but tracked records use relative paths, run IDs, and logical `asset_ref` values rather than machine paths.

## Durable assets, Zotero, and vault promotion

Durable heavyweight assets belong in `ResearchLibrary`. For example:

```yaml
asset_ref: projects/<project>/runs/<run-id>/<artifact>
```

Tracked evidence records an asset reference, producer run, content hash, size, reproduction instructions, and interpretation boundary where meaningful.

Zotero owns bibliography and managed attachments. Store only citation/source metadata needed for traceability. Promote compact knowledge beyond project execution to the Research Vault; never duplicate raw project state.

## Agent discipline

Agents mutate only admitted scope, preserve Owner decisions, and never select an architecture by implication. Do not add credentials, canonical machine-specific paths, or middleware without demonstrated need.

Before creating or changing a specialized instance, read [specialization](docs/SPECIALIZATION.md) and [safe instance upgrades](docs/UPGRADE.md). A template release is not authority to overwrite project state, Owner decisions, local governance, or configuration; upgrades are semantic three-way reviews on an admitted branch.

Optional project memory follows the [research memory guide](docs/RESEARCH_MEMORY.md).
Keep candidates and exact human approvals separate. Treat generated summaries and
figures as derived project records with the scope and source boundaries they carry.

If the instance adopts [HRK](docs/RESEARCH_MEMORY.md#optional-hierarchical-research-knowledge),
follow its declared MEMORY, BASELINES and LINEAGE paths in cold_start, routine
or topic_review mode. Stop the affected research handoff if a required view,
approval, source, route or permission fails. An explicitly authorized maintenance
task may inspect and repair that boundary within its own access and mutation scope.
