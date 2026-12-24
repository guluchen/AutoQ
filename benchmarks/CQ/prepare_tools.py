"""Build the external workers from pinned source trees in a separate directory."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

CQ = Path(__file__).resolve().parent
NATIVE = CQ / "PrePostComparison"
CHANNEL = CQ.parents[1] / "outputs/irene-hqbricks-cq"
IRENE = ("https://github.com/WindOctober/Irene.git", "4d5eec98331ef63188316bffa3b7554a0bd8c619")
HQ = ("https://github.com/Qbricks/hqbricks.git", "91bd1bd0225eeb4c76c73b09b948f8eb00c71cce")


def snapshot(destination, upstream, source):
    url, revision = upstream
    destination.mkdir()
    with tempfile.TemporaryDirectory() as temp:
        if source is None:
            source = Path(temp) / "repo"
            subprocess.run(["git", "clone", "--no-checkout", url, source], check=True)
        archive = Path(temp) / "source.tar"
        subprocess.run(["git", "-C", source, "archive", "--output", archive, revision], check=True)
        subprocess.run(["tar", "-xf", archive, "-C", destination], check=True)
    (destination / "upstream-revision").write_text(revision + "\n")


def build_irene(root):
    worker = root / "tools/irene-experiment-worker"
    entry = worker / "src/bin/autoq-irene-lower.rs"
    entry.parent.mkdir(exist_ok=True)
    shutil.copyfile(CHANNEL / "lower.rs", entry)
    subprocess.run(["cargo", "build", "--release", "--locked",
                    "--target-dir", root / "target", "--bin", "irene-experiment-worker",
                    "--bin", "autoq-irene-lower"], cwd=worker, check=True)


def build_hq(root):
    example = root / "example"
    subprocess.run(["patch", "-p1", "-i", CHANNEL / "hqbricks-ppx-compat.patch"], cwd=root, check=True)
    for source, name in [(CHANNEL / "hqbricks_worlds.ml", "autoq_hqbricks_worlds"),
                         (NATIVE / "hqbricks_prepost.ml", "autoq_hqbricks_prepost"),
                         (NATIVE / "native_hq.ml", "native_hq")]:
        shutil.copyfile(source, example / (name + ".ml"))
    shared, marker, _ = (CHANNEL / "hqbricks_worlds.ml").read_text().partition("let bit ket =")
    if not marker:
        raise ValueError("Missing HQbricks adapter boundary")
    (example / "cq_input.ml").write_text(shared.replace("open Yojson.Basic.Util\n", ""))
    shutil.copyfile(CQ / "hqbricks-example.dune", example / "dune")
    subprocess.run(["dune", "build", "example/teleportation.exe", "example/autoq_hqbricks_worlds.exe",
                    "example/autoq_hqbricks_prepost.exe", "example/native_hq.exe"], cwd=root, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tools", type=Path, help="new directory for both builds")
    parser.add_argument("--irene-source", type=Path, help="local Git repository containing the pinned commit")
    parser.add_argument("--hq-source", type=Path, help="local Git repository containing the pinned commit")
    args = parser.parse_args()
    tools = args.tools.resolve()
    tools.mkdir(parents=True)
    snapshot(tools / "irene", IRENE, args.irene_source)
    snapshot(tools / "hqbricks", HQ, args.hq_source)
    build_hq(tools / "hqbricks")
    build_irene(tools / "irene")
