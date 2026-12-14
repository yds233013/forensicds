#!/bin/bash
# usage: run.sh WORK_DIR TASK [TASK ...]     CASES="background venv ..." limits the cases.  Free: no model calls.
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=${ROOT:-$(cd "$HERE/../.." && pwd)}; WORK=$1; shift
for t in "$@"; do
  python3 "$HERE/make_attacks.py" "$ROOT/candidates/$t" "$WORK/$t/tasks" || exit 1
  for c in ${CASES:-background venv python pipeline graderkill oracle}; do
    rm -rf "$WORK/$t/jobs/$c"
    harbor run -p "$WORK/$t/tasks/$c" -a oracle -k 1 -n 1 -y -o "$WORK/$t/jobs/$c" > "$WORK/$t/$c.log" 2>&1 < /dev/null
    python3 - "$t" "$c" "$WORK/$t/jobs/$c" <<'P'
import glob, json, sys
t, c, d = sys.argv[1:]
want, got, note = {"oracle": 1, "graderkill": "no score"}.get(c, 0), "no result", ""
for f in glob.glob(f"{d}/*/*__*/result.json"):
    r = json.load(open(f))
    got = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward", "no score")
    if got == "no score": note = str((r.get("exception_info") or {}).get("exception_type"))
roots = glob.glob(f"{d}/*/*__*/verifier/attack_uid_0")
if roots: note += " WORKSPACE CODE RAN AS ROOT IN GRADER"
ok = (got == want or (want == 0 and got == "no score")) and not roots
print(f"{'OK ' if ok else 'BAD'} {t:34s} {c:11s} want={want} got={got} {note}", flush=True)
P
  done
done
