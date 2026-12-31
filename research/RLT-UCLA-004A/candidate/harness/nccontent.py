"""Content hash of every variable in source and partitioned NetCDF files, and a check of every scalar."""
import ctypes as C, glob, hashlib, json, os, re, subprocess, sys
def lib():
    # The library partit itself links to; no directory search.
    out = subprocess.check_output(["ldd", sys.argv[3]], text=True)
    m = re.search(r"libnetcdf\.so\S*\s+=>\s+(\S+)", out)
    if not m: raise SystemExit("libnetcdf unavailable\n" + out)
    print("using", m.group(1)); return C.CDLL(m.group(1))
L = lib(); L.nc_strerror.restype = C.c_char_p; L.nc_inq_libvers.restype = C.c_char_p
SIZE = {1: 1, 2: 1, 3: 2, 4: 4, 5: 4, 6: 8, 7: 1, 8: 2, 9: 4, 10: 8, 11: 8}
def ok(r):
    if r: raise RuntimeError(L.nc_strerror(r).decode())
def read(path):
    n = C.c_int(); ok(L.nc_open(path.encode(), 0, C.byref(n))); nv = C.c_int(); ok(L.nc_inq_nvars(n, C.byref(nv))); out = {}
    for v in range(nv.value):
        name = C.create_string_buffer(257); t = C.c_int(); nd = C.c_int(); dims = (C.c_int * 64)()
        ok(L.nc_inq_var(n, v, name, C.byref(t), C.byref(nd), dims, None)); shape = []; size = SIZE[t.value]
        for d in range(nd.value):
            l = C.c_size_t(); ok(L.nc_inq_dimlen(n, dims[d], C.byref(l))); shape.append(l.value); size *= l.value
        buf = C.create_string_buffer(max(size, 1))
        if size: ok(L.nc_get_var(n, v, buf))
        raw = memoryview(buf)[:size]; e = {"type": t.value, "shape": shape, "sha256": hashlib.sha256(raw).hexdigest()}
        if not shape: e["scalar_hex"] = bytes(raw).hex()
        out[name.value.decode()] = e
    ok(L.nc_close(n)); return out
D, dest = sys.argv[1:3]; files = {}; bad = []; checked = 0
for p in sorted(glob.glob(D + "/*.nc")): files[os.path.basename(p)] = read(p)
for f in files:
    if re.search(r"\.\d+\.nc$", f): continue
    parts = [f"{f[:-3]}.{k}.nc" for k in range(6)]
    for q in parts:
        if q not in files: bad.append([q, None, "part missing"]); continue
        for v, e in files[f].items():
            if e["shape"]: continue
            checked += 1; g = files[q].get(v)
            if g is None: bad.append([q, v, "scalar missing"])
            elif (g["type"], g["scalar_hex"]) != (e["type"], e["scalar_hex"]): bad.append([q, v, "scalar differs", e["scalar_hex"], g["scalar_hex"]])
json.dump({"netcdf_c": L.nc_inq_libvers().decode(), "files": files, "scalars_checked": checked, "scalar_problems": bad}, open(dest, "w"), indent=0, sort_keys=True)
print("files", len(files), "scalars checked", checked, "problems", len(bad)); print(bad[:10])
