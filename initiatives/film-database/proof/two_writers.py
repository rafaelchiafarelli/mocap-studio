"""Proof: two programs writing one film database at the same time.

    python two_writers.py <folder for the test databases> [--other <python>]

Uses mocap_contracts.db and its Request table as a stand-in for a film's
records. `Film` below is the candidate for what mocap_contracts.db lacks:
several writes as one, a revision checked on save, and noticing the other's
changes. Each trial is two real processes. --other runs the second process
with another command (e.g. a Python inside WSL).
"""
import json
import random
import sqlite3
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import mocap_contracts as mc
from mocap_contracts import db as mdb
from mocap_contracts.db_tables import TABLES


class Stale(Exception):
    """The record changed since it was read: reload before saving."""


class Conn(sqlite3.Connection):
    """A connection where the DAO's own commit waits for the end of the group."""

    grouped = False

    def commit(self):
        if not self.grouped:
            super().commit()

    def __exit__(self, kind, value, trace):
        if self.grouped:
            return False
        return super().__exit__(kind, value, trace)


class Film:
    def __init__(self, path, wait=10.0):
        self.conn = sqlite3.connect(path, timeout=wait, factory=Conn, isolation_level=None)
        self.conn.execute("PRAGMA synchronous=FULL")
        self.db = mdb.Database(self.conn)
        # Opening writes too (Harpia stamps the schema version): in turn, like any other write
        with self.group():
            for _, migrate in TABLES.values():
                migrate(self.conn)

    @contextmanager
    def group(self):
        """All the writes inside, or none. Takes the write lock first, so what is read is still true on save."""
        self.conn.execute("BEGIN IMMEDIATE")
        self.conn.grouped = True
        try:
            yield self.db
        except BaseException:
            self.conn.grouped = False
            self.conn.rollback()
            raise
        self.conn.grouped = False
        self.conn.commit()

    def save(self, msg, seen):
        """Save over revision `seen`; the revision is kept in `source` here."""
        with self.group() as db:
            now = db.requests.read(msg.id)
            if now.source != str(seen):
                raise Stale(msg.id)
            msg.source = str(seen + 1)
            db.requests.update(msg)

    def version(self):
        return self.conn.execute("PRAGMA data_version").fetchone()[0]


def request(rid, what="0", source="0"):
    return mc.Request(id=rid, to="creator", what=what, source=source, time="2026-01-01T00:00:00Z", status=1,
                      **{"from": "agent"})


def say(path, line):
    with open(path, "a") as f:
        f.write(line + "\n")


# --- the second process and its twin
def meet(log):
    """Both processes open and ready before either starts, or they would just take turns."""
    say(log, "ready")
    while Path(log).read_text().count("ready") < 2:
        time.sleep(0.002)


def think():
    """The time between reading a record and saving it, when the other program may save it too."""
    time.sleep(random.uniform(0, 0.008))


def count_today(path, n, log):
    """What mocap_contracts.db does now: read, change, save."""
    bad = 0
    with mdb.open(path) as d:
        meet(log)
        for _ in range(n):
            try:
                r = d.requests.read("request-w-1")
                r.what = str(int(r.what) + 1)
                think()
                d.requests.update(r)
            except sqlite3.OperationalError:
                bad += 1
    say(log, json.dumps({"errors": bad}))


def count_checked(path, n, log):
    f, stale = Film(path), 0
    meet(log)
    for _ in range(n):
        while True:
            r = f.db.requests.read("request-w-1")
            seen = int(r.source)
            r.what = str(int(r.what) + 1)
            think()
            try:
                f.save(r, seen)
                break
            except Stale:
                stale += 1
    say(log, json.dumps({"stale": stale}))


def groups(path, who, log):
    """Groups of three records forever, each noted in the log only after it is saved."""
    f, i = Film(path), int(time.time() * 1000)
    while True:
        i += 1
        with f.group() as d:
            for k in range(3):
                d.requests.create(request(f"request-{who}-{i * 10 + k}", what=str(i)))
        say(log, f"{who} {i}")


def hold(path, seconds, log):
    f = Film(path)
    with f.group():
        say(log, "held")
        time.sleep(float(seconds))


def opens(path, n, log):
    for i in range(int(n)):
        p = f"{path}.{i}"
        while not Path(p + ".go").exists():
            time.sleep(0.001)
        try:
            Film(p).db.requests.list()
            say(log, "ok")
        except Exception as e:  # noqa: BLE001 - the trial counts every failure
            say(log, f"{type(e).__name__}: {e}")


def stamps(path, n, log):
    f = Film(path)
    for _ in range(int(n)):
        time.sleep(random.uniform(0.1, 0.25))
        r = f.db.requests.read("request-w-1")
        r.what = str(time.time())
        f.save(r, int(r.source))


JOBS = {f.__name__: f for f in (count_today, count_checked, groups, hold, opens, stamps)}


def main(folder, other):
    folder = Path(folder)
    here = [sys.executable, __file__]
    start = lambda *a, cmd=None: subprocess.Popen([*(cmd or here), "--job", *map(str, a)])

    def fresh(name):
        for p in folder.glob(name + ".*"):
            p.unlink()
        p, log = folder / f"{name}.sqlite", folder / f"{name}.log"
        with mdb.open(p) as d:
            d.requests.create(request("request-w-1"))
        log.touch()
        return p, log

    def total(p):
        with mdb.open(p) as d:
            return int(d.requests.read("request-w-1").what)

    n = 150
    for job in ("count_today", "count_checked"):
        p, log = fresh(job)
        t = time.time()
        one = start(job, p, n, log)
        while "ready" not in log.read_text():  # today's open fails if the other is writing
            time.sleep(0.01)
        for x in [one, start(job, p, n, log, cmd=other)]:
            x.wait()
        print(f"{job}: {total(p)} of {2 * n} kept, {time.time() - t:.1f} s, {log.read_text().split()[2:]}", flush=True)
    if other:
        return

    p, log = fresh("groups")
    kills, dead = 12, 0
    for _ in range(kills):
        a, b = start("groups", p, "a", log), start("groups", p, "b", log)
        time.sleep(random.uniform(0.7, 1.3))
        dead += (a.poll() is not None) + (b.poll() is not None)  # died by itself: a failure
        a.kill()
        time.sleep(0.15)
        b.kill()
        a.wait(), b.wait()
        with sqlite3.connect(p) as c:
            assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    said = {tuple(x.split()) for x in log.read_text().splitlines() if len(x.split()) == 2}
    found = {}
    with mdb.open(p) as d:
        for r in d.requests.list():
            if r.id != "request-w-1":
                key = (r.id.split("-")[1], r.what)
                found[key] = found.get(key, 0) + 1
    print(f"killed {2 * kills} times, {dead} had failed before: {len(found)} groups, {sum(v != 3 for v in found.values())} incomplete, "
          f"{len(said - set(found))} announced and lost", flush=True)

    p, log = fresh("hold")
    x = start("hold", p, 2, log)
    while "held" not in log.read_text():
        time.sleep(0.01)
    t = time.time()
    c = sqlite3.connect(p, timeout=0.3)
    try:
        c.execute("BEGIN IMMEDIATE")
        print("hold: NOT refused")
    except sqlite3.OperationalError as e:
        print(f"hold: a short wait gives up cleanly ({e})")
    c.close()
    c = sqlite3.connect(p, timeout=10)
    c.execute("BEGIN IMMEDIATE")
    print(f"hold: a long wait gets its turn after {time.time() - t:.1f} s", flush=True)
    c.close()
    x.wait()

    for q in folder.glob("opens*"):
        q.unlink()
    log = folder / "opens.log"
    log.touch()
    xs = [start("opens", folder / "opens.sqlite", 15, log) for _ in range(2)]
    time.sleep(1)
    for i in range(15):
        (folder / f"opens.sqlite.{i}.go").touch()
        time.sleep(0.1)
    for x in xs:
        x.wait()
    lines = log.read_text().splitlines()
    print(f"opens: {lines.count('ok')} of 30 first openings at the same time; {sorted(set(lines) - {'ok'})}", flush=True)

    p, log = fresh("stamps")
    f = Film(p)
    x, seen, late = start("stamps", p, 20, log), f.version(), []
    running = True
    while running:
        running = x.poll() is None  # one last look after it ends
        v = f.version()
        if v != seen:
            seen, what = v, float(f.db.requests.read("request-w-1").what)
            if what:  # 0: only the other program opening the file
                late.append(time.time() - what)
        time.sleep(0.05)
    print(f"notice: {len(late)} of 20 changes seen, slowest after {max(late) * 1000:.0f} ms (looking every 50 ms)")


if __name__ == "__main__":
    if sys.argv[1] == "--job":
        name, path, arg, log = sys.argv[2:]
        JOBS[name](path, int(arg) if arg.isdigit() else arg, log)
    else:
        main(sys.argv[1], sys.argv[3:] if "--other" in sys.argv else None)
