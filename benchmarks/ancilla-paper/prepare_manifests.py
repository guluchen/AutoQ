"""Regenerate the paper-specific inventories from the checked-in source suites."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
REPOSITORY = ROOT.parent.parent
sys.path.insert(0, str(ROOT.parent / 'cav2026-ancilla-safety'))
from compare_full_register import cases, RQ1_COLUMNS, RQ2_COLUMNS


def write_manifest(name, source, entries, obligations=None):
    manifest = {'suite': name, 'source': source, 'case_count': len(entries), 'cases': entries}
    if obligations is not None:
        manifest['measurements_per_case'] = [{'property': prop, 'method': method} for prop, method in obligations]
    (ROOT / name / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


def qasm_entry(case):
    return {'id': case['id'], 'family': case['family'],
            'qasm': str(Path(case['path']).relative_to(REPOSITORY)), 'sha256': case['sha256'],
            'total_qubits': case['total_qubits'], 'gate_count': case['gate_count'], 'modified': case['modified']}


def main():
    source = {'repository': 'https://github.com/veriq-toolkit/Ancilla-Safety',
              'commit': 'dfbc52645fe7381be66392661740e2be3425a4a9',
              'manifest': 'benchmarks/cav2026-ancilla-safety/manifest.json'}
    rq1, rq2 = cases()
    single = [{**qasm_entry(c), 'target': {'qubit': c['targets'][0][0], 'flat_index': c['targets'][0][1]},
               'expected_clean': c['expected_clean'], 'expected_dirty': c['expected_dirty']} for c in rq1]
    multi = []
    for c in rq2:
        start = c['targets'][0][1]
        assert c['targets'] == [[f'anc[{i}]', start+i] for i in range(len(c['targets']))]
        multi.append({**qasm_entry(c), 'target_register': 'anc', 'target_count': len(c['targets']),
                      'target_flat_start': start, 'expected_dirty': c['expected_dirty']})
    write_manifest('rq1', source, single, RQ1_COLUMNS)
    write_manifest('rq2', source, multi, RQ2_COLUMNS)
    fixture_manifest = ROOT.parent / 'popl2026-ancilla-safety/fixtures/manifest.json'
    fixtures = json.loads(fixture_manifest.read_text())
    symbolic = [{'id': c['case'], 'widths': c['widths'], 'targets': c['targets'],
                 'expected_clean': c['expected_clean'], 'expected_dirty': c['expected_dirty'],
                 'fixtures': str((fixture_manifest.parent / c['case']).relative_to(REPOSITORY))}
                for c in fixtures['cases']]
    write_manifest('rq3', {'repository': fixtures['upstream'], 'commit': fixtures['commit'],
                           'manifest': str(fixture_manifest.relative_to(REPOSITORY))}, symbolic)
    print(f'RQ1: {len(single)} circuits; RQ2: {len(multi)} circuits; RQ3: {len(symbolic)} parameterized configurations')


if __name__ == '__main__':
    main()
