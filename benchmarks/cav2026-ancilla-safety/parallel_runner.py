"""Linux physical-core workers with a shared process-group resource monitor."""
from collections import defaultdict
import os
from pathlib import Path
from queue import Queue
import subprocess
from tempfile import TemporaryDirectory
from threading import Event, Lock, Thread
from time import monotonic

from benchmark_runner import environment, kill_group


def physical_cpus():
    cores = {}
    for cpu in sorted(os.sched_getaffinity(0)):
        siblings = Path(f'/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list').read_text().strip()
        cores.setdefault(siblings, cpu)
    return list(cores.values())


class ResourceMonitor:
    def __init__(self, cpus):
        self.cpus = Queue()
        for cpu in cpus:
            self.cpus.put(cpu)
        self.active = {}
        self.lock = Lock()
        self.done = Event()
        self.thread = Thread(target=self.monitor, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.done.set()
        self.thread.join()

    def monitor(self):
        while not self.done.is_set():
            with self.lock:
                active = dict(self.active)
            if active:
                try:
                    totals = defaultdict(int)
                    lines = subprocess.check_output(['ps', '-u', str(os.getuid()), '-o', 'pgid=,rss='], text=True)
                    for group, rss in map(str.split, lines.splitlines()):
                        totals[int(group)] += int(rss)
                    now = monotonic()
                    for pgid, (process, started, args, state) in active.items():
                        state['peak'] = max(state['peak'], totals[pgid])
                        cap = ('timeout' if now - started >= args.timeout else
                               'memory_limit' if state['peak'] >= args.memory_kib else None)
                        if cap:
                            with self.lock:
                                if pgid in self.active and process.poll() is None:
                                    state['cap'] = cap
                                    kill_group(process)
                except (OSError, subprocess.CalledProcessError, ValueError) as error:
                    with self.lock:
                        for process, _, _, state in self.active.values():
                            state['monitor_error'] = str(error)
                            kill_group(process)
            self.done.wait(0.15)

    def timed_process(self, command, args, stdout_path, stderr_path):
        cpu = self.cpus.get()
        state = {'peak': 0, 'cap': None}
        try:
            with TemporaryDirectory(prefix='ancilla-case-') as scratch, \
                    stdout_path.open('w') as stdout, stderr_path.open('w') as stderr:
                env = environment(args.quokka, scratch)
                env['NUMEXPR_NUM_THREADS'] = '1'
                started = monotonic()
                with subprocess.Popen(['taskset', '-c', str(cpu), *command], cwd=scratch, env=env,
                                      stdout=stdout, stderr=stderr, start_new_session=True) as process:
                    with self.lock:
                        self.active[process.pid] = (process, started, args, state)
                    try:
                        process.wait()
                    except BaseException:
                        kill_group(process)
                        raise
                    finally:
                        wall = monotonic() - started
                        with self.lock:
                            self.active.pop(process.pid, None)
                if 'monitor_error' in state:
                    raise RuntimeError(state['monitor_error'])
            return wall, process.returncode, state
        finally:
            self.cpus.put(cpu)
