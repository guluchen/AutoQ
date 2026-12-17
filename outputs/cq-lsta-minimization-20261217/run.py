"""Reduce layered .slsta specifications without changing their colored language."""
import csv
from functools import lru_cache
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time

OUT = Path(__file__).resolve().parent
WORKSPACE = OUT.parents[1]
CLI = Path(os.environ.get("AUTOQ", WORKSPACE / "build/cli/autoq")).resolve()
helper_spec = importlib.util.spec_from_file_location(
    "slsta_spec", WORKSPACE / "outputs/cq-lsta-single-root/convert.py")
helper = importlib.util.module_from_spec(helper_spec)
helper_spec.loader.exec_module(helper)
Spec = helper.Spec
SIZE = re.compile(r"^SLSTA_SIZE (pre|post) states=(\d+) transitions=(\d+)$", re.MULTILINE)


def size(spec):
    states = set(spec.roots)
    transitions = 0
    for state, edges in spec.edges.items():
        states.add(state)
        for _, _, children in edges:
            states.update(children)
            transitions += 1
    return len(states), transitions


def live_colors(spec):
    """Find the transition colors that occur in a complete synchronized run."""
    live = {}

    @lru_cache(maxsize=None)
    def choices(state):
        by_color = {}
        for edge in spec.edges.get(state, ()):
            mask = edge[1]
            while mask:
                bit = mask & -mask
                mask ^= bit
                if bit in by_color:
                    raise ValueError(f"Overlapping colors at state {state}")
                by_color[bit] = edge
        return by_color

    @lru_cache(maxsize=None)
    def accepting(frontier):
        options = [choices(state) for state in frontier]
        bundles = {}
        for color in set.intersection(*(set(c) for c in options)):
            bundle = tuple(c[color] for c in options)
            bundles[bundle] = bundles.get(bundle, 0) | color
        can_finish = False
        for bundle, colors in bundles.items():
            children = tuple(sorted({child for _, _, args in bundle for child in args}))
            if children and not accepting(children):
                continue
            can_finish = True
            for state, edge in zip(frontier, bundle):
                key = (state, edge)
                live[key] = live.get(key, 0) | colors
        return can_finish

    if not accepting(spec.roots):
        raise ValueError("The specification has no complete synchronized run")
    return live


def reduce(spec):
    """Prune unused colors, then intern equal signatures at the same level."""
    if len(spec.roots) != 1:
        raise ValueError("Expected exactly one root")
    depth_for = {}
    representative = {}
    signatures = {}
    canonical = []
    ranks = {}
    colors = live_colors(spec)

    def visit(state, depth):
        if state in depth_for:
            if depth_for[state] != depth:
                raise ValueError(f"State appears at different levels: {state}")
            return representative[state]
        depth_for[state] = depth
        mask_by_transition = {}
        for edge in spec.edges.get(state, ()):
            label, _, children = edge
            mask = colors.get((state, edge), 0)
            if not mask:
                continue
            rank = len(children)
            if ranks.setdefault(depth, rank) != rank:
                raise ValueError(f"Mixed ranks at level {depth}")
            children = tuple(visit(c, depth+1) for c in children)
            if None not in children:
                key = (label, children)
                mask_by_transition[key] = mask_by_transition.get(key, 0) | mask
        if not mask_by_transition:
            representative[state] = None
            return None
        signature = tuple(sorted(mask_by_transition.items()))
        key = (depth, signature)
        if key not in signatures:
            signatures[key] = len(canonical)
            canonical.append(signature)
        representative[state] = signatures[key]
        return representative[state]

    root = visit(spec.roots[0], 0)
    if root is None:
        raise ValueError("No structurally productive root")

    # Some productive subtrees may only have occurred under deleted edges.
    reachable = set()
    pending = [root]
    while pending:
        state = pending.pop()
        if state in reachable:
            continue
        reachable.add(state)
        for (_, children), _ in canonical[state]:
            pending.extend(children)
    # Keep the root as s0 and order the remaining states deterministically.
    states = [root, *sorted(reachable - {root})]
    names = {state: f"s{i}" for i, state in enumerate(states)}
    lines = [spec.prefix + "Root States s0", "Transitions"]
    for state in states:
        for (label, children), mask in canonical[state]:
            args = f"({','.join(names[c] for c in children)})" if children else ""
            lines.append(f"[{label},{mask}]{args} -> {names[state]}")
    dimensions = (sum(rank == 1 for rank in ranks.values()), sum(rank == 2 for rank in ranks.values()))
    result = "\n".join(lines) + "\n" + spec.suffix
    return result, dimensions


def equivalent(original, reduced, identity):
    """Check same-color inclusion in both directions with the regular verifier."""
    sizes = []
    for pre, post in ((original, reduced), (reduced, original)):
        result = subprocess.run([CLI, "ver", "--slsta-sizes", str(pre), str(identity), str(post)],
                                capture_output=True, text=True, timeout=60)
        output = result.stdout + result.stderr
        if result.returncode != 0 or "verification process [OK]" not in output:
            raise RuntimeError(f"Equivalence check failed:\n{pre}\n{post}\n{output}")
        sizes.append({kind: (int(states), int(transitions)) for kind,states,transitions in SIZE.findall(output)})
    assert sizes[0]["pre"] == sizes[1]["post"] and sizes[0]["post"] == sizes[1]["pre"]
    return sizes[0]["pre"], sizes[0]["post"]


def main():
    files = sorted(path for path in WORKSPACE.rglob("*.slsta") if OUT not in path.parents)
    rows = []
    with TemporaryDirectory(prefix="autoq-slsta-min-check-") as tmp:
        for source in files:
            relative = source.relative_to(WORKSPACE)
            spec = Spec(source.read_text())
            before_states, before_transitions = size(spec)
            start = time.perf_counter()
            text, (m, n) = reduce(spec)
            elapsed = time.perf_counter() - start
            reduced = Spec(text)
            after_states, after_transitions = size(reduced)
            assert len(reduced.roots) == 1
            assert (spec.prefix, spec.suffix) == (reduced.prefix, reduced.suffix)
            assert after_states <= before_states and after_transitions <= before_transitions
            destination = OUT / "specs" / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(text)
            identity = Path(tmp) / f"identity-{m}-{n}.qasm"
            if not identity.exists():
                identity.write_text(f"OPENQASM 3;\nqubit[{n}] q;\n" + (f"bit[{m}] c;\n" if m else ""))
            start = time.perf_counter()
            loaded_before, loaded_after = equivalent(source, destination, identity)
            rows.append(dict(file=str(relative), minimized=str(destination.relative_to(OUT)),
                             kind=relative.stem, states_before=before_states, states_after=after_states,
                             transitions_before=before_transitions, transitions_after=after_transitions,
                             states_saved=before_states-after_states,
                             transitions_saved=before_transitions-after_transitions,
                             loaded_states_before=loaded_before[0], loaded_states_after=loaded_after[0],
                             loaded_transitions_before=loaded_before[1], loaded_transitions_after=loaded_after[1],
                             reduction_seconds=round(elapsed,6),
                             validation_seconds=round(time.perf_counter()-start,6),
                             same_color_both_directions="OK"))
    with (OUT / "results.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    groups = {"all": rows, "paper_ops": [r for r in rows if "/cq-lsta-paper-ops-20261217/" in r["file"]]}
    summary = {}
    for name, entries in groups.items():
        summary[name] = dict(files=len(entries), changed=sum(bool(r["states_saved"] or r["transitions_saved"]) for r in entries))
        for key in ("states_before","states_after","transitions_before","transitions_after"):
            summary[name][key] = sum(r[key] for r in entries)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
