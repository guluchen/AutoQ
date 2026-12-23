"""Export generated SWTA specifications for a paper case, without gate execution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from materialize_2m import decode_order, iter_pack

ROOT = Path(__file__).resolve().parent
REPOSITORY = ROOT.parent.parent
METHODS = ('clean', 'single', 'two', 'two-selector', '2m')


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def dirty_targets(suite, case):
    if suite == 'rq1':
        return [case['target']['qubit']]
    return [f"{case['target_register']}[{i}]" for i in range(case['target_count'])]


def validate_output(destination, count, compact, targets):
    if compact:
        path = destination / 'product-swta.jsonl'
        obtained = []
        for width, row in iter_pack(path):
            mapping = decode_order(row['wire_to_level_runs'], width)
            level = mapping[row['target_wire']] if mapping else row['target_wire']
            if level not in row['fixed_zero_levels']:
                raise ValueError(f'target is missing from the fixed-zero mask: {path}')
            obtained.append(row['target'])
        if obtained != targets or count != len(obtained) * 2:
            raise ValueError(f'incomplete specification pack: {path}')
        return {'checks': count, 'format': 'autoq-product-swta-pack-v1', 'file': path.name,
                'sha256': digest(path)}
    for i in range(1, count + 1):
        directory = destination / f'check-{i}'
        for name in ('pre', 'post'):
            path = directory / f'{name}.swta.json'
            value = json.loads(path.read_text())
            if value['format'] != 'autoq-bounded-swta-v1':
                raise ValueError(f'unexpected SWTA format: {path}')
        if not (directory / 'check.json').is_file():
            raise ValueError(f'missing check metadata: {directory}')
    if (destination / f'check-{count + 1}').exists():
        raise ValueError(f'unexpected additional check: {destination}')
    return {'checks': count, 'format': 'autoq-bounded-swta-v1', 'directories': f'check-1 through check-{count}'}


def export_case(args, suite, case):
    methods = args.method or [m for m in METHODS if suite == 'rq1' or m != 'clean']
    if suite == 'rq2' and 'clean' in methods:
        raise ValueError('RQ2 has dirty-register checks only')
    targets = dirty_targets(suite, case)
    if args.target and (methods != ['2m'] or args.target not in targets):
        raise ValueError('--target requires --method 2m and a target in the manifest')
    qasm = REPOSITORY / case['qasm']
    if digest(qasm) != case['sha256']:
        raise ValueError(f'QASM hash mismatch: {qasm}')
    folder = args.output_dir / suite / 'specifications' / case['id']
    folder.mkdir(parents=True, exist_ok=True)
    index_path = folder / 'index.json'
    index = json.loads(index_path.read_text()) if index_path.exists() else {
        'case': case['id'], 'family': case['family'], 'qasm': case['qasm'], 'sha256': case['sha256'],
        'total_qubits': case['total_qubits'], 'methods': {}}
    if index['sha256'] != case['sha256']:
        raise ValueError(f'existing export has different circuit content: {folder}')
    for method in methods:
        selected = [args.target] if args.target else targets
        count = 2 * len(selected) if method == '2m' else 2 if method == 'two' else 1
        compact = suite == 'rq2' and method == '2m' and not args.target and not args.expanded_2m
        # The target-specific folder is distinct from the whole-register 2m pack.
        name = method if not args.target else f'2m-target-{targets.index(args.target)}'
        out = folder / name
        if out.exists():
            raise FileExistsError(f'export directory already exists: {out}')
        command = [str(args.autoq), 'ancilla', str(qasm),
                   '--clean' if method == 'clean' else '--dirty', ','.join(selected),
                   '--dump-swta', str(out), '--dump-swta-only']
        if method != 'clean':
            command.extend(['--dirty-method', method])
        if compact:
            command.append('--compact-2m')
        subprocess.run(command, check=True, capture_output=True, text=True)
        index['methods'][name] = validate_output(out, count, compact, selected)
        write_json(index_path, index)
        print(f'{case["id"]} {name}: {count} pre/post pairs', flush=True)
    return {'case': case['id'], 'family': case['family'], 'total_qubits': case['total_qubits'],
            'index': str(index_path.relative_to(args.output_dir / suite / 'specifications')),
            'checks': sum(m['checks'] for m in index['methods'].values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--autoq', type=Path, default=REPOSITORY / 'build/cli/autoq')
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--suite', choices=('rq1', 'rq2'))
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--case', help='Exact case ID from the paper inventory.')
    selection.add_argument('--smallest-per-family', action='store_true')
    parser.add_argument('--method', choices=METHODS, action='append')
    parser.add_argument('--target', help='Only these two 2m checks for the given target wire.')
    parser.add_argument('--expanded-2m', action='store_true', help='Write every full 2m JSON pair instead of the compact pack.')
    args = parser.parse_args()
    args.autoq = args.autoq.resolve()
    args.output_dir = args.output_dir.resolve()
    if args.case:
        suite = args.case.split('_', 1)[0]
        if suite not in ('rq1', 'rq2') or args.suite not in (None, suite):
            parser.error('case must be from the selected RQ1 or RQ2 manifest')
    elif args.suite:
        suite = args.suite
    else:
        parser.error('--smallest-per-family requires --suite')
    manifest = json.loads((ROOT / suite / 'manifest.json').read_text())
    if args.case:
        cases = [c for c in manifest['cases'] if c['id'] == args.case]
        if len(cases) != 1:
            parser.error('unknown case ID')
    else:
        families = {}
        for c in sorted(manifest['cases'], key=lambda case: (case['total_qubits'], case['id'])):
            families.setdefault(c['family'], c)
        cases = list(families.values())
    summaries = [export_case(args, suite, c) for c in cases]
    if args.smallest_per_family:
        write_json(args.output_dir / suite / 'specifications' / 'index.json',
                   {'suite': suite, 'selection': 'smallest total qubit count per family',
                    'autoq_binary_sha256': digest(args.autoq), 'cases': summaries})


if __name__ == '__main__':
    main()
