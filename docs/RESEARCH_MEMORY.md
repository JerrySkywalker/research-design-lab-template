# Optional research memory

Keep the original decisions, negative findings and evidence in their established Lab paths. An entry identifies the repository, exact revision, relative path, access scope and content digest. An optional tracked branch adds a freshness check. An unrelated commit leaves a source current. A relevant edit, move, deletion, divergent history or unavailable source needs a separate observation.

Enable project memory only under the project's authorized scope. An upgrade preserves existing memory and cannot activate the feature. Record memory candidates separately from approvals. Keep the exact candidate, sources, uncertainty and named proposer for each revision. An authorized human reviewer records the exact candidate and ordered source inventory, permitted scope, decision, reason and authority reference. Supply the approval identity and digest through a trusted channel independently of the candidate. An agent cannot approve its own proposal. Preserve rejections, deferrals and superseded versions. Corrections refer to the earlier record. A pending agent proposal does not establish a project decision or scientific admission.

The [memory directory](../memory/README.md) has a blank summary and optional index. A task context can select relevant items within an access and length limit. Include adverse findings, open obligations and omissions. Use fixed source references for their meaning. Keep restricted text and identifying references out of shared outputs. Keep restricted records and authority material in approved storage.

Render the summary from its permitted, human-reviewed records and candidate dispositions. Keep the approved section empty when nothing is approved. Pending and adverse records belong in their own section. A generated summary is a derived view. Resolve drift against the source and approval inventory before replacing a reviewed summary. Without a local tool, follow the same separation in a manually reviewed summary. For a tool-free handoff, begin with the project's research index if present or use the [research log template](../research/RESEARCH_LOG_TEMPLATE.md), read authorized fixed sources with Git, and record open tasks and uncertainty in a [conversation capture](../research/CONVERSATION_INGESTION.md). See [scientific problem and figure guidance](SCIENTIFIC_PROBLEM.md).

## Optional Hierarchical Research Knowledge

A Lab can explicitly adopt an L1 lab or project root and its own L2 research-object scopes. Add L3, L4 or deeper scopes when they have real boundaries. Depth describes research scope. Evidence strength and Owner design adoption retain their separate governance. A Lab with one layer or no memory keeps its existing behavior without a hierarchy.

Each scope has an independent rf.memory/1 index and these views:

| View | Records |
| --- | --- |
| MEMORY.md | Current long-term understanding, decisions and limitations, including open and adverse outcomes |
| BASELINES.md (optional) | Stable baseline ID, revision, research setting, method or model version, evidence status, permitted scope and exact sources |
| LINEAGE.md (optional) | Stable event and object IDs, motivation, prior state, work, finding, change, disposition and recovery locator |

Give renames one stable object ID and trace the old and new names. Record absorption, supersession, parallel candidates and same-name objects with distinct IDs. Keep authoritative parameters and data in their canonical evidence or decision file. Link that record from each derived view and retain its access boundary.

### Hierarchy index and approval

The optional memory/hierarchy.json uses rf.memory.hierarchy/1. Its positive integer version identifies the local revision. Declare one root_id, an active_focus on the required route, a nodes array and the load_modes shown in the [synthetic declarations](../examples/hierarchical-research-knowledge/hierarchy.example.json).

- For each node, declare id, scope, level, parent_id, memory_path and manifest_path. The L1 root uses memory/MEMORY.md and memory/manifest.json. Its parent_id is null. The read_policy is ROOT, REQUIRED or ON_DEMAND. Each node lists its REQUIRED direct children in required_children in load order.
- Each node declares visibility (PUBLIC or RESTRICTED), approval_status (PENDING or APPROVED) and an active boolean. An active node requires approval and an active parent. A public required route can depend only on public nodes and sources. Expose restricted node identifiers only where their metadata is cleared.
- The knowledge_files object has a MEMORY entry and optional BASELINES and LINEAGE entries. Each entry binds path, candidate_path and sha256. Use repository-relative paths, one directory per scope for its view files and index, and independent candidate paths. Record the raw SHA-256 of each view and its exact candidate separately in the trusted approval. The candidate history and the view have the same raw bytes at adoption.
- For a view on the active route, the scope index contains one current APPROVED record for its view key. The record has sha256, approval_ref and a nonempty ordered sources array. Keep former approvals, refusals and deferred approvals in the separate history. An optional expires_on on the node or record is the first calendar day on which the approval can no longer be used (YYYY-MM-DD).
- Each active source records its immutable revision (commit, a full Git commit ID), repository-relative path, digest (sha256 of the raw blob), and visibility. Use a stable source_id and identify its owning repository or archive in the evidence inventory. An optional tracked_ref names a full local branch or remote-tracking ref for freshness. A ref is stale if the pinned commit is no longer its ancestor or the path no longer has the pinned bytes. For the portable check, make the fixed Git objects available locally. For external evidence, bind an authorized local evidence index and use separate approved recovery checks for the underlying object.

Keep the authorization record in a trusted channel independent of the candidate and under its access scope. The index's approval_ref points to this record. Hashes and route checks support review of the linked authority and exact scope. Human approval and research admission remain governance decisions.

### Loading and stop conditions

| Mode | Route |
| --- | --- |
| cold_start | Load root and recursively required children in order. Read all declared views in MEMORY, BASELINES, LINEAGE order per node |
| routine | Load MEMORY along that same route. Read companion views when the work needs their context |
| topic_review | Start from the routine route and add the explicit topic with its ancestors and required descendants. If no topic is selected, use the current focus. Read the topic's declared companions and relevant permitted evidence; review any other companion as the topic requires |

Use only the authorized scope and clearance. Stop the affected research handoff when a required input is missing, unapproved, inactive, expired, drifting, inconsistent with the route or outside permission. A separately authorized maintenance task may inspect and repair the affected configuration under its own scope. Candidate inspection or repair does not advance research state.

Run the [portable read-only check](../scripts/validate_hrk.py) from the instance root:

```sh
python scripts/validate_hrk.py --mode cold_start
python scripts/validate_hrk.py --mode routine
python scripts/validate_hrk.py --mode topic_review --topic <scope-id>
```

The check reports the ordered route after checking selected files and fixed source objects. It uses local Git objects and does not fetch. Without memory/hierarchy.json it reports LEGACY and leaves the single-layer process in place. Use --structure-only to inspect topology and declarations before activation. Use --allow-restricted only inside an independently authorized session with the necessary clearance.

### Branch-independent recovery and archive

Keep the baseline and research sequence understandable from the approved views and their mainline indexes. Record source IDs, exact revisions, paths, digests and access limits independently of mutable branch names. Preserve unique historical evidence through a durable reference or approved archive. Use logical locators for off-repository storage.

Distinguish tested archive recovery, an exact ID or index entry with untested retrieval, known missing evidence, and recovery work awaiting access or verification. A hash by itself identifies bytes. Recovery needs the bytes and a verified way to retrieve them under permission. For a Git bundle, verify it, import it into a clean repository without the original object store, and read representative fixed blobs against their recorded SHA-256. Record scope, archive digest, exact recovered sources and known gaps. Keep restricted originals and heavyweight archives in their approved storage. An archive readback establishes retrieval under its tested conditions. Scientific reproducibility is a separate review.
