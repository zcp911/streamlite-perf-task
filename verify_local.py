"""Optional local check (no Docker required):  python verify_local.py"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable


def run(env_repo, label):
    env = dict(os.environ, SE_REPO=str(env_repo))
    r = subprocess.run([PY, "-m", "pytest", "-q", str(HERE / "tests/test_hidden.py"),
                        "-p", "no:cacheprovider"], cwd=HERE / "tests", env=env,
                       capture_output=True, text=True)
    print(f"== {label}: rc={r.returncode}")
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-400:])
    return r.returncode


def main():
    run(HERE / "environment/repo", "baseline (expect 4 perf failures)")
    tmp = Path(tempfile.mkdtemp(prefix="stream_perf_"))
    repo = tmp / "repo"
    shutil.copytree(HERE / "environment/repo", repo)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "apply", "--whitespace=nowarn", str(HERE / "solution/patch.diff")],
                   cwd=repo, check=True)
    rc = run(repo, "reference solution (expect 0)")
    shutil.rmtree(tmp, ignore_errors=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
