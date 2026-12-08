"""Fail closed on stale source revisions; backup and validate generated archive."""
import hashlib,json,subprocess,time
from pathlib import Path
FILES=("bandi.json","source-status.json","document-status.json","review-index.json","benchmark-results.json","research-queue.json")
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(root,revision):
    root=Path(root)
    result={}
    for name in FILES:
        p=root/name
        raw=p.read_bytes()
        json.loads(raw)
        result[name]={"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw)}
    return {"sourceRevision":revision,"files":result}
def verify(root,revision):
    root=Path(root)
    saved=json.loads((root/"archive-manifest.json").read_text())
    if saved!=manifest(root,revision):raise RuntimeError("Manifest o revisione non corrispondente")
def git(*args):
    return subprocess.check_output(["git",*args],text=True).strip()
def remote():
    return git("ls-remote","--exit-code","origin","refs/heads/main").split()[0]
def ensure_current(revision):
    if remote()!=revision:raise RuntimeError("Ramo main modificato durante elaborazione; archivio conservato negli artifact; nessuna sovrascrittura")
def persist(revision):
    verify(".",revision)
    if git("rev-parse","HEAD")!=revision:raise RuntimeError("Checkout non corrispondente")
    ensure_current(revision)
    git("config","user.name","github-actions[bot]")
    git("config","user.email","41898282+github-actions[bot]@users.noreply.github.com")
    git("add",*FILES)
    if not git("status","--porcelain","--",*FILES):return revision
    git("commit","-m","Aggiornamento automatico NODI validato")
    new=git("rev-parse","HEAD")
    for attempt in range(3):
        try:
            head=remote()
            if head==new:return new
            if head!=revision:raise RuntimeError("Conflitto remoto; nessun force push")
            git("push","origin","HEAD:refs/heads/main")
            return new
        except subprocess.CalledProcessError:
            if attempt==2:raise
            time.sleep(2**attempt)
    raise RuntimeError("Salvataggio non riuscito")
if __name__=="__main__":
    import sys
    action,revision=sys.argv[1:3]
    if action=="manifest":
        Path("archive-manifest.json").write_text(json.dumps(manifest(".",revision),indent=2)+"\n")
    elif action=="verify":verify(".",revision)
    elif action=="current":ensure_current(revision)
    elif action=="persist":print(persist(revision))
    else:raise ValueError("Azione sconosciuta")
