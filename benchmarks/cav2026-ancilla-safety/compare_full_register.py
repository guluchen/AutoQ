"""Reproduce RQ1 (single target) and RQ2 (all designated dirty ancillas)."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

from benchmark_runner import MANIFEST, REPOSITORY, digest, measure, metadata, write_json

DIRTY_METHODS = ('autoq-single-p', 'autoq-two', 'autoq-two-selector', 'autoq-2m', 'qcec', 'quokka')
RQ1_COLUMNS = (('clean', 'autoq-clean'), *(('dirty', m) for m in DIRTY_METHODS[:4]),
               ('clean', 'qcec'), ('dirty', 'qcec'), ('clean', 'quokka'), ('dirty', 'quokka'))
RQ2_COLUMNS = tuple(('dirty', method) for method in DIRTY_METHODS)
LIMITS = {'timeout', 'memory_limit'}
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
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--smoke', action='store_true', help='One smallest circuit per selected suite.')
    args = parser.parse_args()
    if args.timeout <= 0 or args.memory_gib <= 0:
        parser.error('Resource limits must be positive.')
    args.autoq = args.autoq.resolve()
    args.quokka = args.quokka.resolve() if args.quokka else None
    args.gpmc = args.gpmc.resolve()
    args.memory_kib = int(args.memory_gib * 1024**2)
    args.repetitions = 1
    args.multi_target_only = args.suite == 'rq2'
    rq1, rq2 = cases()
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
    stopped = set()
    report(out, selected, records)
    with history.open('a', buffering=1) as stream:
        for c in selected:
            for prop, method in RQ1_COLUMNS if c['suite'] == 'rq1' else RQ2_COLUMNS:
                key = c['id'], prop, method
                family_method = c['family'], method
                if key in records:
                    if c['suite'] == 'rq2' and records[key]['status'] in LIMITS:
                        stopped.add(family_method)
                    continue
                if c['suite'] == 'rq2' and family_method in stopped:
                    r = dict(case=c['id'], property=prop, method=method, status='not_run')
                else:
                    print('START', *key, flush=True)
                    r = measure(args, c, prop, method, 1, logs)
                    print('END', *key, r['status'], f"{r['wall_s']:.6f}", flush=True)
                    if c['suite'] == 'rq2' and r['status'] in LIMITS:
                        stopped.add(family_method)
                records[key] = r
                stream.write(json.dumps(r) + '\n')
                report(out, selected, records)


if __name__ == '__main__':
    main()
