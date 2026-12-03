"""Banc minimal conforme au contrat de campaign.py, pour démontrer l'infrastructure (parallélisme, sauvegarde, interruption, reprise, vérification) sans calcul scientifique.
Un cas = hachage déterministe de sa clé (valeur reproductible bit à bit) après une attente simulée de --delay secondes."""
import argparse
import hashlib
import json
import multiprocessing as mp
import time
from pathlib import Path

COUNT = 64


def cases():
    return [(i,) for i in range(COUNT)]


def job(args):
    (index,), delay = args
    time.sleep(delay)
    value = int(hashlib.sha256(f"selftest-{index}".encode()).hexdigest()[:12], 16) / 16 ** 12
    return dict(index=index, value=value, P0=dict(outcome="recommended"), P1=dict(outcome="recommended"), policies=dict(selftest=True))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out")
    parser.add_argument("--shard", default="0/1")
    parser.add_argument("--max-seconds", type=float, default=0.0)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--keys")
    parser.add_argument("--list-keys", action="store_true")
    parser.add_argument("--delay", type=float, default=1.0)
    options = parser.parse_args()
    if options.list_keys:
        print(json.dumps([list(c) for c in cases()]))
        return
    k, n = (int(x) for x in options.shard.split("/"))
    out = Path(options.out)
    done = {json.loads(l)["index"] for l in out.read_text(encoding="utf-8").splitlines() if l.strip()} if out.exists() else set()
    if options.keys:
        wanted = {tuple(x) for x in json.loads(Path(options.keys).read_text(encoding="utf-8"))}
        todo = [c for c in cases() if c in wanted and c[0] not in done]
    else:
        todo = [c for rank, c in enumerate(cases()) if rank % n == k and c[0] not in done]
    print(len(todo), "cas", flush=True)
    deadline = time.time() + options.max_seconds if options.max_seconds else None
    with mp.Pool(options.workers) as pool, out.open("a", encoding="utf-8") as handle:
        for row in pool.imap_unordered(job, [(c, options.delay) for c in todo]):
            handle.write(json.dumps(row) + "\n")
            handle.flush()
            if deadline and time.time() > deadline:
                print("budget de temps atteint ; reprise ultérieure", flush=True)
                break


if __name__ == "__main__":
    main()
