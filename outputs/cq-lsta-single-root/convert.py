"""Reindex finite deterministic-per-root benchmark specs and check their CQ languages.

The source snapshot remains available next to each converted spec as .slsta.legacy.
The check compares complete labeled trees, with colors erased and amplitude
expressions retained exactly, under unchanged Constants and Constraints sections.
"""
import argparse
from collections import defaultdict
import csv
from functools import lru_cache
from pathlib import Path
import re

OUT = Path(__file__).resolve().parent
WORKSPACE = OUT.parent.parent
EDGE = re.compile(r"^\[([^,]+),(\d+)\](?:\(([^)]*)\))?\s*->\s*(\S+)$")


class Spec:
    def __init__(self, text):
        header, transitions = re.split(r"(?m)^Transitions\s*$", text, maxsplit=1)
        match = re.search(r"(?m)^Root States(?:[ \t]+(.*))?$", header)
        self.roots = tuple(dict.fromkeys((match[1] or "").split()))
        self.prefix = header[:match.start()]
        split = re.search(r"(?m)^Constraints\s*$", transitions)
        self.suffix = transitions[split.start():] if split else ""
        encoded = transitions[:split.start()] if split else transitions
        self.edges = defaultdict(list)
        for line in encoded.splitlines():
            line = line.split("//",1)[0].strip()
            if not line:
                continue
            parsed=EDGE.fullmatch(line)
            if not parsed:
                raise ValueError(f"Unsupported transition: {line}")
            label, mask, children, state = parsed.groups()
            self.edges[state].append((label, int(mask), tuple(children.split(",")) if children else ()))


def language(spec, intern):
    """Enumerate distinct synchronized runs, sharing repeated color choices."""
    accepted=set()

    def trace(frontier, prefix):
        options=[spec.edges[state] for state in frontier]
        if any(not edges for edges in options):
            return
        if all(len(edges)==1 for edges in options):
            mask=(1<<64)-1
            bundle=[]
            for (edge,) in options:
                mask &= edge[1]
                bundle.append((edge[0],edge[2]))
            bundles=[tuple(bundle)] if mask else []
        else:
            by_color=[]
            for edges in options:
                colors={}
                for label,mask,children in edges:
                    while mask:
                        bit=mask & -mask
                        mask ^= bit
                        if bit in colors:
                            raise ValueError("Overlapping colors at one state")
                        colors[bit]=(label,children)
                by_color.append(colors)
            shared=set.intersection(*(set(colors) for colors in by_color))
            bundles={tuple(colors[bit] for colors in by_color) for bit in shared}
        for bundle in bundles:
            level=dict(zip(frontier,bundle))
            following=tuple(dict.fromkeys(child for _,children in bundle for child in children))
            if following:
                trace(following,prefix+[level])
            else:
                keys={}
                for wave in reversed(prefix+[level]):
                    keys={state:intern(label,tuple(keys[child] for child in children))
                          for state,(label,children) in wave.items()}
                accepted.update(keys.values())

    for root in spec.roots:
        trace((root,),[])
    return accepted


def convert(spec):
    """Split by the stem bits and use synchronized selectors for quantum alternatives."""
    if not all(len(outgoing)==1 for outgoing in spec.edges.values()):
        raise ValueError("Expected one outgoing transition per state in historical multi-root inputs")
    groups=defaultdict(list)
    for root in spec.roots:
        current=root
        store=[]
        while len(spec.edges[current][0][2])==1:
            label, _, (current,) = spec.edges[current][0]
            if label not in ("0","1"):
                raise ValueError(f"Invalid unary label: {label}")
            store.append(int(label))
        groups[tuple(store)].append(current)

    nodes={}
    transitions=[]
    def emit(edges):
        masks=defaultdict(int)
        for label, mask, children in edges:
            masks[label,children] |= mask
        key=tuple(sorted(masks.items()))
        if key not in nodes:
            name=f"s{len(nodes)}"
            nodes[key]=name
            for (label,children), mask in key:
                child_text=f"({','.join(children)})" if children else ""
                transitions.append(f"[{label},{mask}]{child_text} -> {name}")
        return nodes[key]

    @lru_cache(maxsize=None)
    def quantum(states):
        edges=[]
        # Fixed groups at a level are shared by every node of a quantum tree.
        stride=(len(states)+63)//64
        for index,start in enumerate(range(0,len(states),stride)):
            chunk=[spec.edges[state][0] for state in states[start:start+stride]]
            first=chunk[0]
            if any(label!=first[0] or len(children)!=len(first[2]) for label,_,children in chunk):
                raise ValueError("This quantum language exceeds the available selectors at this level")
            children=tuple(quantum(tuple(edge[2][i] for edge in chunk)) for i in range(len(first[2])))
            edges.append((first[0],1<<index,children))
        return emit(edges)

    def stem(entries):
        if not entries[0][0]:
            return quantum(tuple(root for _,roots in entries for root in roots))
        edges=[]
        for bit in (0,1):
            selected=[(store[1:],roots) for store,roots in entries if store[0]==bit]
            if selected:
                edges.append((str(bit),1<<bit,(stem(selected),)))
        return emit(edges)

    root=stem(list(groups.items()))
    result=spec.prefix+f"Root States {root}\nTransitions\n"+"\n".join(transitions)+"\n"
    return result+(spec.suffix if not spec.suffix or spec.suffix.endswith("\n") else spec.suffix+"\n")


def run(apply):
    pending=[]
    results=[]
    for path in sorted(WORKSPACE.rglob("*.slsta")):
        original=path.read_text()
        parsed=Spec(original)
        legacy=path.with_suffix(".slsta.legacy")
        prior=Spec(legacy.read_text()) if legacy.exists() else parsed
        before=len(prior.roots)
        configurations=""
        if before!=1:
            if not parsed.roots:
                raise ValueError(f"{path} has no roots")
            changed=original if legacy.exists() else convert(prior)
            converted=Spec(changed)
            if len(converted.roots)!=1 or (prior.prefix,prior.suffix)!=(converted.prefix,converted.suffix):
                raise ValueError(f"{path} failed shape or constraint validation")
            nodes={}
            def intern(label, children):
                return nodes.setdefault((label,children),len(nodes))
            old_language=language(prior,intern)
            new_language=language(converted,intern)
            if old_language!=new_language:
                raise ValueError(f"{path} changes the CQ language: {len(old_language)} vs {len(new_language)}")
            configurations=len(old_language)
            if not legacy.exists():
                pending.append((path,legacy,original,changed))
        results.append(dict(file=str(path.relative_to(WORKSPACE)), old_roots=before, new_roots=1,
                            checked_cq_configurations=configurations, colors="reindexed" if before!=1 else "unchanged"))
    if pending and not apply:
        raise SystemExit(f"{len(pending)} checked conversions ready. Use --apply to save them.")
    for path,legacy,original,changed in pending:
        legacy.write_text(original)
        temporary=path.with_suffix(".slsta.new")
        temporary.write_text(changed)
        temporary.replace(path)
    with (OUT/"audit.csv").open("w",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(f"{len(results)} single-root specs; {sum(row['old_roots']!=1 for row in results)} reindexed and checked.")


if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("--apply",action="store_true")
    run(args.parse_args().apply)
