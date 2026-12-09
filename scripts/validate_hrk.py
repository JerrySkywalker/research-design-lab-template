#!/usr/bin/env python3
"""Read-only checks and ordered loading routes for opt-in HRK instances."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from datetime import date
from pathlib import Path, PurePosixPath

VIEWS = ("MEMORY", "BASELINES", "LINEAGE")
LOAD_MODES = {
    "cold_start": {"full": list(VIEWS), "related": []},
    "routine": {"full": ["MEMORY"], "related": list(VIEWS[1:])},
    "topic_review": {"full": ["MEMORY"], "related": [*VIEWS[1:], "SOURCES"]},
}
ACCESS = ("PUBLIC", "RESTRICTED")


class ValidationError(ValueError):
    """The declared route or one of its requirements cannot be trusted."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def unique_keys(items: list[tuple]) -> dict:
    result = {}
    for key, value in items:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_object(file: Path) -> dict:
    require(file.is_file(), f"missing required JSON: {file.name}")
    data = json.loads(file.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    require(isinstance(data, dict), f"expected JSON object: {file.name}")
    return data


def relative_path(value: str) -> PurePosixPath:
    require(isinstance(value, str) and bool(value), "missing relative path")
    parts = value.split("/")
    require(
        all(part and part not in {".", ".."} and not part.endswith((".", " ")) for part in parts)
        and not re.search(r'[\\:<>"|?*\x00-\x1f]', value)
        and all(part.casefold() != ".git" for part in parts),
        f"invalid or escaping relative path: {value!r}",
    )
    return PurePosixPath(value)


def local_file(root: Path, value: str) -> Path:
    declared = root / relative_path(value)
    resolved = declared.resolve()
    require(resolved.is_relative_to(root), f"path escapes repository: {value}")
    require(resolved == declared, f"symbolic path alias is not permitted: {value}")
    return declared


def sha256(value: str) -> None:
    require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value), "invalid SHA-256")


def check_bytes(data: bytes, expected: str, message: str) -> None:
    sha256(expected)
    require(hashlib.sha256(data).hexdigest() == expected, message)


def check_expiry(record: dict, today: date, label: str) -> None:
    if "expires_on" in record:
        expiry = record["expires_on"]
        require(isinstance(expiry, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", expiry),
                f"invalid approval expiry: {label}")
        require(today < date.fromisoformat(expiry), f"expired approval: {label}")


def index_nodes(root: Path, hierarchy: dict) -> dict[str, dict]:
    require(hierarchy.get("schema") == "rf.memory.hierarchy/1", "invalid hierarchy schema")
    require(type(hierarchy.get("version")) is int and hierarchy["version"] > 0, "invalid hierarchy version")
    require(hierarchy.get("load_modes") == LOAD_MODES, "invalid loading modes")
    raw_nodes = hierarchy.get("nodes")
    require(isinstance(raw_nodes, list) and bool(raw_nodes), "missing hierarchy nodes")
    nodes = {}
    occupied = set()
    for node in raw_nodes:
        require(isinstance(node, dict), "invalid hierarchy node")
        identity = node.get("id")
        require(isinstance(identity, str) and bool(identity.strip()), "missing node ID")
        require(identity not in nodes, f"duplicate node ID: {identity}")
        nodes[identity] = node
        require(isinstance(node.get("scope"), str) and bool(node["scope"].strip()), f"missing scope: {identity}")
        require(isinstance(node.get("level"), str) and re.fullmatch(r"L[1-9]\d*", node["level"]),
                f"invalid level: {identity}")
        require(node.get("parent_id") is None or isinstance(node["parent_id"], str), f"invalid parent: {identity}")
        require(node.get("visibility") in ACCESS, f"invalid visibility: {identity}")
        require(node.get("read_policy") in ("ROOT", "REQUIRED", "ON_DEMAND"), f"invalid read policy: {identity}")
        require(node.get("approval_status") in ("PENDING", "APPROVED"), f"invalid approval status: {identity}")
        require(type(node.get("active")) is bool, f"invalid active flag: {identity}")
        require(not node["active"] or node["approval_status"] == "APPROVED", f"unapproved activation: {identity}")

        children = node.get("required_children")
        require(isinstance(children, list) and all(isinstance(child, str) for child in children)
                and len(children) == len(set(children)), f"invalid required children: {identity}")
        views = node.get("knowledge_files")
        require(isinstance(views, dict) and "MEMORY" in views and set(views) <= set(VIEWS),
                f"missing or invalid knowledge views: {identity}")
        index_path = relative_path(node.get("manifest_path"))
        require(index_path.name == "manifest.json", f"invalid scope index: {identity}")
        paths = [node["manifest_path"]]
        for view, entry in views.items():
            require(isinstance(entry, dict), f"invalid view declaration: {identity}/{view}")
            target = relative_path(entry.get("path"))
            require(target == index_path.with_name(f"{view}.md"), f"view is outside its scope: {identity}/{view}")
            sha256(entry.get("sha256"))
            paths.extend((entry["path"], entry.get("candidate_path")))
        require(node.get("memory_path") == views["MEMORY"]["path"], f"memory path mismatch: {identity}")
        for path in paths:
            local_file(root, path)
            key = path.casefold()
            require(key not in occupied, f"duplicate target, index or candidate path: {path}")
            occupied.add(key)
    return nodes


def ancestors(nodes: dict[str, dict], node_id: str, root_id: str) -> list[str]:
    route = []
    seen = set()
    while node_id != root_id:
        require(node_id not in seen, f"cycle in parent route: {node_id}")
        require(node_id in nodes, f"orphan or unknown parent: {node_id}")
        seen.add(node_id)
        route.append(node_id)
        node_id = nodes[node_id].get("parent_id")
    return list(reversed(route))


def build_route(hierarchy: dict, nodes: dict[str, dict], topic: str | None) -> list[str]:
    root_id = hierarchy.get("root_id")
    require(isinstance(root_id, str) and root_id in nodes, "missing hierarchy root")
    root = nodes[root_id]
    require(root.get("parent_id") is None and root["level"] == "L1" and root["read_policy"] == "ROOT",
            "invalid hierarchy root")
    require(root["memory_path"] == "memory/MEMORY.md" and root["manifest_path"] == "memory/manifest.json",
            "invalid L1 view or index path")
    required = {node_id: set() for node_id in nodes}
    for identity, node in nodes.items():
        ancestors(nodes, identity, root_id)
        if identity == root_id:
            continue
        parent_id = node["parent_id"]
        parent = nodes[parent_id]
        require(node["read_policy"] != "ROOT" and int(node["level"][1:]) == int(parent["level"][1:]) + 1,
                f"invalid level or read policy: {identity}")
        require(not node["active"] or parent["active"], f"active scope has an inactive parent: {identity}")
        if node["read_policy"] == "REQUIRED":
            required[parent_id].add(identity)
            require(parent["visibility"] != "PUBLIC" or node["visibility"] == "PUBLIC",
                    f"public route requires restricted scope: {identity}")
    for identity, node in nodes.items():
        require(set(node["required_children"]) == required[identity], f"required child mapping mismatch: {identity}")

    route = []
    seen = set()

    def append_required(start: str) -> None:
        pending = [start]
        while pending:
            identity = pending.pop()
            if identity not in seen:
                seen.add(identity)
                route.append(identity)
                pending.extend(reversed(nodes[identity]["required_children"]))

    append_required(root_id)
    focus = hierarchy.get("active_focus")
    require(isinstance(focus, str) and focus in seen, "focus is outside the required route")
    if topic is not None:
        require(topic in nodes, f"unknown topic scope: {topic}")
        for identity in ancestors(nodes, topic, root_id):
            append_required(identity)
    return route


def git(root: Path, *args: str) -> bytes:
    env = {**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_REPLACE_OBJECTS": "1"}
    result = subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, check=False)
    require(result.returncode == 0, f"unavailable or divergent Git source ({args[0]})")
    return result.stdout


def check_source(root: Path, source: dict, visibility: str) -> None:
    require(isinstance(source, dict), "invalid source record")
    access = source.get("visibility")
    require(access in ACCESS, "invalid source visibility")
    require(visibility != "PUBLIC" or access == "PUBLIC", "public view depends on a restricted source")
    name = relative_path(source.get("path")).as_posix()
    commit = source.get("commit")
    require(isinstance(commit, str) and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit),
            "source requires a full Git commit ID")
    require(git(root, "cat-file", "-t", commit).strip() == b"commit", "source revision is not a commit")
    digest = source.get("sha256")
    check_bytes(git(root, "cat-file", "blob", f"{commit}:{name}"), digest, f"source digest drift: {name}")
    if "tracked_ref" in source:
        ref = source["tracked_ref"]
        require(isinstance(ref, str) and ref.startswith(("refs/heads/", "refs/remotes/")), "invalid tracked source ref")
        git(root, "check-ref-format", ref)
        tip = git(root, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}").decode("ascii").strip()
        git(root, "merge-base", "--is-ancestor", commit, tip)
        check_bytes(git(root, "cat-file", "blob", f"{tip}:{name}"), digest, f"tracked source drift: {name}")


def check_scope(root: Path, node: dict, selected: list[str], today: date) -> None:
    identity = node["id"]
    require(node["active"] and node["approval_status"] == "APPROVED", f"required scope is inactive or unapproved: {identity}")
    check_expiry(node, today, identity)
    index = read_object(local_file(root, node["manifest_path"]))
    records = index.get("records")
    require(index.get("schema") == "rf.memory/1" and isinstance(records, dict), f"invalid scope index: {identity}")
    for view in selected:
        entry = node["knowledge_files"][view]
        matches = [record for record in records.values() if isinstance(record, dict) and record.get("view") == view
                   and record.get("approval_status") == "APPROVED"]
        require(len(matches) == 1, f"expected one approved view record: {identity}/{view}")
        record = matches[0]
        reference = record.get("approval_ref")
        require(isinstance(reference, str) and bool(reference.strip()), f"missing human approval reference: {identity}/{view}")
        check_expiry(record, today, f"{identity}/{view}")
        require(record.get("sha256") == entry["sha256"], f"approval digest mismatch: {identity}/{view}")
        for path_key in ("path", "candidate_path"):
            name = entry[path_key]
            file = local_file(root, name)
            require(file.is_file(), f"missing required view or candidate: {name}")
            check_bytes(file.read_bytes(), entry["sha256"], f"content digest drift: {name}")
        sources = record.get("sources")
        require(isinstance(sources, list) and bool(sources), f"missing fixed sources: {identity}/{view}")
        for source in sources:
            check_source(root, source, node["visibility"])


def validate(root: Path, *, mode: str = "cold_start", topic: str | None = None,
             allow_restricted: bool = False, structure_only: bool = False, today: date | None = None) -> list[str] | None:
    """Return the ordered view paths, None for the legacy layout, or raise."""
    require(mode in LOAD_MODES, "invalid loading mode")
    require(mode == "topic_review" or topic is None, "a topic requires topic_review mode")
    root = root.resolve()
    require(root.is_dir(), "repository root is unavailable")
    hierarchy_file = local_file(root, "memory/hierarchy.json")
    if not hierarchy_file.exists():
        require(topic is None, "a topic requires a hierarchy")
        return None
    hierarchy = read_object(hierarchy_file)
    nodes = index_nodes(root, hierarchy)
    route = build_route(hierarchy, nodes, topic)
    if structure_only:
        return []

    require(all(allow_restricted or nodes[identity]["visibility"] == "PUBLIC" for identity in route),
            "selected route requires restricted access")
    git_root = git(root, "rev-parse", "--show-toplevel").decode("utf-8").rstrip("\r\n")
    require(Path(git_root).resolve() == root, "fixed sources require the declared Git repository root")
    result = []
    effective_date = today or date.today()
    for identity in route:
        views = nodes[identity]["knowledge_files"]
        full = mode == "cold_start" or (mode == "topic_review" and identity == (topic or hierarchy["active_focus"]))
        selected = [view for view in (VIEWS if full else ("MEMORY",)) if view in views]
        check_scope(root, nodes[identity], selected, effective_date)
        result.extend(views[view]["path"] for view in selected)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--mode", choices=LOAD_MODES, default="cold_start")
    parser.add_argument("--topic", help="optional scope ID in topic_review")
    parser.add_argument("--allow-restricted", action="store_true", help="use only within an authorized local session")
    parser.add_argument("--structure-only", action="store_true", help="inspect declarations without approving or loading views")
    args = parser.parse_args()
    try:
        route = validate(**vars(args))
    except (ValueError, OSError, RuntimeError) as error:
        print(f"HRK_VALIDATION=FAIL ({error})")
        return 1
    print("HRK_VALIDATION=PASS")
    if route is None:
        print("HRK_MODE=LEGACY")
    elif args.structure_only:
        print("HRK_MODE=STRUCTURE_ONLY")
    else:
        print(f"HRK_MODE={args.mode}")
        for path in route:
            print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
