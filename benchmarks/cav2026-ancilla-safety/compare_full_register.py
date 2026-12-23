"""Reproduce RQ1 (single target) and RQ2 (all designated dirty ancillas)."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import json
from pathlib import Path
import re
import sys
from time import monotonic

from benchmark_runner import MANIFEST, REPOSITORY, digest, measure, metadata, write_json

DIRTY_METHODS = ('autoq-single-p', 'autoq-two', 'autoq-two-selector', 'autoq-2m', 'qcec', 'quokka')
RQ1_COLUMNS = (('clean', 'autoq-clean'), *(('dirty', m) for m in DIRTY_METHODS[:4]),
               ('clean', 'qcec'), ('dirty', 'qcec'), ('clean', 'quokka'), ('dirty', 'quokka'))
RQ2_COLUMNS = tuple(('dirty', method) for method in DIRTY_METHODS)
LABELS = {'autoq-clean': 'AutoQ clean', 'autoq-single-p': 'Single', 'autoq-two': 'Two',
          'autoq-two-selector': 'Two-Sel.', 'autoq-2m': '2m', 'qcec': 'QCEC', 'quokka': 'Quokka#'}


def cases():
    manifest = json.loads(MANIFEST.read_text())
    variants = {case['original_id']: case for case in manifest['rotation_variants']}
    rq1, rq2 = [], []
    for original in manifest['cases']:
        source = variants.get(original['id'], original)
        path = MANIFEST.parent / source['qasm_path']
        sha = source['sha256'] if source is not original else source['source']['sha256']
        if digest(path) != sha:
            raise ValueError(f'Circuit hash mismatch: {path}')
        target = [source['target'], source['target_flat_index']]
        c = dict(id='rq1_' + source['id'], original_id=source['id'], family=source['family'], suite='rq1',
                 total_qubits=source['total_qubits'], gate_count=source['gate_count'], path=str(path), sha256=sha,
                 targets=[target], expected_clean=source['expected_clean'], expected_dirty=source['expected_dirty'],
                 modified=source is not original)
        rq1.append(c)
        if target[0].split('[')[0] != 'anc':
            continue
        # RQ2 includes every circuit with a separate ancilla register.
        text = path.read_text()
        registers = re.findall(r'^qreg\s+(\w+)\[(\d+)\];', text, re.M)
        start = 0
        for name, size in registers:
            if name == 'anc':
                count = int(size)
                break
            start += int(size)
        else:
            raise ValueError(f'No ancilla register in {path}')
        targets = [[f'anc[{i}]', start+i] for i in range(count)]
        used = {int(i) for i in re.findall(r'\banc\[(\d+)\]', re.sub(r'^qreg.*$', '', text, flags=re.M))}
        if target not in targets or used != set(range(count)):
            raise ValueError(f'Unexpected ancilla register in {path}')
        rq2.append({**c, 'id': 'rq2_' + source['id'], 'suite': 'rq2', 'targets': targets,
                    'expected_dirty': 'SAFE' if c['expected_dirty'] == 'SAFE' else 'UNSAFE'})
    if len(rq1) != 57 or len(rq2) != 51 or len({c['family'] for c in rq2}) != 8:
        raise ValueError('Unexpected CAV benchmark inventory.')
    return rq1, rq2


def cell(r):
    status = r.get('status', 'pending')
    if status == 'completed':
        return f'{r["wall_s"]:.6f}' if r['matches_expected'] else 'ERR'
    return {'timeout': 'TO', 'memory_limit': 'MO', 'not_run': 'NR', 'pending': '--'}.get(status, 'ERR')


def report(output, selected, records):
    fields = ('suite', 'family', 'case', 'qubits', 'gates', 'targets', 'property', 'method', 'expected',
              'status', 'binary', 'matches_expected', 'wall_s', 'gate_execution_s', 'inclusion_s', 'sampled_peak_rss_kib')
    counts = Counter()
    with (output / 'measurements.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for c in selected:
            for prop, method in RQ1_COLUMNS if c['suite'] == 'rq1' else RQ2_COLUMNS:
                r = records.get((c['id'], prop, method), {})
                status = r.get('status', 'pending')
                counts[status] += 1
                writer.writerow({**r, 'suite': c['suite'], 'family': c['family'], 'case': c['original_id'],
                                 'qubits': c['total_qubits'], 'gates': c['gate_count'], 'targets': len(c['targets']),
                                 'property': prop, 'method': method, 'expected': c['expected_' + prop], 'status': status})
    write_json(output / 'progress.json', dict(counts))
    for suite, columns in [('rq1', RQ1_COLUMNS), ('rq2', RQ2_COLUMNS)]:
        subset = [c for c in selected if c['suite'] == suite]
        if not subset:
            continue
        headings = ['Family', 'n', 'Gates', 'Target', 'Expected']
        headings += [LABELS[m] + (' C' if p == 'clean' else ' D' if m in ('qcec', 'quokka') else '') for p, m in columns]
        markdown = ['# ' + suite.upper(), '', '| ' + ' | '.join(headings) + ' |', '| ' + ' | '.join(['---'] * len(headings)) + ' |']
        latex = [r'\begin{longtable}{@{}lrrll' + 'r' * len(columns) + '@{}}', r'\toprule',
                 ' & '.join(headings).replace('#', r'\#') + r' \\', r'\midrule', r'\endfirsthead', r'\toprule',
                 ' & '.join(headings).replace('#', r'\#') + r' \\', r'\midrule', r'\endhead', r'\bottomrule', r'\endlastfoot']
        for c in sorted(subset, key=lambda x: (x['family'], x['total_qubits'])):
            expected = '/'.join('S' if c['expected_' + p] == 'SAFE' else 'U' for p in ('clean', 'dirty')) if suite == 'rq1' else c['expected_dirty']
            target = c['targets'][0][0] if suite == 'rq1' else str(len(c['targets']))
            values = [c['family'], str(c['total_qubits']), str(c['gate_count']), target, expected]
            values.extend(cell(records.get((c['id'], p, m), {})) for p, m in columns)
            markdown.append('| ' + ' | '.join(values) + ' |')
            latex.append(' & '.join(values).replace('_', r'\_') + r' \\')
        latex.append(r'\end{longtable}')
        (output / (suite + '.md')).write_text('\n'.join(markdown) + '\n')
        (output / (suite + '.tex')).write_text('\n'.join(latex) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--autoq', type=Path, default=REPOSITORY / 'build/cli/autoq')
    parser.add_argument('--quokka', type=Path)
    parser.add_argument('--gpmc', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--suite', choices=('rq1', 'rq2', 'all'), default='all')
    parser.add_argument('--timeout', type=float, default=600)
    parser.add_argument('--memory-gib', type=float, default=12)
    parser.add_argument('--workers', type=int, default=1,
                        help='Independent jobs, one per physical core on Linux (default: serial).')
    parser.add_argument('--priorities', type=Path,
                        help='JSON mapping case|property|method to predicted wall time for job ordering.')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--smoke', action='store_true', help='One smallest circuit per selected suite.')
    args = parser.parse_args()
    if args.timeout <= 0 or args.memory_gib <= 0 or args.workers <= 0:
        parser.error('Resource limits must be positive.')
    args.autoq = args.autoq.resolve()
    args.quokka = args.quokka.resolve() if args.quokka else None
    args.gpmc = args.gpmc.resolve()
    args.memory_kib = int(args.memory_gib * 1024**2)
    args.repetitions = 1
    args.multi_target_only = args.suite == 'rq2'
    cpus = []
    if args.workers > 1:
        if sys.platform != 'linux':
            parser.error('Physical-core parallel measurements require Linux; use --workers 1 on other platforms.')
        from parallel_runner import ResourceMonitor, physical_cpus
        cpus = physical_cpus()[:args.workers]
        if len(cpus) != args.workers:
            parser.error(f'Only {len(cpus)} permitted physical cores are available.')
        available = int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines()
                             if line.startswith('MemAvailable:')))
        if args.workers * args.memory_kib > available:
            parser.error('The combined worker memory limits exceed currently available RAM; reduce --workers.')
    rq1, rq2 = cases()
    if args.workers == 1:
        rq1.sort(key=lambda c: c['total_qubits'])
        rq2.sort(key=lambda c: (len(c['targets']), c['family']))
    selected = []
    for suite, subset in [('rq1', rq1), ('rq2', rq2)]:
        if args.suite in (suite, 'all'):
            selected.extend(subset[:1] if args.smoke else subset)
    config = metadata(args)
    if config['skipped_methods']:
        parser.error(str(config['skipped_methods']))
    config.update(suite=args.suite, case_ids=[c['id'] for c in selected], driver_sha256=digest(Path(__file__)))
    config.update(workers=args.workers, cpus=cpus,
                  priorities_sha256=digest(args.priorities) if args.priorities else None)
    out = args.output_dir.resolve()
    logs = out / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    meta, history = out / 'metadata.json', out / 'attempts.jsonl'
    if meta.exists() and (not args.resume or json.loads(meta.read_text()) != config):
        parser.error('Resume requires identical configuration and inputs.')
    write_json(meta, config)
    write_json(out / 'cases.json', selected)
    records = {}
    if history.exists():
        for line in history.read_text().splitlines():
            r = json.loads(line)
            records[r['case'], r['property'], r['method']] = r
    report(out, selected, records)
    tasks = [(c, prop, method) for c in selected
             for prop, method in (RQ1_COLUMNS if c['suite'] == 'rq1' else RQ2_COLUMNS)
             if (c['id'], prop, method) not in records]
    if args.priorities:
        priorities = json.loads(args.priorities.read_text())
        tasks.sort(key=lambda task: priorities.get('|'.join((task[0]['id'], *task[1:])), args.timeout),
                   reverse=True)
    print(f'{len(tasks)} remaining measurements; {args.workers} worker(s)', flush=True)
    started = monotonic()
    with history.open('a', buffering=1) as stream:
        def save(record):
            key = record['case'], record['property'], record['method']
            print('END', *key, record['status'], f"{record['wall_s']:.6f}", flush=True)
            records[key] = record
            stream.write(json.dumps(record) + '\n')

        if args.workers == 1:
            for c, prop, method in tasks:
                print('START', c['id'], prop, method, flush=True)
                save(measure(args, c, prop, method, 1, logs))
                report(out, selected, records)
        else:
            with ResourceMonitor(cpus) as monitor, ThreadPoolExecutor(max_workers=args.workers) as pool:
                futures = {pool.submit(measure, args, c, prop, method, 1, logs, timing=monitor.timed_process):
                           (c['id'], prop, method) for c, prop, method in tasks}
                for index, future in enumerate(as_completed(futures), 1):
                    try:
                        save(future.result())
                    except Exception as error:
                        print('ERROR', *futures[future], str(error), file=sys.stderr, flush=True)
                    if index % 10 == 0 or index == len(tasks):
                        report(out, selected, records)
    total = sum(len(RQ1_COLUMNS if c['suite'] == 'rq1' else RQ2_COLUMNS) for c in selected)
    write_json(out / 'campaign-summary.json', {'elapsed_s': monotonic() - started,
                                              'attempted': len(records), 'total': total})
    if len(records) != total:
        raise SystemExit('Some measurements were interrupted by runner errors; use --resume to retry.')


if __name__ == '__main__':
    main()
