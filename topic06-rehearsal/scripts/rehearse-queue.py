"""Local workshop rehearsal using facilitator-reviewed patch files only; never pushes."""
import argparse
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

def run(args, cwd, deadline, ok=True):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError()
    result = subprocess.run(args, cwd=cwd, text=True, capture_output=True, timeout=remaining)
    if ok and result.returncode:
        raise ValueError(f"{args[0]} {args[1]} failed: " + result.stderr.strip()[:300])
    return result

def rehearsal(repo, queue, events):
    tickets = json.loads(queue.read_text())
    deadline = time.monotonic() + 120
    blocked, attempts = 0, 0
    out = []
    main = run(["git","rev-parse","refs/heads/main"],repo,deadline).stdout.strip()
    if run(["git","status","--porcelain"],repo,deadline).stdout.strip():
        raise SystemExit("Use a clean disposable rehearsal checkout")
    for ticket in tickets:
        if attempts == 3 or blocked == 2 or time.monotonic() >= deadline:
            break
        attempts += 1
        tid = ticket["id"]
        if re.fullmatch(r"T[1-9][0-9]*", tid) is None:
            raise ValueError("Bad ticket id")
        branch = f"rehearsal/topic06/{tid}"
        src = (queue.parent/ticket["patch"]).resolve()
        if not src.is_relative_to((queue.parent/"fixtures").resolve()):
            raise ValueError("Invalid patch path")
        try:
            with tempfile.TemporaryDirectory(prefix="byo-queue-") as tmp:
                work = Path(tmp)/"work"
                run(["git","clone","--quiet","--local","--no-hardlinks","--branch","main",str(repo),str(work)],repo,deadline)
                current = run(["git","rev-parse","HEAD"],work,deadline).stdout.strip()
                if current != main:
                    raise ValueError("Baseline moved")
                run(["git","switch","-qc",branch],work,deadline)
                numstat = run(["git","apply","--numstat","-z",str(src)],work,deadline).stdout.split("\0")
                paths = []
                for entry in numstat:
                    if entry:
                        add, remove, path = entry.split("\t",2)
                        if not add.isdigit() or not remove.isdigit() or path != "app/style.css":
                            raise ValueError("Out-of-scope patch")
                        paths.append(path)
                if paths != ["app/style.css"]:
                    raise ValueError("Expected exactly one reviewed stylesheet patch")
                run(["git","apply","--index","--check",str(src)],work,deadline)
                run(["git","apply","--index",str(src)],work,deadline)
                actual = run(["git","diff","--cached","--name-only"],work,deadline).stdout.splitlines()
                if actual != paths or "120000" in run(["git","ls-files","-s","app/style.css"],work,deadline).stdout:
                    raise ValueError("Unexpected index or symlink")
                run(["python3","-B","-m","unittest","discover","-s","tests"],work,deadline)
                run(["git","-c","user.name=Topic 03 rehearsal","-c","user.email=rehearsal@example.invalid",
                     "commit","-qm",f"Rehearsed {tid}: {ticket['title']}"],work,deadline)
                # Fetch locally and create only a candidate ref; no external push, PR, merge, deployment.
                run(["git","fetch","-q",str(work),f"refs/heads/{branch}:refs/heads/{branch}"],repo,deadline)
            blocked=0
            out.append({"id":tid,"outcome":"candidate","branch":branch})
        except (OSError,ValueError,TimeoutError,subprocess.TimeoutExpired) as exc:
            blocked+=1
            out.append({"id":tid,"outcome":"blocked","reason":str(exc)[:300]})
    assert run(["git","rev-parse","refs/heads/main"],repo,time.monotonic()+5).stdout.strip()==main
    result = {"attempted":attempts,"consecutive_blocks":blocked,
              "unattempted":[x["id"] for x in tickets[attempts:]], "main":main,"results":out,"remote_writes":0}
    events.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--queue",type=Path,required=True)
    p.add_argument("--evidence",type=Path,required=True)
    a=p.parse_args()
    rehearsal(a.repo.resolve(),a.queue.resolve(),a.evidence.resolve())
