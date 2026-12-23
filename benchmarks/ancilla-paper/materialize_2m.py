"""Expand an exact compact 2m product SWTA pack into the native export format."""
import argparse
import json
from pathlib import Path


def decode_order(runs, width):
    if not runs:
        return []
    order = [start + step * i for start, step, count in runs for i in range(count)]
    if len(order) != width or set(order) != set(range(width)):
        raise ValueError('invalid wire permutation in compact 2m pack')
    return order


def product_swta(width, fixed_zero_levels, postcondition):
    """State numbering and transition construction match make_specification()."""
    fixed = set(fixed_zero_levels)
    if not fixed or any(level < 0 or level >= width for level in fixed):
        raise ValueError('invalid fixed-zero levels')
    state_count, zero = width + 1, None
    transitions = []
    for level in range(width):
        routes = [(1, 1)] if level in fixed else ([(3, 3)] if postcondition else [(1, 1), (2, 2)])
        next_zero = None
        if zero is not None or any(route != 3 for route, _ in routes):
            next_zero = state_count
            state_count += 1
        for route, color in routes:
            transitions.append({'state': level, 'level': level + 1, 'color_mask': str(color),
                                'left': [[level + 1 if route & 1 else next_zero, 1]],
                                'right': [[level + 1 if route & 2 else next_zero, 1]]})
        if zero is not None:
            palette = 1 if level in fixed else 3
            transitions.append({'state': zero, 'level': level + 1, 'color_mask': str(palette),
                                'left': [[next_zero, 1]], 'right': [[next_zero, 1]]})
        zero = next_zero
    transitions.append({'state': width, 'level': width + 1, 'color_mask': '1',
                        'leaf': '*' if postcondition else ['1/1', '0/1', '0/1', '0/1']})
    if zero is not None:
        transitions.append({'state': zero, 'level': width + 1, 'color_mask': '1', 'leaf': ['0/1'] * 4})
    transitions.sort(key=lambda row: (row['state'], int(row['color_mask'])))
    return {'format': 'autoq-bounded-swta-v1', 'qubits': width, 'states': state_count,
            'roots': [0], 'transitions': transitions}


def iter_pack(path):
    with path.open() as stream:
        header = json.loads(next(stream))
        if header['format'] != 'autoq-product-swta-pack-v1' or header['basis'] != ['Z', 'X']:
            raise ValueError('unsupported compact SWTA format')
        width = header['qubits']
        count = 0
        for line in stream:
            row = json.loads(line)
            if row['checks'] != [count + 1, count + 2]:
                raise ValueError('nonconsecutive check indices')
            count += 2
            yield width, row
        if count != header['check_count']:
            raise ValueError('incomplete compact SWTA pack')


def materialize(width, row, check, output):
    order = decode_order(row['wire_to_level_runs'], width)
    fixed = row['fixed_zero_levels']
    target_level = order[row['target_wire']] if order else row['target_wire']
    if target_level not in fixed:
        raise ValueError('target not fixed in compact pre/post specification')
    folder = output / f'check-{check}'
    folder.mkdir(parents=True, exist_ok=False)
    for name, post in [('pre', False), ('post', True)]:
        graph = product_swta(width, fixed, post)
        (folder / f'{name}.swta.json').write_text(json.dumps(graph, indent=2) + '\n')
    meta = {'basis': 'Z' if check == row['checks'][0] else 'X', 'target': row['target'],
            'original_qubits': width, 'wire_to_level': order}
    (folder / 'check.json').write_text(json.dumps(meta, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack', type=Path)
    parser.add_argument('--output-dir', type=Path, required=True)
    selected = parser.add_mutually_exclusive_group(required=True)
    selected.add_argument('--check', type=int)
    selected.add_argument('--all', action='store_true')
    args = parser.parse_args()
    count = 0
    for width, row in iter_pack(args.pack):
        for check in row['checks']:
            if args.all or check == args.check:
                materialize(width, row, check, args.output_dir)
                count += 1
        if args.check and count:
            break
    if not count:
        parser.error('no matching check')
    print(f'Materialized {count} pre/post SWTA pairs')


if __name__ == '__main__':
    main()
