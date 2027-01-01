"""Planted negative controls for the Candidate 2 gates.

A control passes only when the gate stops with the code named for it.
Disk controls change a copy of the evidence. Gate controls change audited data in
memory, for gates that an earlier gate would otherwise reach first.
"""
import contextlib, copy, glob, json, os, re
import gates as G
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C1 = os.path.join(os.path.dirname(HERE), "RLT-UCLA-004A")
HARNESS = C1 + "/candidate/harness"; EXPECTED = HERE + "/expected"

class Edit:
    """Edits files and restores them. Archive members can be hard links, so each write replaces the name."""
    def __init__(self, raw): self.raw = raw; self.saved = {}; self.moved = []
    def path(self, p):
        g = glob.glob(f"{self.raw}/{glob.escape(p) if '*' not in p else p}"); assert len(g) == 1, (p, g); return g[0]
    def write(self, p, b):
        if p not in self.saved: self.saved[p] = open(p, "rb").read()
        os.unlink(p); open(p, "wb").write(b)
    def sub(self, p, a, b, count=None):
        p = self.path(p); s = open(p, "rb").read(); a, b = a.encode(), b.encode(); n = s.count(a); assert n and (count is None or n == count), (p, a, n); self.write(p, s.replace(a, b))
    def drop(self, p): p = self.path(p); q = f"{self.raw}/../gone{len(self.moved)}"; os.rename(p, q); self.moved.append((q, p))
    def undo(self):
        for p, b in self.saved.items(): os.unlink(p); open(p, "wb").write(b)
        for q, p in reversed(self.moved): os.rename(q, p)

LOG = lambda run, n: f"joblogs/{run}/*_{n}.txt"
I, R = G.RUNS["I"][0], G.RUNS["R2"][0]

def drop_input(e, job, f, both):
    p = e.path(f"I/{job}/input-files.sha256"); e.write(p, b"".join(l for l in open(p, "rb").read().splitlines(True) if not l.endswith((" " + f + "\n").encode())))
    if both: p = e.path(f"I/{job}/input-content.json"); j = json.load(open(p)); del j["files"][f]; e.write(p, json.dumps(j).encode())
def drop_content(e, job, f): p = e.path(f"I/{job}/input-content.json"); j = json.load(open(p)); del j["files"][f]; e.write(p, json.dumps(j).encode())
def all_jobs_wrong_content(e):
    for lane in ("I", "R2"):
        for n in os.listdir(f"{e.raw}/{lane}"):
            p = f"{e.raw}/{lane}/{n}/input-content.json"; j = json.load(open(p)); v = j["files"]["sample_wnd.2.nc"]; k = sorted(x for x in v if v[x]["shape"])[0]; v[k]["sha256"] = "0" * 64; e.write(p, json.dumps(j).encode())
def cpu(e, run, lane, job, new):
    old = re.search(r"cpu=(.*)", open(e.path(f"{lane}/{job}/source.txt")).read()).group(1); e.sub(f"{lane}/{job}/source.txt", "cpu=" + old, "cpu=" + new); e.sub(LOG(run, job), "cpu=" + old, "cpu=" + new)
def wrong_tree(e, job):
    t = re.search(r"tree=(.*)", open(e.path(f"I/{job}/source.txt")).read()).group(1); e.sub(f"I/{job}/source.txt", t, "0" * 40); e.sub(LOG(I, job), "tree=" + t, "tree=" + "0" * 40)
def drop_replicate(e, job):
    e.drop("R2/" + job); e.drop(LOG(R, job)); p = e.path(f"joblogs/{R}/jobs.json"); e.write(p, json.dumps([x for x in json.load(open(p)) if x["name"] != job]).encode())
def false_pass(e, job):
    for p in (f"I/{job}/test.out", LOG(I, job)): e.sub(p, "does not match benchmark", "CODE CORRECT")
    e.sub(f"I/{job}/test.txt", "test_exit=1", "test_exit=0"); e.sub(LOG(I, job), "test_exit=1", "test_exit=0")

D = {"gnu": G.IMAGE["gnu"], "intel": G.IMAGE["intel"]}; BAD = "sha256:" + "0" * 64
DISK = [
 ("class_unresolved", "CLASS", "One Intel C2 table moved by 1e-4, far above the attribution bound", lambda e: e.sub("I/CELL-C2-intel-Flux_frc/logs/test_old.log", " 2  4.2246", " 2  4.2250", 1)),
 ("jobset_missing_diagnostic", "JOBSET", "A D3b job removed from the archive", lambda e: e.drop("I/D3b-C1-gnu-Flux_frc")),
 ("jobset_missing_replicate", "JOBSET", "One R2 replicate removed everywhere, including its records", lambda e: drop_replicate(e, "R2-PREKPP-intel-Flux_frc-r6")),
 ("inventory_one_job_both_records", "INVENTORY", "One input file absent from both records of one job", lambda e: drop_input(e, "CELL-C2-intel-Flux_frc", "sample_wnd.3.nc", True)),
 ("inventory_one_job_byte_record", "INVENTORY", "One input file absent from one job's byte-hash record", lambda e: drop_input(e, "CELL-C2-intel-Flux_frc", "sample_wnd.3.nc", False)),
 ("inventory_one_job_content_record", "INVENTORY", "One input file absent from one job's content record", lambda e: drop_content(e, "D2-C1-gnu-Flux_frc", "sample_wnd.3.nc")),
 ("content_consistently_wrong", "CONTENT", "The same wrong content hash in all 137 jobs", all_jobs_wrong_content),
 ("image_diagnostic", "IMAGE", "A D2 job run in another image", lambda e: e.sub(LOG(I, "D2-C1-gnu-Flux_frc"), D["gnu"], BAD)),
 ("image_replicate", "IMAGE", "An R2 job run in another image", lambda e: e.sub(LOG(R, "R2-PREKPP-intel-Flux_frc-r2"), D["intel"], BAD)),
 ("image_stock_replicate", "IMAGE", "A stock GNU replicate run in another image", lambda e: e.sub("S/53048526124/*_Test Flux_frc.txt", D["gnu"], BAD)),
 ("image_missing", "IMAGE", "A control job with no digest in its log", lambda e: e.sub(LOG(I, "N2-C3-gnu-Filament"), "Digest: ", "Digest- ")),
 ("source_diagnostic_tree", "SOURCE", "A D1 job on another tree, consistently recorded", lambda e: wrong_tree(e, "D1-PREKPP-intel-Flux_frc")),
 ("source_patch_absent", "SOURCE", "A D2 job with no patch recorded", lambda e: e.write(e.path("I/D2-C1-gnu-Flux_frc/patches.sha256"), b"")),
 ("source_benchmark_changed", "SOURCE", "An R2 job judged against a changed benchmark", lambda e: e.write(e.path("R2/R2-PREKPP-intel-Flux_frc-r2/acceptance.sha256"), ("0" * 64 + open(e.path("R2/R2-PREKPP-intel-Flux_frc-r2/acceptance.sha256")).read()[64:]).encode())),
 ("source_stock_replicate", "SOURCE", "A stock replicate that checked out another commit", lambda e: e.sub("S/53048526124/*_Test Flux_frc.txt", "5824dfb2aaed1df9066838b8393a6b0a3ba56140", G.BASE)),
 ("binding_cpu", "BINDING", "Artifact and runner log name different CPUs", lambda e: e.sub("R2/R2-PREKPP-intel-Flux_frc-r2/source.txt", "9V45", "9V74")),
 ("comparator_false_pass", "COMPARATOR", "A D3a mismatch relabeled as a pass, consistently", lambda e: false_pass(e, "D3a-C1-gnu-Flux_frc")),
 ("vendor_unrecognized", "VENDOR", "A failing R2 job on an unrecognized CPU", lambda e: cpu(e, R, "R2", "R2-PREKPP-intel-Flux_frc-r1", "Generic Processor")),
 ("coverage_one_vendor", "COVERAGE", "Every Pipes_real replicate on an AMD CPU", lambda e: [cpu(e, R, "R2", f"R2-PREKPP-intel-Pipes_real-r{k}", "AMD EPYC 9V74 80-Core Processor") for k in (4, 5)]),
]

def g_introduced(a, M):
    j, s = copy.deepcopy(a["jobs"]), copy.deepcopy(a["stock"])
    for x in [j["CELL-C2-intel-Filament"]] + [v for (r, c), v in s.items() if r == "53048526441" and c == "Filament"]: x["verdict"], x["exit"] = "fail_benchmark", 1
    G.classify(j, s, M)
def g_registration(a, M):
    M = copy.deepcopy(M); next(c for c in M["cells"] if c["id"] == "C1-gnu-Flux_frc")["predicted"]["class"] = "INHERITED"; G.classify(a["jobs"], a["stock"], M)
def g_count(a, M): G.replicates({n: r for n, r in a["jobs"].items() if n != "R2-PREKPP-intel-Flux_frc-r6"})
def g_result(a, M): j = dict(a["jobs"]); j["D2-C1-gnu-Flux_frc"] = dict(j["D2-C1-gnu-Flux_frc"], verdict="fail_benchmark", exit=1); G.check_results(j, EXPECTED)
GATE = [("class_introduced", "CLASS", "C2 fails a case that C0 passes", g_introduced), ("class_differs_from_registration", "CLASS", "Registered class differs from the derived class", g_registration),
        ("r2_count", "R2COUNT", "Five replicates for one case", g_count), ("result_changed", "RESULT", "A D2 job no longer passes", g_result)]

def expect(name, code, f):
    try: f()
    except G.Hold as e: G.need(e.code == code, "CONTROL", f"{name}: stopped by {e}, expected {code}"); return str(e)
    raise G.Hold("CONTROL", f"{name}: planted defect was accepted")

def run(raw, repo, a, M):
    full = lambda: G.check_results(G.audit(raw, repo, HARNESS, EXPECTED, M)["jobs"], EXPECTED)
    for name, code, text, f in DISK:
        e = Edit(raw)
        try: f(e); m = expect(name, code, full)
        finally: e.undo()
        print(f"ok   control {name}: {m}", flush=True)
    for name, code, text, f in GATE: print(f"ok   control {name}: {expect(name, code, lambda: f(a, M))}", flush=True)
    full(); print(f"ok   {len(DISK) + len(GATE)} controls stopped by their own gate; restored evidence passes", flush=True)
