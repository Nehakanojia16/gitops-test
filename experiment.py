"""Run inside your cloned gitops-test folder:  python experiment.py poll|refresh|drift|rollback"""
import csv, json, random, re, statistics, subprocess, sys, time
from datetime import datetime

FILE = "app/deployment.yaml"
GOOD, BAD = "nginx:1.27-alpine", "nginx:no-such-version"
TRIALS = {"poll": 20, "refresh": 20, "drift": 10, "rollback": 10}

def sh(*cmd):
    tries = 10 if cmd[0] == "kubectl" else 1
    for attempt in range(tries):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout
        print("ERROR:", r.stderr.strip())
        time.sleep(3)
    raise RuntimeError("command failed: " + " ".join(cmd))
def deploy():
    return json.loads(sh("kubectl", "get", "deployment", "result-service", "-n", "default", "-o", "json"))

def healthy(replicas, image=GOOD):
    d = deploy(); s = d["status"]
    return (d["spec"]["replicas"] == replicas
            and d["spec"]["template"]["spec"]["containers"][0]["image"] == image
            and s.get("observedGeneration") == d["metadata"]["generation"]
            and s.get("readyReplicas") == replicas
            and s.get("updatedReplicas") == replicas
            and s.get("replicas") == replicas)

def wait(check, limit=600):
    start = time.time()
    while not check():
        if time.time() - start > limit:
            raise TimeoutError("cluster did not reach the expected state")
        time.sleep(0.5)

def git_value(pattern, new):
    text = open(FILE).read()
    open(FILE, "w").write(re.sub(pattern, new, text))

def push(message):
    sh("git", "commit", "-am", message)
    sh("git", "push")

def refresh():
    sh("kubectl", "annotate", "application", "gitops-test", "-n", "argocd",
       "argocd.argoproj.io/refresh=normal", "--overwrite")

def replicas_in_git():
    return int(re.search(r"replicas: (\d+)", open(FILE).read()).group(1))

def one_trial(mode):
    if mode in ("poll", "refresh"):
        if mode == "poll":                      # push at a random point of the poll cycle
            time.sleep(random.uniform(0, 180))
        new = 3 if replicas_in_git() == 2 else 2
        git_value(r"replicas: \d+", f"replicas: {new}")
        push(f"replicas {new}")
        start = time.time()
        if mode == "refresh":
            refresh()
        wait(lambda: healthy(new))
    elif mode == "drift":
        n = replicas_in_git()
        sh("kubectl", "scale", "deployment", "result-service", "-n", "default", "--replicas=1")
        start = time.time()
        wait(lambda: healthy(n))
    else:                                       # rollback: bad release, then git revert
        n = replicas_in_git()
        git_value(r"image: \S+", f"image: {BAD}")
        push("bad release"); refresh()
        wait(lambda: deploy()["spec"]["template"]["spec"]["containers"][0]["image"] == BAD)
        time.sleep(30)
        start = time.time()                     # recovery time starts when we decide to revert
        sh("git", "revert", "--no-edit", "HEAD"); sh("git", "push"); refresh()
        wait(lambda: healthy(n))
    return time.time() - start

mode = sys.argv[1] if len(sys.argv) > 1 else ""
if mode not in TRIALS:
    sys.exit(__doc__)
wait(lambda: healthy(replicas_in_git()))
results = []
with open("results.csv", "a", newline="") as f:
    out = csv.writer(f)
    for i in range(1, TRIALS[mode] + 1):
        seconds = one_trial(mode)
        results.append(seconds)
        out.writerow([datetime.now().isoformat(timespec="seconds"), mode, i, round(seconds, 2)])
        f.flush()
        print(f"{mode} trial {i}: {seconds:.1f} s")
        time.sleep(60 if mode == "drift" else 10)
ordered = sorted(results)
print(f"\nmean {statistics.mean(results):.1f} s | median {statistics.median(results):.1f} s | "
      f"95th percentile (approx) {ordered[round(0.95 * (len(ordered) - 1))]:.1f} s | max {ordered[-1]:.1f} s")

