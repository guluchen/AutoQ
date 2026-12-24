"""Regenerate the LaTeX tables and vector plots from archived or new native results."""
import argparse
from collections import Counter
from pathlib import Path
import csv

NATIVE = Path(__file__).resolve().parent / "PrePostComparison"

def load(name):
    with (args.input / name).open(newline="") as f:
        return {row["case"]: row for row in csv.DictReader(f)}

def write(name, lines):
    (ROOT / name).write_text("\n".join(lines) + "\n")

def integer(value):
    return f"{int(value):,}".replace(",", r"{,}")

def elapsed(row, tool):
    value = row.get(tool + "_ms") or row.get(tool + "_wall_ms")
    return f"{float(value):,.3f}".replace(",",r"{,}") if value else "--"

def pair(row, name):
    return integer(row[f"autoq_{name}_states"]) + "/" + integer(row[f"autoq_{name}_transitions"])

def coverage():
    lines = [r"\begin{table}[!htbp]",r"\centering\small",
      r"\caption{Outcomes by group. AutoQ columns give accepted, rejected and diagnostic cases. Irene columns give equivalent, inequivalent and unresolved cases. HQbricks columns give proved, unproved and other outcomes. The last category includes unsupported operations and resource limits. Guided runs are excluded.}",
      r"\label{tab:exp-coverage}",r"\begin{tabular}{@{}lrrrrrrrrrr@{}}",r"\toprule",
      r"& & \multicolumn{3}{c}{AutoQ} & \multicolumn{3}{c}{Irene} & \multicolumn{3}{c}{HQbricks} \\",
      r"\cmidrule(lr){3-5}\cmidrule(lr){6-8}\cmidrule(l){9-11}",
      r"Group & $N$ & OK & Fail & Diag. & EQ & NEQ & Other & Proved & Open & Other \\",r"\midrule"]
    groups = [("Core", "suite"), ("Factored REP", "factored"), ("Scaling", "scaling"),
              ("Examples", "examples"), ("Local total", "all"), ("Published", "published")]
    for title, group in groups:
        subset = list(paper.values()) if group == "published" else [
            row for row in local.values() if row["group"] == group or group=="all"]
        a = Counter(row["autoq_status"] for row in subset)
        h = Counter(row["hq_status"] for row in subset)
        i = Counter(row.get("irene_status") for row in subset)
        n = len(subset)
        it = [i["eq"],i["neq"],n-i["eq"]-i["neq"]] if group!="published" else ["--"]*3
        data = [title,n,a["OK"],a["failed"],a["error"],*it,h["proved"],h["no-proof"],n-h["proved"]-h["no-proof"]]
        if group in ("all","published"):
            lines.append(r"\midrule")
        lines.append(" & ".join(map(str,data))+r" \\")
    lines += [r"\bottomrule",r"\end{tabular}",r"\end{table}"]
    write("experiment-coverage.tex",lines)

def scaling_tables():
    lines = [r"\begin{table}[!htbp]",r"\centering\small",
        r"\caption{Factored LF-REP with the correct decoder. Each size is the number of states followed by the number of transitions. The precondition and postcondition are the loaded sLSTAs. The final column gives AutoQ's peak resident memory.}",
        r"\label{tab:exp-rep}",r"\begin{tabular}{@{}rrrrrrr@{}}",r"\toprule",
        r"$n$ & Errors & Precondition & Postcondition & Before inclusion & Time (ms) & MiB \\",r"\midrule"]
    for n in (3,5,7,9,11,13):
        row = local[f"LF-REP/factored-n{n}-good"]
        values = [str(n),integer(2**(n-1))]
        values.extend(pair(row, key) if row.get("autoq_"+key+"_states") else "--"
                      for key in ("pre", "post", "before_inclusion"))
        values.extend([elapsed(row,"autoq"),f"{float(row['autoq_rss_mib']):.1f}"])
        lines.append(" & ".join(values)+r" \\")
    lines += [r"\bottomrule",r"\end{tabular}",r"\end{table}"]
    write("experiment-rep.tex",lines)

def plots():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.ticker import LogLocator
    plt.rcParams.update({"font.size":9,"axes.labelsize":9,"xtick.labelsize":8,
        "ytick.labelsize":8,"legend.fontsize":8,"pdf.fonttype":42,"axes.spines.right":False,
        "axes.spines.top":False,"axes.edgecolor":"#52636e","axes.linewidth":.7,
        "legend.frameon":False,"figure.facecolor":"white"})
    blue,orange,green,purple = "#174979","#c35722","#147661","#654e91"
    def style(ax,x,ylab,log=True):
        ax.set_xticks(x)
        ax.set_xlabel("Data qubits")
        ax.set_ylabel(ylab)
        ax.set_axisbelow(True)
        if log:
            ax.set_yscale("log")
            ax.yaxis.set_major_locator(LogLocator(base=10,numticks=9))
        ax.grid(axis="y",color="#dce2e5",linewidth=.6)
        ax.tick_params(axis="both",length=3,width=.6)
    def curve(ax,x,y,label,color,marker,ls="-"):
        ax.plot(x,y,marker=marker,lw=1.6,ms=4.5,label=label,color=color,linestyle=ls)
    def save(fig,name):
        fig.savefig(ROOT/"figures"/(name+".pdf"),bbox_inches="tight",pad_inches=.025,
                    metadata={"CreationDate":None,"ModDate":None})
        plt.close(fig)
    ns = [3,5,7,9,11,13]
    rep = [local[f"LF-REP/factored-n{n}-good"] for n in ns]
    fig, (left,right) = plt.subplots(1,2,figsize=(7.2,3.05),layout="constrained")
    style(left,ns,"Verification time (ms)")
    for tool,label,color,marker in [("autoq","AutoQ",blue,"o"),("irene","Irene",green,"s"),("hq","HQbricks",orange,"D")]:
        points = [(n,float(r[tool+"_ms"])) for n,r in zip(ns,rep) if r[tool+"_status"] in ("OK","eq","proved")]
        if points:
            curve(left,*zip(*points),label,color,marker)
        timeouts = [n for n,r in zip(ns,rep) if r[tool+"_status"] == "timeout"]
        if timeouts:
            left.plot(timeouts,[60000]*len(timeouts),marker="^",ms=6,linestyle="none",
                      markerfacecolor="none",markeredgecolor=color)
    left.axhline(60000,color="#6d7880",lw=.8,ls=":")
    left.annotate("60 s limit",xy=(3,60000),xytext=(0,-10),textcoords="offset points",fontsize=8)
    left.set_ylim(.055,145000)
    left.legend(loc="lower right")
    style(right,ns,"Share of core time (%)",False)
    right.set_ylim(0,100)
    right.set_yticks(range(0,101,20))
    gate = np.array([float(r.get("autoq_gates_pct") or "nan") for r in rep])
    meas = np.array([float(r.get("autoq_measurement_pct") or "nan") for r in rep])
    incl = np.array([float(r.get("autoq_inclusion_pct") or "nan") for r in rep])
    rest = 100-gate-meas-incl
    offset = np.zeros(len(ns))
    for values,label,color in [(incl,"Inclusion",purple),(gate,"Gates",blue),(meas,"Measurements",green),(rest,"Other", "#c3cdd4")]:
        right.bar(ns,values,bottom=offset,color=color,width=1.45,label=label)
        offset += values
    right.legend(loc="lower center",bbox_to_anchor=(.5,1.01),ncol=2,columnspacing=1.1)
    save(fig,"repetition")
    ns=[8,12,16,20,24,26,28]
    ghz=[local[f"LF-GHZ/scale-n{n}"] for n in ns]
    fig,(left,right)=plt.subplots(1,2,figsize=(7.2,2.9),layout="constrained")
    style(left,ns,"AutoQ time (ms)")
    for field,label,color,marker,ls in [("ms","Core",blue,"o","-"),("execution_ms","Execution",green,"s","--"),
                                      ("inclusion_ms","Inclusion",orange,"D","-")]:
        curve(left,ns,[float(r.get("autoq_"+field) or "nan") for r in ghz],label,color,marker,ls)
    left.legend(loc="upper left")
    style(right,ns,"Count")
    curve(right,ns,[float(r.get("autoq_before_inclusion_states") or "nan") for r in ghz],"States before inclusion",blue,"o")
    curve(right,ns,[2**(n//2-1) for n in ns],"Measurement records",orange,"s")
    right.legend(loc="upper left")
    save(fig,"ghz")

def detail_row(row, name, published):
    def cell(tool):
        status = row.get(tool+"_status","")
        if not status:
            return "--"
        code = {"OK":"P","failed":"F","error":"D","eq":"E","neq":"N","unknown":"?","proved":"P",
                "no-proof":"U","timeout":"T","unsupported":"X","memory_limit":"M"}[status]
        if status in ("timeout","memory_limit"):
            return code
        ms = elapsed(row,tool)
        return code if ms=="--" else code+"~"+ms
    safe = name.replace("_",r"\_")
    if published:
        name = safe.replace("qubit-reuse-random-clifford-t-","reuse-").replace("hqbricks-","HQ-")
        name = name.replace("teleportation-","tele-").replace("repetition-qec-","QEC-")
        name = name.replace("remote-cnot-","CNOT-").replace("dynamic-ghz8-","GHZ8-")
        name = name.replace("magic-ty-","TY-").replace("logical-t-","T-")
        name = name.replace("caqr-generated-","CaQR-").replace("caqr-committed-","CaQR-c-")
        name = name.replace("wrong-backward-parity","wrong-parity").replace("missing-deep-phase","missing-phase")
        name = name.replace("reuse-overwritten-history","overwritten").replace("wrong-feedforward","wrong-feedback")
        name = name.replace("chain-pauli-frame","chain-frame").replace("gate-tele-","gate-")
        name = name.replace("qubit-reuse","reuse").replace("single-bit-flip","single-flip")
        key = [name,row["inputs"]]
    else:
        key = [safe]
    size = pair(row,"before_inclusion") if row.get("autoq_before_inclusion_states") else "--"
    values = key+[size,cell("autoq"),cell("hq"),cell("hq_guided")]
    if not published:
        values.append(cell("irene"))
    return " & ".join(values)+r" \\"

def details():
    lines = [r"\section{Per-case measurements}\label{app:experiments}",
      r"Time is in milliseconds. The size is the number of AutoQ states and transitions immediately before inclusion. P denotes a successful proof, F failed inclusion, and D an expected diagnostic. E and N denote equivalence and inequivalence. U denotes an unproved assertion, ? an inconclusive comparison, X an unsupported operation, T a timeout, and M a memory limit. A dash denotes a configuration without a run. Times for diagnostics are wall times. The CSV files retain wall times for resource-limited runs and the complete program identifiers.",
      r"\par\smallskip The first table uses short names. The source families are teleportation (tele), repetition-code recovery (QEC), remote controlled-NOT (CNOT), logical $T$ (T), magic-state injection (TY), dynamic GHZ (GHZ8), Qubit Reuse (reuse), CaQR, and the two HQbricks families (HQ). The input count refers to the AutoQ precondition. The guided column reports a separate HQbricks run with checked substitutions.",
      r"\begin{center}\small\setlength{\tabcolsep}{5pt}\renewcommand{\arraystretch}{1.08}",
      r"\begin{tabular}{@{}lrrrrr@{}}\toprule",
      r"Published case & Inputs & Size & AutoQ & HQbricks & Guided \\ \midrule"]
    for name,row in sorted(paper.items()):
        lines.append(detail_row(row,name,True))
    lines += [r"\bottomrule\end{tabular}\end{center}",r"\clearpage",
      r"\subsection{Local core cases}",
      r"\begin{center}\small\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.05}",
      r"\begin{tabular}{@{}lrrrrr@{}}\toprule",r"Case & Size & AutoQ & HQbricks & Guided & Irene \\ \midrule"]
    for name,row in sorted(local.items()):
        if row["group"]=="suite":
            lines.append(detail_row(row,name,False))
    lines += [r"\bottomrule\end{tabular}\end{center}",r"\clearpage",
      r"\subsection{Factored inputs, scaling cases, and language tests}",
      r"\begin{center}\small\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.1}",
      r"\begin{tabular}{@{}lrrrrr@{}}\toprule",r"Case & Size & AutoQ & HQbricks & Guided & Irene \\ \midrule"]
    for group in ("factored","scaling","examples"):
        if group!="factored":
            lines.append(r"\midrule")
        for name,row in sorted(local.items()):
            if row["group"]==group:
                lines.append(detail_row(row,name,False))
    lines += [r"\bottomrule\end{tabular}\end{center}"]
    write("experiment-appendix.tex",lines)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--input", type=Path, default=NATIVE)
    args = parser.parse_args()
    local = load("family-results.csv")
    paper = load("paper-results.csv")
    if len(local) != 75 or len(paper) != 35:
        raise ValueError("Expected 75 local and 35 paper cases")
    ROOT = args.output
    (ROOT / "figures").mkdir(parents=True)
    coverage()
    scaling_tables()
    plots()
    details()
