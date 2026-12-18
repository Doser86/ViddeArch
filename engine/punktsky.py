# ViddeArch – punktsky som underlag (som Point Cloud i ArchiCAD): leser LAS (1.0–1.4, punktformat 0–10), PLY (ascii og
# binær), XYZ/PTS/TXT/CSV med egen kode, tynner ut til et antall punkter skjermkortet tåler og flytter skyen til prosjektets
# origo. Skyen vises i 3D og i planen (snitt ved kutthøyden) og kan festes til. Filen lagres som referanse i prosjektet.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import base64
import json
import os
import struct
import numpy as np
import ifcopenshell.util.element as uel

PSET = "ViddeArch_Punktskyer"
MAKS = 1_500_000


def _les_las(sti):
    with open(sti, "rb") as f:
        h = f.read(375)
    if h[:4] != b"LASF":
        raise ValueError("Filen er ikke en LAS-fil")
    ver = (h[24], h[25])
    hode = struct.unpack_from("<H", h, 94)[0]
    offset = struct.unpack_from("<I", h, 96)[0]
    fmt = h[104] & 0x3F
    reclen = struct.unpack_from("<H", h, 105)[0]
    n = struct.unpack_from("<I", h, 107)[0]
    if ver >= (1, 4) and hode >= 375:
        n = struct.unpack_from("<Q", h, 247)[0] or n
    skala = np.array(struct.unpack_from("<3d", h, 131))
    forsk = np.array(struct.unpack_from("<3d", h, 155))
    if n == 0:
        raise ValueError("LAS-filen har ingen punkter")
    data = np.memmap(sti, dtype=np.uint8, mode="r", offset=offset, shape=(n * reclen,))
    rec = data.reshape(n, reclen)
    steg = max(1, int(np.ceil(n / MAKS)))
    rec = rec[::steg]
    xyz = np.frombuffer(np.ascontiguousarray(rec[:, :12]).tobytes(), dtype="<i4").reshape(-1, 3).astype(np.float64) * skala + forsk
    farge = None
    # RGB ligger etter GPS-tid i formatene 2, 3, 5, 7, 8, 10
    rgb_pos = {2: 20, 3: 28, 5: 28, 7: 30, 8: 30, 10: 30}.get(fmt)
    if rgb_pos is not None and reclen >= rgb_pos + 6:
        c = np.frombuffer(np.ascontiguousarray(rec[:, rgb_pos:rgb_pos + 6]).tobytes(), dtype="<u2").reshape(-1, 3).astype(np.float64)
        mx = c.max() if c.size else 0
        farge = (c / (257.0 if mx > 255 else 1.0)).clip(0, 255).astype(np.uint8)
    return xyz, farge, n


def _les_ply(sti):
    with open(sti, "rb") as f:
        hode = b""
        while not hode.endswith(b"end_header\n") and not hode.endswith(b"end_header\r\n"):
            linje = f.readline()
            if not linje:
                raise ValueError("Ufullstendig PLY-hode")
            hode += linje
        linjer = hode.decode("latin-1").splitlines()
        fmt = next((l.split()[1] for l in linjer if l.startswith("format")), "ascii")
        n, props, i_vertex = 0, [], False
        for l in linjer:
            d = l.split()
            if d[:2] == ["element", "vertex"]:
                n, i_vertex = int(d[2]), True
            elif d and d[0] == "element":
                i_vertex = False
            elif i_vertex and d[:1] == ["property"] and d[1] != "list":
                props.append((d[2], d[1]))
        typer = {"float": "f4", "float32": "f4", "double": "f8", "float64": "f8", "uchar": "u1", "uint8": "u1", "char": "i1", "int8": "i1",
                 "ushort": "u2", "uint16": "u2", "short": "i2", "int16": "i2", "int": "i4", "int32": "i4", "uint": "u4", "uint32": "u4"}
        if fmt == "ascii":
            arr = np.loadtxt(f, max_rows=n, ndmin=2)
            navn = [p[0] for p in props]
            kol = lambda k: arr[:, navn.index(k)] if k in navn else None
        else:
            endian = "<" if "little" in fmt else ">"
            dt = np.dtype([(p[0], endian + typer[p[1]]) for p in props])
            arr = np.frombuffer(f.read(n * dt.itemsize), dtype=dt, count=n)
            kol = lambda k: arr[k].astype(np.float64) if k in arr.dtype.names else None
    x, y, z = kol("x"), kol("y"), kol("z")
    if x is None:
        raise ValueError("PLY-filen har ingen punkter")
    xyz = np.column_stack([x, y, z])
    r, g, b = kol("red"), kol("green"), kol("blue")
    farge = np.column_stack([r, g, b]).clip(0, 255).astype(np.uint8) if r is not None and g is not None and b is not None else None
    return xyz, farge, len(xyz)


def _les_tekst(sti):
    rader = []
    farger = []
    with open(sti, "r", encoding="utf-8", errors="ignore") as f:
        for i, linje in enumerate(f):
            d = linje.replace(",", " ").replace(";", " ").split()
            if len(d) < 3:
                continue
            try:
                v = [float(x) for x in d[:7]]
            except ValueError:
                continue  # overskrift eller antall (PTS)
            if len(v) == 1:
                continue
            rader.append(v[:3])
            if len(v) >= 6:
                c = v[-3:]
                farger.append(c)
            if len(rader) > 30_000_000:
                break
    if not rader:
        raise ValueError("Fant ingen punkter i filen")
    xyz = np.array(rader, float)
    farge = None
    if farger and len(farger) == len(rader):
        c = np.array(farger, float)
        if c.max() <= 1.0:
            c *= 255
        farge = c.clip(0, 255).astype(np.uint8)
    return xyz, farge, len(xyz)


class Punktsky:
    def punktskyer(self):
        p = self.f.by_type("IfcProject")[0]
        try:
            return json.loads((uel.get_pset(p, PSET) or {}).get("Liste") or "[]")
        except Exception:
            return []

    def les_punktsky(self, sti, enhet=1.0, flytt_til_origo=True, punkt_mm=None):
        if not os.path.isfile(sti):
            raise ValueError("Fant ikke punktskyfilen")
        ext = os.path.splitext(sti)[1].lower()
        if ext == ".las":
            xyz, farge, n = _les_las(sti)
        elif ext == ".laz":
            raise ValueError("LAZ er komprimert. Pakk den ut til LAS (f.eks. med laszip) og prøv igjen")
        elif ext == ".ply":
            xyz, farge, n = _les_ply(sti)
        elif ext in (".xyz", ".pts", ".txt", ".csv", ".asc"):
            xyz, farge, n = _les_tekst(sti)
        elif ext in (".e57", ".rcp", ".rcs"):
            raise ValueError("Dette punktskyformatet støttes ikke ennå. Lagre skyen som LAS, PLY eller XYZ")
        else:
            raise ValueError("Ukjent punktskyformat. Bruk LAS, PLY, XYZ, PTS eller TXT")
        xyz = xyz[np.isfinite(xyz).all(axis=1)] * float(enhet)
        if len(xyz) > MAKS:
            steg = int(np.ceil(len(xyz) / MAKS))
            xyz = xyz[::steg]
            farge = farge[::steg] if farge is not None else None
        sentrum = np.zeros(3)
        if flytt_til_origo and len(xyz):
            sentrum = np.array([xyz[:, 0].min(), xyz[:, 1].min(), xyz[:, 2].min()])
        xyz = (xyz - sentrum).astype(np.float32)
        return {"navn": os.path.basename(sti), "antall": int(len(xyz)), "originalt": int(n), "flyttet": sentrum.round(3).tolist(),
                "punkter": base64.b64encode(xyz.tobytes()).decode(), "farger": base64.b64encode(farge.tobytes()).decode() if farge is not None else None,
                "min": xyz.min(0).round(3).tolist() if len(xyz) else [0, 0, 0], "maks": xyz.max(0).round(3).tolist() if len(xyz) else [0, 0, 0]}

    def legg_til_punktsky(self, sti, enhet=1.0):
        info = self.les_punktsky(sti, enhet)
        liste = [x for x in self.punktskyer() if x.get("sti") != sti] + [{"sti": sti, "enhet": float(enhet), "navn": info["navn"]}]

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Liste": json.dumps(liste, ensure_ascii=False)})
            return {"punktskyer": liste, "sky": info}, set()
        return self.kjor(fn)[0]

    def fjern_punktsky(self, sti):
        liste = [x for x in self.punktskyer() if x.get("sti") != sti]

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Liste": json.dumps(liste, ensure_ascii=False)})
            return {"punktskyer": liste}, set()
        return self.kjor(fn)[0]
