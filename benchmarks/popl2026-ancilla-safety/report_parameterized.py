"""Aggregate fresh all-width verification runs and generate a LaTeX table."""

import argparse
import json
from pathlib import Path
from statistics import median


LABELS = {
    "bv": ("BV (phase wire)", "1"),
    "grover-direct-workspace": ("Grover direct (scratch)", "$n-2$"),
    "grover-ccx-workspace": ("Grover CCX (scratch)", "$n-2$"),
    "grover-direct-all": ("Grover direct (all)", "$n-1$"),
    "grover-ccx-all": ("Grover CCX (all)", "$n-1$"),
    "adder-carry-in": ("Adder (carry-in)", "1"),
    "adder-carry-out": ("Adder (carry-out)", "1"),
    "qecc-syndromes": ("QECC (syndromes)", "$n$"),
    "qecc-idle": ("QECC (unused first)", "1"),
    "heisenberg-sweeps": ("Heisenberg (sweeps)", "1"),
    "heisenberg-rewritten": ("Heisenberg (rewritten)", "1"),
}


def yes(value):
    return "Y" if value else "N"


def paper_tables(output, runs):
    """Generate the paper's summary and per-entailment tables from fresh runs."""
    summary = [r"\begin{table}[tb]", r"\centering\small",
               r"\caption{Expected and observed clean and dirty safety and profiling. Times are in milliseconds.}",
               r"\label{tab:parameterized-summary}", r"\begin{tabular}{@{}lcccrrrr@{}}", r"\toprule",
               r"& & & & \multicolumn{2}{c}{Clean} & \multicolumn{2}{c}{Dirty} \\",
               r"\cmidrule(lr){5-6}\cmidrule(lr){7-8}",
               r"Circuit and targets & $m$ & Exp. & Obs. & Exec. & Ent. & Exec. & Ent. \\", r"\midrule"]
    header = [r"\toprule", r"Circuit and targets & Check & Result & Input & Output & Exec. & Ent. \\", r"\midrule"]
    phases = [r"\begingroup\small", r"\begin{longtable}{@{}lccrrrr@{}}",
              r"\caption{Per-entailment SWTA sizes (states/transitions) and times (ms).}\label{tab:parameterized-phases}\\",
              *header, r"\endfirsthead", *header, r"\endhead", r"\bottomrule", r"\endlastfoot"]
    for configs in zip(*runs):
        first = configs[0]
        name, m = LABELS[first['case']]
        expected = f"{yes(first['expected_clean'])}/{yes(first['expected_dirty'])}"
        observed = f"{yes(first['clean'])}/{yes(first['dirty'])}"
        def duration(indices, field):
            return f"{1000 * median(sum(c['checks'][i][field] for i in indices) for c in configs):.3f}"
        summary.append(' & '.join([name, m, expected, observed, duration((0,), 'execute_s'),
                                    duration((0,), 'entailment_s'), duration((1, 2), 'execute_s'),
                                    duration((1, 2), 'entailment_s')]) + r" \\")
        for i, (check, label) in enumerate(zip(first['checks'], ('C', 'Z', 'X'))):
            size = lambda entry: '/'.join(map(str, entry[:2]))
            phases.append(' & '.join([name if i == 0 else '', label, yes(check['holds']),
                                       size(check['input_size']), size(check['output_size']),
                                       duration((i,), 'execute_s'), duration((i,), 'entailment_s')]) + (r" \\*" if i < 2 else r" \\") )
        phases.append(r"\addlinespace[2pt]")
    summary.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    phases.extend([r"\end{longtable}", r"\endgroup"])
    (output / 'parameterized-summary.tex').write_text('\n'.join(summary) + '\n')
    (output / 'parameterized-phases.tex').write_text('\n'.join(phases) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    runs = [json.loads((path / "summary.json").read_text()) for path in args.runs]
    case_ids = [case["case"] for case in runs[0]]
    if any([case["case"] for case in run] != case_ids for run in runs):
        parser.error("all runs must contain the same configurations in the same order")
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    markdown = ["# Parameterized ancilla verification", "",
                ("One measurement per configuration. " if len(runs) == 1 else f"Medians of {len(runs)} measurements. ") + "Y establishes safety for every admitted width. "
                "N establishes the existence of a violation.", "",
                "| Case | Widths | Clean | Z-all | X-all | Dirty | Z states/transitions | X states/transitions | WTT (ms) | Entailment (ms) |",
                "| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |"]
    latex = [r"\begin{table}[tb]", r"\centering", r"\small", r"\setlength{\tabcolsep}{3.5pt}",
             r"\caption{Parameterized verification of the POPL circuit families. Here $n$ is the number of work, data, or spin qubits (operand width for Adder). Y denotes safety for all admitted widths, and N denotes a violated obligation. WTT and entailment times are in milliseconds for the two dirty checks combined.}",
             r"\label{tab:parameterized}", r"\begin{tabular}{llccccrr}", r"\toprule",
             r"Circuit and targets & $m$ & Clean & Z & X & Dirty & WTT & Incl. \\", r"\midrule"]
    aggregate = []
    for cases in zip(*runs):
        first = cases[0]
        clean, basis, plus = first["checks"]
        if any([check["holds"] for check in case["checks"]] != [check["holds"] for check in first["checks"]]
               or (case["clean"], case["dirty"]) != (case["expected_clean"], case["expected_dirty"])
               or not all(check["native_agrees"] for check in case["checks"]) for case in cases):
            parser.error(f"unexpected or inconsistent results for {first['case']}")
        execute = 1000 * median(sum(check["execute_s"] for check in case["checks"][1:]) for case in cases)
        inclusion = 1000 * median(sum(check["entailment_s"] for check in case["checks"][1:]) for case in cases)
        verdicts = [yes(check["holds"]) for check in (clean, basis, plus)] + [yes(first["dirty"])]
        name, count = LABELS[first["case"]]
        latex.append(" & ".join([name, count, *verdicts, f"{execute:.3f}", f"{inclusion:.3f}"]) + r" \\")
        sizes = [f"{check['output_size'][0]}/{check['output_size'][1]}" for check in (basis, plus)]
        markdown.append("| " + " | ".join([first["case"], first["widths"], *verdicts, *sizes,
                                           f"{execute:.3f}", f"{inclusion:.3f}"]) + " |")
        aggregate.append({"case": first["case"], "clean": clean["holds"], "basis": basis["holds"],
                          "plus": plus["holds"], "dirty": first["dirty"], "exec_ms": execute,
                          "entailment_ms": inclusion, "z_size": basis["output_size"], "x_size": plus["output_size"]})
    latex += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    (output / "REPORT.md").write_text("\n".join(markdown) + "\n")
    (output / "parameterized-table.tex").write_text("\n".join(latex) + "\n")
    (output / "comparison.json").write_text(json.dumps(aggregate, indent=2) + "\n")
    paper_tables(output, runs)


if __name__ == "__main__":
    main()
