#!/usr/bin/env python3
"""One-off migration that moved the ten final tasks to a separate, clean grading container. Kept as a record."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2] / "candidates"
TASKS = ["02-renewal-risk-regression", "g05-sco-rollout-gate", "g08-forecast-accuracy-vintages", "g10-censored-demand",
         "g24-recommender-ope", "g36-tou-capacity-gate", "p20-noshow-monitoring", "p22-gauge-recalibration",
         "p31-fill-rate-dispute", "g50-courier-boost-rollout"]
WRITES_JSON = {"p20-noshow-monitoring", "p22-gauge-recalibration", "p31-fill-rate-dispute", "g50-courier-boost-rollout"}
BASE = "python:3.12-slim-bookworm@sha256:782412e85d0f0984994c290652577d4018aff08145c85b262bb63dc0c7522254"

HEAD = """mkdir -p /logs/verifier
# Nothing of the agent's may run as root here: no workspace on the import path or as the current directory.
unset PYTHONPATH PYTHONHOME PYTHONSTARTUP
cd /
rm -f /logs/verifier/reward.json
chmod 700 /logs/verifier 2>/dev/null || true
# The pipeline user's code runs during grading. Stop whatever it left behind before any score is written.
stop_pipeline_user() {
  for _ in 1 2 3; do setpriv --reuid=65534 --regid=65534 --clear-groups /bin/bash -c 'kill -9 -1' 2>/dev/null; done
  rm -f /logs/verifier/reward.json /logs/verifier/reward.txt
}
trap 'chmod -R a+rX /logs/verifier 2>/dev/null || true' EXIT
"""
NOTE = ("Your work is checked in a clean copy of this environment: only the contents of `/workspace` are carried over, so "
        "packages installed or files left elsewhere will not be there.")


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old)
    return s.replace(old, new)


for t in TASKS:
    d = ROOT / t
    # task.toml: grade in a separate container that receives only /workspace
    p = d / "task.toml"; s = p.read_text()
    s = sub1(s, "artifacts = []", 'artifacts = ["/workspace"]')
    s = sub1(s, "[verifier]\n", '[verifier]\nenvironment_mode = "separate"\n')
    p.write_text(s)
    # environment: pinned base; task 02 also builds in stages so no image layer holds the reference
    env = d / "environment/Dockerfile"
    if t.startswith("02-"):
        env.write_text((ROOT / "02-renewal-risk-regression-v1.1/environment/Dockerfile").read_text())
    s = env.read_text()
    s = re.sub(r"^FROM python:3\.12-slim-bookworm(@sha256:\w+)? AS base$", f"FROM {BASE} AS base", s, count=1, flags=re.M)
    env.write_text(s)
    base = re.split(r"\n# Build stage|\n# [^\n]*\nFROM base AS|\nFROM base AS", s)[0].rstrip()
    assert "pip install" in base and "COPY" not in base, base
    (d / "tests/Dockerfile").write_text(
        base + "\n\n# Grading image: the same runtime as the agent's image plus the verifier. The agent never sees it. Harbor\n"
        "# copies the agent's /workspace in before tests/test.sh runs.\nCOPY . /tests/\nRUN chmod -R go-rwx /tests && mkdir -p /workspace\n"
        "WORKDIR /\n")
    # instruction: say that only /workspace is carried over
    p = d / "instruction.md"; p.write_text(p.read_text().rstrip("\n") + "\n\n" + NOTE + "\n")
    # test.sh
    p = d / "tests/test.sh"; s = p.read_text()
    s = sub1(s, "mkdir -p /logs/verifier\n", HEAD)
    s = sub1(s, "\nstatus=$?\n", "\nstatus=$?\nstop_pipeline_user\n")
    if t in ("g08-forecast-accuracy-vintages", "g10-censored-demand"):
        s = s.replace("/tmp/verifier-venv/bin/pip install", "/tmp/verifier-venv/bin/python -I -m pip install --isolated")
    if t.startswith("g08"):
        s = sub1(s, 'PY3="$(command -v python3)"', "PY3=/usr/local/bin/python3.12")
        s = sub1(s, 'if python3 -c "import importlib', 'if "$PY3" -I -c "import importlib')
        s = sub1(s, "python3 -m venv --clear", '"$PY3" -I -m venv --clear')
        s = sub1(s, "/tmp/verifier-venv/bin/python -m pytest", "/tmp/verifier-venv/bin/python -I -B -m pytest")
        s = sub1(s, 'chmod 700 /tests || echo "verifier: warning: could not restrict /tests"', "chmod 700 /tests || true")
    p.write_text(s)

# ---- task 02: pipeline as an unprivileged user, references unreachable to it
d = ROOT / TASKS[0]
p = d / "tests/test.sh"; s = p.read_text()
a, b = s.index('PIPELINE_PYTHON="$(command -v python3)"'), s.index("if [ $? -ne 0 ]; then")
s = s[:a] + '''# The agent's pipeline runs as an unprivileged user that cannot read /tests or the verifier's reference files.
chown -R 65534:65534 /workspace
chmod 700 /tests || true
if setpriv --reuid=65534 --regid=65534 --clear-groups test -r /tests/reference.py 2>/dev/null; then
  echo "verifier: /tests is readable by the pipeline user; refusing to grade"
  exit 0
fi
PY3=/usr/local/bin/python3.12
rm -f /tmp/pipeline-python
printf '#!/bin/bash\\nexec setpriv --reuid=65534 --regid=65534 --clear-groups env HOME=/tmp %s "$@"\\n' "$PY3" > /tmp/pipeline-python
chmod 755 /tmp/pipeline-python
PIPELINE_PYTHON=/tmp/pipeline-python

# Fresh verifier environment: never reuse a pre-existing one.
rm -rf /tmp/verifier-venv
"$PY3" -I -m venv --clear /tmp/verifier-venv \\
  && /tmp/verifier-venv/bin/python -I -m pip install --isolated --no-cache-dir --quiet \\
       pytest==8.4.1 \\
       pytest-json-ctrf==0.3.5
''' + s[b:]
s = sub1(s, '  PIPELINE_PYTHON="$PIPELINE_PYTHON" \\\n', '  PIPELINE_PYTHON="$PIPELINE_PYTHON" \\\n  REFERENCE_PYTHON="$PY3" \\\n')
s = sub1(s, "/tmp/verifier-venv/bin/python -m pytest", "/tmp/verifier-venv/bin/python -I -B -m pytest")
s = sub1(s, "# Test-only dependencies go into an isolated virtualenv; the agent's pipeline and the reference model\n# run with the image's analytics Python (pandas, scikit-learn).",
         "# Runs in its own container (see tests/Dockerfile). Test-only dependencies go into an isolated virtualenv. The agent's\n# pipeline runs as an unprivileged user; the reference model runs as root. Both use the image's analytics Python.")
p.write_text(s)

p = d / "tests/test_renewal_risk.py"; s = p.read_text()
s = sub1(s, 'PIPELINE_PYTHON = os.environ.get("PIPELINE_PYTHON", "python3")\n',
         'PIPELINE_PYTHON = os.environ.get("PIPELINE_PYTHON", "python3")          # unprivileged wrapper\n'
         'REFERENCE_PYTHON = os.environ.get("REFERENCE_PYTHON", sys.executable)  # trusted, never runs agent code\n')
s = sub1(s, "def run_pipeline(as_of: date) -> dict:\n", '''def pipeline_env() -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in ("TESTS_DIR", "WORKSPACE", "PIPELINE_PYTHON", "REFERENCE_PYTHON") and not k.startswith("PYTEST")}
    env["PYTHONPATH"] = str(WORKSPACE / "src")
    return env


def output(rel: str) -> Path:
    """A pipeline output that really is a file inside the workspace. The grader reads as root, so following a link
    would let the pipeline point it at files the pipeline itself cannot read."""
    p = WORKSPACE / rel
    if p.resolve() != WORKSPACE.resolve() / rel or not p.is_file():
        raise ValueError(f"{rel} is missing or is not a regular file in the workspace")
    return p


def run_pipeline(as_of: date) -> dict:
''')
s = sub1(s, '    env = dict(os.environ, PYTHONPATH=str(WORKSPACE / "src"))\n', "    env = pipeline_env()\n")
s = s.replace('read_csv(WORKSPACE / "artifacts/', 'read_csv(output("artifacts/').replace('examples.csv")\n', 'examples.csv"))\n').replace('features.csv")\n', 'features.csv"))\n').replace('eval_predictions.csv")\n', 'eval_predictions.csv"))\n')
s = sub1(s, 'json.loads((WORKSPACE / f"reports/model_evaluation/eval_{as_of.isoformat()}.json").read_text())',
         'json.loads(output(f"reports/model_evaluation/eval_{as_of.isoformat()}.json").read_text())')
s = sub1(s, "{rel: (WORKSPACE / rel).read_bytes() for rel in OUTPUTS[:3]}", "{rel: output(rel).read_bytes() for rel in OUTPUTS[:3]}")
s = sub1(s, 'subprocess.run([PIPELINE_PYTHON, str(TESTS_DIR / "reference_model.py")', 'subprocess.run([REFERENCE_PYTHON, str(TESTS_DIR / "reference_model.py")')
s = sub1(s, "    shutil.copyfile(src_root / DB, WORKSPACE / DB)\n", '''    dst = WORKSPACE / DB
    if dst.is_symlink() or dst.exists():
        dst.unlink()  # never write through a link
    shutil.copyfile(src_root / DB, dst)
    os.chmod(dst, 0o644)
''')
s = sub1(s, '    tmp = Path(tempfile.mkdtemp(prefix="verifier02_"))\n',
         '    # Under /root, not /tmp: the pipeline user can neither open these files nor discover their names.\n'
         '    tmp = Path(tempfile.mkdtemp(prefix="verifier02_", dir="/root"))\n')
s = sub1(s, '''        c["ref"] = reference_bundle(pristine, DEFAULT_AS_OF, tmp / "ref_visible")
        c["run1"] = run_pipeline(DEFAULT_AS_OF)
        c["run2"] = run_pipeline(DEFAULT_AS_OF)
''', '''        # each reference is computed only after the agent's pipeline has finished on that extract
        c["run1"] = run_pipeline(DEFAULT_AS_OF)
        c["run2"] = run_pipeline(DEFAULT_AS_OF)
        c["ref"] = reference_bundle(pristine, DEFAULT_AS_OF, tmp / "ref_visible")
''')
s = sub1(s, 'env=dict(os.environ, PYTHONPATH=str(WORKSPACE / "src")), timeout=600)', "env=pipeline_env(), timeout=600)")
s = sub1(s, '            c["hidden"][spec["name"]] = (reference_bundle(root, as_of, tmp / f"ref_{spec[\'name\']}"), run_pipeline(as_of))\n',
         '            run = run_pipeline(as_of)\n            c["hidden"][spec["name"]] = (reference_bundle(root, as_of, tmp / f"ref_{spec[\'name\']}"), run)\n')
s = sub1(s, '''        shutil.copyfile(backup, WORKSPACE / DB)
    yield c''', '''        (WORKSPACE / DB).unlink(missing_ok=True)
        shutil.copyfile(backup, WORKSPACE / DB)
    yield c''')
s = sub1(s, 'read_csv(WORKSPACE / f"artifacts/scores/scores_{s[\'date\'].isoformat()}.csv")', 'read_csv(output(f"artifacts/scores/scores_{s[\'date\'].isoformat()}.csv"))')
p.write_text(s)
