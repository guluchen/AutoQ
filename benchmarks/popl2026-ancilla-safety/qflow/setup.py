"""Build the reference experiments and QFlow runner against a pinned AutoQ-Para."""
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
UPSTREAM = ROOT / '.autoq' / 'upstream'
REVISION = 'e3a4718166069086a4923b48dfda7ae2f944a72e'
SOURCES = ('arith', 'weighted_automata', 'swta', 'predefined_automata',
           'bit_set', 'nfa', 'swta_builders', 'quantum_program')


def run(*command):
    subprocess.run(command, check=True)


def main():
    build = UPSTREAM.parent
    build.mkdir(exist_ok=True)
    if not UPSTREAM.exists():
        run('git', 'clone', 'https://github.com/QuantumFIT/AutoQ-Para.git', str(UPSTREAM))
    run('git', '-C', str(UPSTREAM), 'checkout', '--detach', REVISION)
    # Keep the original build as a reference. Fix the odd rescale in the
    # runtime copy: (a+b*w+c*w²+d*w³)*(w-w³) has constant b-d.
    source = build / 'src'
    shutil.copytree(UPSTREAM / 'src', source, dirs_exist_ok=True)
    header = source / 'arith.hpp'
    original = header.read_text()
    broken = 'mpz_sub(multiplied_by_sqrt2.a, imm, rescaled.d);'
    if original.count(broken) != 1:
        raise RuntimeError('unexpected pinned AutoQ-Para arithmetic source')
    header.write_text(original.replace(broken, 'mpz_sub(multiplied_by_sqrt2.a, rescaled.b, rescaled.d);'))
    # The pinned header names Fedora's arch-specific GMP header.
    (build / 'gmp-x86_64.h').write_text('#include <gmp.h>\n')
    includes = [f'-I{source}', f'-I{build}']
    libraries = ['-lgmp']
    if shutil.which('brew'):
        gmp = subprocess.run(['brew', '--prefix', 'gmp'], check=True,
                             capture_output=True, text=True).stdout.strip()
        includes.append(f'-I{gmp}/include')
        libraries.insert(0, f'-L{gmp}/lib')
    compiler = os.environ.get('QFLOW_CXX', 'c++')
    objects = []
    for name in SOURCES:
        target = build / f'{name}.o'
        run(compiler, '-std=c++20', '-O2', *includes, '-c', str(source / f'{name}.cpp'), '-o', str(target))
        objects.append(str(target))
    run(compiler, '-std=c++20', '-O2', *includes, str(ROOT / 'native/runner.cpp'),
        *objects, *libraries, '-o', str(build / 'qflow'))
    untouched = UPSTREAM / 'src'
    run(compiler, '-std=c++20', '-O2', f'-I{untouched}', *includes,
        str(untouched / 'experiments.cpp'), *(str(untouched / f'{name}.cpp') for name in SOURCES),
        *libraries, '-o', str(build / 'experiments'))


if __name__ == '__main__':
    main()
