"""Factor the REP light-error input by color and check the paper-ops program."""
import argparse
import csv
from collections import defaultdict
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations
from pathlib import Path
import re
import time

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent / "cq-lsta-paper-ops-20261217"
AUDIT = HERE.parent / "cq-lsta-single-root" / "convert.py"


def load(path, name):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


paper = load(PAPER / "run.py", "paper_runs")
audit = load(AUDIT, "slsta_audit")
scale = load(HERE.parent / "cq-lsta-scale-20261217" / "run.py", "scale_helpers")


def factored_pre(qubits, bits, _initial):
    n = qubits // 2
    bound = (n - 1) // 2
    states = {}
    lines = []

    def node(label, alternatives):
        by_children = defaultdict(int)
        for mask, children in alternatives:
            by_children[children] |= mask
        key = (label, tuple(sorted(by_children.items())))
        if key not in states:
            state = f"s{len(states)}"
            states[key] = state
            for children, mask in key[1]:
                args = f"({','.join(children)})" if children else ""
                lines.append(f"[{label},{mask}]{args} -> {state}")
        return states[key]

    @lru_cache(None)
    def zero(depth):
        if depth == qubits:
            return node(0, [(1, ())])
        child = zero(depth + 1)
        # The same data-layer selector also runs through off-support subtrees.
        return node(depth + 1, [(3 if depth < n else 1, (child, child))])

    @lru_cache(None)
    def clean_ancillas(depth):
        if depth == qubits:
            return node(1, [(1, ())])
        return node(depth + 1, [(1, (clean_ancillas(depth + 1), zero(depth + 1)))])

    @lru_cache(None)
    def live(depth, weight, logical):
        if depth == n:
            children = [zero(depth + 1)] * 2
            children[logical] = clean_ancillas(depth + 1)
            return node(depth + 1, [(1, tuple(children))])
        alternatives = []
        for error in (0, 1):
            if weight + error <= bound:
                children = [zero(depth + 1)] * 2
                children[logical ^ error] = live(depth + 1, weight + error, logical)
                alternatives.append((1 << error, tuple(children)))
        return node(depth + 1, alternatives)

    root = node(1, [(1 << e, (live(1, e, e), live(1, e, 1 ^ e)))
                    for e in (0,1) if e <= bound])
    for _ in range(bits):
        root = node(0, [(1, (root,))])
    return f"Root States {root}\nTransitions\n" + "\n".join(lines) + "\n"


def match_data_colors(text, n):
    # All data-prefix choices get the same symbolic target ray, including zero.
    return re.sub(r"(?m)^\[(\d+),1\](?=\()", lambda match:
                  f"[{match[1]},3]" if int(match[1]) <= n else match[0], text)


def sparse_rep_post(qubits, targets, allow_zero):
    # REP's expected ray has equal amplitudes on two basis states. A free
    # scalar on those leaves also accepts the zero projection.
    assert allow_zero and len(targets) == 1 and set(targets[0].values()) == {1}
    return scale.sparse_slsta_text(qubits, [((), {index: "a" for index in targets[0]})])


def check_spec(n, bits, pre, post, original_pre, original_post):
    canonical = {}

    def intern(label, children):
        return canonical.setdefault((str(label), children), len(canonical))

    @lru_cache(None)
    def tree(depth, support):
        if depth == 2*n:
            return intern(int(bool(support)), ())
        left = tuple(index >> 1 for index in support if not index & 1)
        right = tuple(index >> 1 for index in support if index & 1)
        return intern(depth + 1, (tree(depth+1, left), tree(depth+1, right)))

    expected = set()
    for weight in range((n-1)//2 + 1):
        for error in combinations(range(n), weight):
            mask = sum(1<<index for index in error)
            top = tree(0, tuple(sorted((mask, mask^((1<<(n+1))-1)))))
            for _ in range(bits):
                top = intern(0, (top,))
            expected.add(top)
    actual = audit.language(audit.Spec(pre), intern)
    assert len(actual) == 1<<(n-1) and actual == expected
    if original_pre is not None:
        assert audit.language(audit.Spec(original_pre), intern) == actual
    assert audit.language(audit.Spec(original_post), intern) == audit.language(audit.Spec(post), intern)
    return len(actual)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sizes", nargs="*", type=int, default=(3, 5))
    parser.add_argument("--positive-only", action="store_true", help="Run the correct decoder only")
    parser.add_argument("--stop-on-limit", action="store_true", help="Stop at the first time or memory limit")
    args = parser.parse_args()
    bases = {(case["n"]//2, case["expected"]): case for case in paper.archived_cases()
             if case["family"]=="LF-REP"}
    columns=("n","variant","verdict","expected","seconds","input_configurations",
             "qubits","classical_bits","peak_rss_mib","stage","generation_seconds",
             "pre_file_states","pre_file_transitions","pre_states","pre_transitions",
             "post_states","post_transitions","before_inclusion_states","before_inclusion_transitions",
             "enumerated_pre_file_states","enumerated_pre_file_transitions",
             "enumerated_pre_states","enumerated_pre_transitions","enumerated_seconds")
    old = {(row["variant"]): row for row in csv.DictReader((PAPER/"results.csv").open())
           if row["family"]=="LF-REP"}
    rows = []
    results = HERE/"results.csv"
    if results.exists():
        rows=list(csv.DictReader(results.open(newline="")))
    for n in args.sizes:
        if n<3 or n%2==0:
            parser.error("Use odd REP sizes n >= 3")
        for verdict in (("OK",) if args.positive_only else ("OK","failed")):
            started = time.perf_counter()
            variant=f"n{n}-{'good' if verdict=='OK' else 'threshold-plus-one'}"
            case=bases.get((n,verdict))
            if case is None:
                case=dict(bases[5,verdict], n=2*n, width=n-1, variant=variant,
                          initial=[], target=[((),{0:1,(1<<(n+1))-1:1})])
            qubits, bits, pre, qasm, base_post, _=paper.revised(
                case, pre_builder=factored_pre, post_builder=sparse_rep_post)
            post = match_data_colors(base_post, n)
            source=PAPER/"runs"/"LF-REP"/variant/"pre.slsta"
            count = check_spec(n,bits,pre,post,source.read_text() if source.exists() else None,base_post)
            directory=HERE/"runs"/variant
            directory.mkdir(parents=True,exist_ok=True)
            paths=[directory/name for name in ("pre.slsta","program.qasm","post.slsta")]
            for path,text in zip(paths,(pre,qasm,post)):
                path.write_text(text)
            print(f"{variant}: exact uncolored input language, {count} configurations",flush=True)
            generation = time.perf_counter() - started
            log_path = directory / "output.txt"
            result,code,elapsed,peak=scale.run_with_limits([paper.old.CLI,"ver","--slsta-sizes",*paths],log_path)
            log=log_path.read_text()
            if result is None:
                result=("error" if code else "OK" if "verification process [OK]" in log
                        else "failed" if "verification process [failed]" in log else "unknown")
            row=dict(n=n,variant=variant,verdict=result,expected=verdict,seconds=f"{elapsed:.4f}",
                     input_configurations=count,qubits=qubits,classical_bits=bits,
                     peak_rss_mib=f"{peak:.1f}",generation_seconds=f"{generation:.4f}")
            for stage,states,transitions in paper.old.SIZE_LINE.findall(log):
                if stage in ("pre_file","pre","post","before_inclusion"):
                    row[f"{stage}_states"]=states
                    row[f"{stage}_transitions"]=transitions
            row["stage"] = ("inclusion reached" if "before_inclusion_states" in row else
                            "execution reached" if "pre_states" in row and "post_states" in row else "loading")
            for key in ("pre_file_states","pre_file_transitions","pre_states","pre_transitions","seconds"):
                if variant in old:
                    row[f"enumerated_{key}"]=old[variant][key]
            rows=[r for r in rows if r["variant"]!=variant]+[row]
            with results.open("w",newline="") as handle:
                writer=csv.DictWriter(handle,fieldnames=columns)
                writer.writeheader()
                writer.writerows(rows)
            print(f"{variant}: {result} in {elapsed:.4f}s, pre {row.get('pre_states','–')}/{row.get('pre_transitions','–')}",flush=True)
            if result in ("timeout", "rss_limit") and args.stop_on_limit:
                return
            if result not in (verdict, "timeout", "rss_limit"):
                raise RuntimeError(log)


if __name__=="__main__":
    main()
