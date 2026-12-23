"""Run each parameterized configuration once, with a common resource budget."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'cav2026-ancilla-safety'))
from benchmark_runner import digest, timed_process, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--qflow-root', type=Path, default=HERE / 'qflow')
    parser.add_argument('--timeout', type=float, default=600)
    parser.add_argument('--memory-gib', type=float, default=12)
    parser.add_argument('--case', action='append')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    if args.timeout <= 0 or args.memory_gib <= 0:
        parser.error('Resource limits must be positive.')
    manifest = json.loads((HERE / 'fixtures/manifest.json').read_text())
    cases = [c['case'] for c in manifest['cases']]
    if args.case:
        if set(args.case) - set(cases):
            parser.error('Unknown parameterized configuration.')
        cases = [c for c in cases if c in args.case]
    args.memory_kib = int(args.memory_gib * 1024**2)
    args.quokka = None
    out = args.output_dir.resolve()
    logs = out / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    qflow = args.qflow_root.resolve()
    config = dict(cases=cases, timeout_s=args.timeout, rss_kib=args.memory_kib, repetitions=1,
                  verifier_sha256=digest(HERE / 'verify_parameterized.py'), runner_sha256=digest(qflow / '.autoq/qflow'))
    meta = out / 'metadata.json'
    history = out / 'timings.json'
    if meta.exists() and (not args.resume or json.loads(meta.read_text()) != config):
        parser.error('Resume requires identical configurations, tools and resource limits.')
    write_json(meta, config)
    timings = json.loads(history.read_text()) if history.exists() else []
    completed = {r['case'] for r in timings}
    for case in cases:
        if case in completed:
            continue
        command = [sys.executable, '-B', str(HERE / 'verify_parameterized.py'), '--qflow-root', str(qflow),
                   '--output-dir', str(out / case), '--case', case]
        wall, code, state = timed_process(command, args, logs / (case + '.out'), logs / (case + '.err'))
        status = state['cap'] or ('completed' if code == 0 else 'error')
        timings.append(dict(case=case, status=status, wall_s=wall, sampled_peak_rss_kib=state['peak'], exit_code=code))
        print(case, status, f'{wall:.6f}s', flush=True)
        write_json(history, timings)
    summary = []
    for r in timings:
        if r['status'] == 'completed':
            rows = json.loads((out / r['case'] / 'summary.json').read_text())
            assert len(rows) == 1 and rows[0]['case'] == r['case']
            summary.extend(rows)
    write_json(out / 'summary.json', summary)
    if summary:
        subprocess.run([sys.executable, '-B', str(HERE / 'report_parameterized.py'),
                        '--output-dir', str(out), str(out)], check=True)


if __name__ == '__main__':
    main()
