# ViddeArch – import av møbler og utstyr fra leverandører og portaler (BIMobject o.l.):
# IFC (objekter og typer kopieres med geometri og egenskaper), OBJ og glTF/GLB (trekantnett).
# Importerte filer kan legges i «Mitt bibliotek» og plasseres igjen senere.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import json
import os
import shutil
import struct

import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run
FORMATER = (".ifc", ".obj", ".glb", ".gltf", ".stl", ".dae", ".3ds", ".ply", ".dwg", ".dxf")
CAD = (".dwg", ".dxf")
KLASSER = ("IfcFurniture", "IfcFurnishingElement", "IfcSanitaryTerminal", "IfcElectricAppliance", "IfcLightFixture", "IfcBuildingElementProxy",
           "IfcSystemFurnitureElement", "IfcFlowTerminal", "IfcDoor", "IfcWindow")


def les_obj(sti):
    v, fl = [], []
    with open(sti, encoding="utf-8", errors="ignore") as f:
        for linje in f:
            if linje.startswith("v "):
                d = linje.split()
                v.append([float(d[1]), float(d[2]), float(d[3])])
            elif linje.startswith("f "):
                idx = [int(x.split("/")[0]) for x in linje.split()[1:]]
                idx = [i - 1 if i > 0 else len(v) + i for i in idx]
                for k in range(1, len(idx) - 1):
                    fl.append([idx[0], idx[k], idx[k + 1]])
    return np.array(v, float), np.array(fl, int)


def les_stl(sti):
    """STL, binær eller tekst: trekanter (like hjørner slås sammen)."""
    import struct
    with open(sti, "rb") as f:
        data = f.read()
    tri = []
    if len(data) >= 84:
        n = struct.unpack_from("<I", data, 80)[0]
        if 84 + n * 50 == len(data):
            a = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
            tri = a["v"].astype(float)
    if not len(tri):
        pts = []
        for linje in data.decode("utf-8", "ignore").splitlines():
            d = linje.strip().split()
            if len(d) == 4 and d[0] == "vertex":
                pts.append([float(d[1]), float(d[2]), float(d[3])])
        tri = np.array(pts[: len(pts) // 3 * 3], float).reshape(-1, 3, 3)
    if not len(tri):
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    V, inv = np.unique(np.round(tri.reshape(-1, 3), 6), axis=0, return_inverse=True)
    return V, inv.reshape(-1, 3)


def les_ply(sti):
    """PLY (tekst eller binær little/big endian): hjørner og flater (flater med flere hjørner deles i trekanter)."""
    import struct
    with open(sti, "rb") as f:
        data = f.read()
    slutt = data.find(b"end_header")
    if slutt < 0:
        raise ValueError("Ugyldig PLY-fil")
    hode = data[:slutt].decode("ascii", "ignore").splitlines()
    pos = data.index(b"\n", slutt) + 1
    fmt = "ascii"
    elementer = []
    for l in hode:
        d = l.split()
        if not d:
            continue
        if d[0] == "format":
            fmt = d[1]
        elif d[0] == "element":
            elementer.append({"navn": d[1], "n": int(d[2]), "prop": []})
        elif d[0] == "property" and elementer:
            elementer[-1]["prop"].append(d[1:])
    T = {"char": "b", "uchar": "B", "short": "h", "ushort": "H", "int": "i", "uint": "I", "float": "f", "double": "d",
         "int8": "b", "uint8": "B", "int16": "h", "uint16": "H", "int32": "i", "uint32": "I", "float32": "f", "float64": "d"}
    V, F = [], []
    if fmt == "ascii":
        tok = data[pos:].decode("ascii", "ignore").split()
        i = 0
        for el in elementer:
            for _ in range(el["n"]):
                rad = []
                for pr in el["prop"]:
                    if pr[0] == "list":
                        k = int(float(tok[i]))
                        i += 1
                        rad.append([int(float(x)) for x in tok[i:i + k]])
                        i += k
                    else:
                        rad.append(float(tok[i]))
                        i += 1
                if el["navn"] == "vertex":
                    V.append(rad[:3])
                elif el["navn"] == "face":
                    ix = rad[0]
                    F += [[ix[0], ix[k], ix[k + 1]] for k in range(1, len(ix) - 1)]
    else:
        e = "<" if "little" in fmt else ">"
        o = pos
        for el in elementer:
            for _ in range(el["n"]):
                rad = []
                for pr in el["prop"]:
                    if pr[0] == "list":
                        (k,) = struct.unpack_from(e + T[pr[1]], data, o)
                        o += struct.calcsize(T[pr[1]])
                        ix = struct.unpack_from(e + T[pr[2]] * k, data, o)
                        o += struct.calcsize(T[pr[2]]) * k
                        rad.append(list(ix))
                    else:
                        (x,) = struct.unpack_from(e + T[pr[0]], data, o)
                        o += struct.calcsize(T[pr[0]])
                        rad.append(x)
                if el["navn"] == "vertex":
                    V.append(rad[:3])
                elif el["navn"] == "face":
                    ix = rad[0]
                    F += [[ix[0], ix[k], ix[k + 1]] for k in range(1, len(ix) - 1)]
    return np.array(V, float).reshape(-1, 3), np.array(F, int).reshape(-1, 3)


def les_dae(sti):
    """Collada (.dae, XML): trekanter og polygoner fra alle geometrier, med nodenes matriser og enheten i fila."""
    import xml.etree.ElementTree as ET
    rot = ET.parse(sti).getroot()
    ns = rot.tag.split("}")[0] + "}" if rot.tag.startswith("{") else ""
    q = lambda t: ns + t  # noqa: E731
    enh = 1.0
    u = rot.find(f"{q('asset')}/{q('unit')}")
    if u is not None and u.get("meter"):
        enh = float(u.get("meter"))
    opp = (rot.findtext(f"{q('asset')}/{q('up_axis')}") or "Y_UP").strip()
    kilder = {}
    for src in rot.iter(q("source")):
        fa = src.find(q("float_array"))
        if fa is not None and fa.text:
            kilder[src.get("id")] = np.array([float(x) for x in fa.text.split()], float)
    geo = {}
    for g in rot.iter(q("geometry")):
        mesh = g.find(q("mesh"))
        if mesh is None:
            continue
        pos_id = None
        vert = mesh.find(q("vertices"))
        if vert is not None:
            for inp in vert.findall(q("input")):
                if inp.get("semantic") == "POSITION":
                    pos_id = inp.get("source", "").lstrip("#")
        Vs, Fs, n0 = [], [], 0
        for prim in list(mesh):
            tag = prim.tag.replace(ns, "")
            if tag not in ("triangles", "polylist", "polygons"):
                continue
            inps = prim.findall(q("input"))
            stride = max(int(i.get("offset", 0)) for i in inps) + 1 if inps else 1
            voff = next((int(i.get("offset", 0)) for i in inps if i.get("semantic") == "VERTEX"), 0)
            P = kilder.get(pos_id)
            if P is None:
                continue
            P = P.reshape(-1, 3)
            if tag == "polygons":
                liste = [np.array([int(x) for x in p_.text.split()], int) for p_ in prim.findall(q("p")) if p_.text]
                grupper = [(a[voff::stride]) for a in liste]
            else:
                pt = prim.find(q("p"))
                if pt is None or not pt.text:
                    continue
                idx = np.array([int(x) for x in pt.text.split()], int)[voff::stride]
                if tag == "triangles":
                    grupper = list(idx.reshape(-1, 3))
                else:
                    vc = prim.find(q("vcount"))
                    tall = [int(x) for x in vc.text.split()] if vc is not None and vc.text else []
                    grupper, k = [], 0
                    for c in tall:
                        grupper.append(idx[k:k + c])
                        k += c
            for gidx in grupper:
                for k in range(1, len(gidx) - 1):
                    Fs.append([gidx[0] + n0, gidx[k] + n0, gidx[k + 1] + n0])
            Vs.append(P)
            n0 += len(P)
        if Vs:
            geo[g.get("id")] = (np.vstack(Vs), np.array(Fs, int))
    V, F, n0 = [], [], 0

    def matrise(node):
        M = np.eye(4)
        for c in node:
            tag = c.tag.replace(ns, "")
            if tag == "matrix":
                M = M @ np.array([float(x) for x in c.text.split()]).reshape(4, 4)
            elif tag == "translate":
                T_ = np.eye(4)
                T_[:3, 3] = [float(x) for x in c.text.split()]
                M = M @ T_
            elif tag == "scale":
                S = np.eye(4)
                S[0, 0], S[1, 1], S[2, 2] = [float(x) for x in c.text.split()]
                M = M @ S
            elif tag == "rotate":
                x, y, z, a = [float(t) for t in c.text.split()]
                a = np.radians(a)
                k = np.array([x, y, z]) / (np.linalg.norm([x, y, z]) or 1)
                K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
                R = np.eye(4)
                R[:3, :3] = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
                M = M @ R
        return M

    def gaa(node, M):
        nonlocal n0
        M = M @ matrise(node)
        for ig in node.findall(q("instance_geometry")):
            g = geo.get(ig.get("url", "").lstrip("#"))
            if g:
                P = np.c_[g[0], np.ones(len(g[0]))] @ M.T
                V.append(P[:, :3])
                F.append(g[1] + n0)
                n0 += len(P)
        for c in node.findall(q("node")):
            gaa(c, M)
    scener = list(rot.iter(q("visual_scene")))
    if scener:
        for nd in scener[0].findall(q("node")):
            gaa(nd, np.eye(4))
    if not V:  # ingen scene: bare geometriene
        for g in geo.values():
            V.append(g[0])
            F.append(g[1] + n0)
            n0 += len(g[0])
    if not V:
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    Vt = np.vstack(V) * enh
    if opp == "Y_UP":
        Vt = np.c_[Vt[:, 0], -Vt[:, 2], Vt[:, 1]]
    elif opp == "X_UP":
        Vt = np.c_[Vt[:, 1], Vt[:, 2], Vt[:, 0]]
    return Vt, np.vstack(F)


def les_3ds(sti):
    """3D Studio (.3ds): alle trekantnett (MESH-blokker) med lokale koordinater."""
    import struct
    with open(sti, "rb") as f:
        data = f.read()
    V, F, n0 = [], [], 0

    def blokk(o, slutt):
        nonlocal n0
        while o + 6 <= slutt:
            cid, ln = struct.unpack_from("<HI", data, o)
            if ln < 6 or o + ln > slutt:
                return
            inn = o + 6
            if cid in (0x4D4D, 0x3D3D, 0x4100):
                blokk(inn, o + ln)
            elif cid == 0x4000:  # objekt: navn (null-terminert) og så underblokker
                e = data.index(b"\0", inn)
                blokk(e + 1, o + ln)
            elif cid == 0x4110:
                (n,) = struct.unpack_from("<H", data, inn)
                V.append(np.frombuffer(data, "<f4", n * 3, inn + 2).reshape(-1, 3).astype(float))
            elif cid == 0x4120:
                (n,) = struct.unpack_from("<H", data, inn)
                fl = np.frombuffer(data, "<u2", n * 4, inn + 2).reshape(-1, 4)[:, :3].astype(int)
                F.append(fl + n0)
                if V:
                    n0 += len(V[-1])
            o += ln
    blokk(0, len(data))
    if not V or not F:
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    return np.vstack(V), np.vstack(F)


def les_nett(sti):
    """Trekantnett fra OBJ, glTF/GLB, STL, PLY, Collada og 3DS."""
    ext = os.path.splitext(sti)[1].lower()
    return {".obj": les_obj, ".stl": les_stl, ".ply": les_ply, ".dae": les_dae, ".3ds": les_3ds}.get(ext, les_gltf)(sti)


def les_gltf(sti):
    """Leser glTF 2.0 (.glb eller .gltf med .bin/innebygde data): alle trekantnett med nodenes transformasjoner."""
    import base64
    data = open(sti, "rb").read()
    binar = None
    if data[:4] == b"glTF":
        _, _, lengde = struct.unpack("<III", data[:12])
        pos, js = 12, None
        while pos < lengde:
            cl, ct = struct.unpack("<II", data[pos:pos + 8])
            chunk = data[pos + 8:pos + 8 + cl]
            if ct == 0x4E4F534A:
                js = json.loads(chunk.decode("utf-8"))
            elif ct == 0x004E4942:
                binar = chunk
            pos += 8 + cl
    else:
        js = json.loads(data.decode("utf-8"))
    buffere = []
    for b in js.get("buffers", []):
        uri = b.get("uri")
        if uri is None:
            buffere.append(binar)
        elif uri.startswith("data:"):
            buffere.append(base64.b64decode(uri.split(",", 1)[1]))
        else:
            buffere.append(open(os.path.join(os.path.dirname(sti), uri), "rb").read())
    TYPE = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
    ANT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

    def acc(i):
        a = js["accessors"][i]
        bv = js["bufferViews"][a["bufferView"]]
        buf = buffere[bv["buffer"]]
        dt = np.dtype(TYPE[a["componentType"]])
        n = ANT[a["type"]]
        start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride", 0)
        if stride and stride != dt.itemsize * n:
            rad = np.frombuffer(buf, np.uint8, count=stride * a["count"], offset=start).reshape(a["count"], stride)
            return np.frombuffer(rad[:, :dt.itemsize * n].tobytes(), dt).reshape(a["count"], n)
        return np.frombuffer(buf, dt, count=a["count"] * n, offset=start).reshape(a["count"], n)

    def matrise(node):
        if "matrix" in node:
            return np.array(node["matrix"], float).reshape(4, 4).T
        T = np.eye(4)
        if "scale" in node:
            T = np.diag([*node["scale"], 1.0]) @ T
        if "rotation" in node:
            x, y, z, w = node["rotation"]
            R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0], [0, 0, 0, 1]])
            T = R @ T
        if "translation" in node:
            F = np.eye(4); F[:3, 3] = node["translation"]
            T = F @ T
        return T
    V, Fl = [], []

    def gaa(ni, M):
        node = js["nodes"][ni]
        M = M @ matrise(node)
        if "mesh" in node:
            for prim in js["meshes"][node["mesh"]]["primitives"]:
                if prim.get("mode", 4) != 4 or "POSITION" not in prim["attributes"]:
                    continue
                p = acc(prim["attributes"]["POSITION"]).astype(float)
                idx = acc(prim["indices"]).astype(int).reshape(-1) if "indices" in prim else np.arange(len(p))
                p = (np.c_[p, np.ones(len(p))] @ M.T)[:, :3]
                o = sum(len(x) for x in V)
                V.append(p)
                Fl.append(idx.reshape(-1, 3) + o)
        for c in node.get("children", []):
            gaa(c, M)
    scene = js.get("scenes", [{}])[js.get("scene", 0)] if js.get("scenes") else {"nodes": list(range(len(js.get("nodes", []))))}
    for ni in scene.get("nodes", []):
        gaa(ni, np.eye(4))
    if not V:
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    return np.vstack(V), np.vstack(Fl)


class Import:
    # ---------- DWG og DXF fra produsenter ----------
    def _cad(self, sti):
        from cadmodell import les_cad
        buf = getattr(self, "_cad_buf", None)
        nk = (sti, os.path.getmtime(sti))
        if buf and buf[0] == nk:
            return buf[1]
        m = les_cad(sti)
        self._cad_buf = (nk, m)
        return m

    def _cad_forhandsvis(self, sti):
        from cadmodell import flat, gjett_enhet
        m = self._cad(sti)
        ut = []
        L, T = flat(m)
        if L or len(T):
            ut.append({"id": "*", "navn": "Hele tegningen", "linjer": len(L), "flater": int(len(T))})
        brukt = set()
        for e in m["modell"]:
            if e["t"] == "insert":
                brukt.add(e["blokk"])
        for k, b in m["blokker"].items():
            n = str(b.get("navn") or "")
            if not b["ents"] or n.startswith("*") or n.upper().startswith("A$"):
                continue
            Lb, Tb = flat(m, k)
            if not Lb and not len(Tb):
                continue
            ut.append({"id": str(k), "navn": n or f"Blokk {k}", "linjer": len(Lb), "flater": int(len(Tb)), "brukt": k in brukt})
        enhet = m.get("enhet") or gjett_enhet(L, T)
        if not ut:
            raise ValueError("Fant ingen geometri i tegningen")
        uk = m.get("ukjente") or {}
        return {"format": os.path.splitext(sti)[1][1:].lower(), "blokker": ut[:300], "enhet": enhet, "enhetFraFil": bool(m.get("enhet")),
                "solider": int(sum(uk.values()))}

    def _cad_type(self, sti, blokk, navn, enhet, hoyde, klasse="IfcFurnitureType"):
        """Lager en type fra en blokk (eller hele tegningen): 3D-flatene som form, ellers omrisset løftet til høyden;
        2D-linjene blir plansymbolet (vises i plan i stedet for formen sett ovenfra)."""
        from shapely.geometry import LineString, MultiPoint, Polygon
        from shapely.ops import unary_union, polygonize
        from cadmodell import flat
        m = self._cad(sti)
        nokkel = None
        if blokk not in (None, "", "*"):
            for k in m["blokker"]:
                if str(k) == str(blokk):
                    nokkel = k
            if nokkel is None:
                raise ValueError("Fant ikke blokken i tegningen")
        L, T = flat(m, nokkel)
        e = float(enhet)
        L = [l * e for l in L]
        T = T * e
        alle = np.vstack(L + ([T.reshape(-1, 3)] if len(T) else []))
        lo, hi = alle.min(axis=0), alle.max(axis=0)
        if nokkel is None:
            o = np.array([lo[0], lo[1], lo[2]])  # hele tegningen: origo nederst i venstre hjørne
        else:
            o = np.array([0.0, 0.0, min(0.0, lo[2])])  # blokkens innsettingspunkt
        L = [l - o for l in L]
        T = T - o if len(T) else T
        flate2d = [l for l in L if np.ptp(l[:, 2]) < 1e-3 and abs(l[0, 2]) < 0.05]
        if len(T):
            V, idx = np.unique(np.round(T.reshape(-1, 3), 6), axis=0, return_inverse=True)
            F = idx.reshape(-1, 3)
            F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        else:
            # bare 2D: omrisset av lukkede figurer (eller alt) løftes til høyden
            seg = [LineString(l[:, :2]) for l in L if len(l) >= 2]
            if not seg:
                raise ValueError("Fant ingen geometri i blokken")
            pol = [p for p in polygonize(unary_union(seg)) if p.area > 1e-6]
            fot = unary_union(pol).buffer(0) if pol else MultiPoint([q for l in L for q in l[:, :2]]).convex_hull
            if fot.geom_type == "MultiPolygon":
                fot = max(fot.geoms, key=lambda g: g.area)
            if fot.geom_type != "Polygon" or fot.area < 1e-6:
                fot = MultiPoint([q for l in L for q in l[:, :2]]).convex_hull.buffer(0.001)
            fot = fot.simplify(0.001)
            ring = list(fot.exterior.coords)[:-1]
            h = float(hoyde or 0.9)
            n = len(ring)
            V = np.array([[x, y, 0.0] for x, y in ring] + [[x, y, h] for x, y in ring], float)
            import shapely
            tri = shapely.delaunay_triangles(Polygon(ring)) if hasattr(shapely, "delaunay_triangles") else None
            F = []
            pos = {tuple(np.round(q, 6)): i for i, q in enumerate(ring)}
            for t in (getattr(tri, "geoms", []) if tri is not None else []):
                if not fot.buffer(1e-6).contains(t.centroid):
                    continue
                c = [pos.get(tuple(np.round(q, 6))) for q in list(t.exterior.coords)[:3]]
                if None in c:
                    continue
                F.append([c[0], c[2], c[1]])
                F.append([c[0] + n, c[1] + n, c[2] + n])
            for i in range(n):
                j = (i + 1) % n
                F.append([i, j, j + n])
                F.append([i, j + n, i + n])
            F = np.array(F, int)
        for t in self.f.by_type(klasse):
            if t.Name == navn:
                return t
        t = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
        rep = API("geometry.add_mesh_representation", self.f, context=self.body, vertices=[V.tolist()], faces=[F.tolist()])
        API("geometry.assign_representation", self.f, product=t, representation=rep)
        self._pset(t, "ViddeArch_Import", {"Kilde": os.path.basename(sti), "Blokk": str(blokk or "*")})
        if flate2d:
            linjer = [[[round(float(x), 5), round(float(y), 5)] for x, y in l[:, :2]] for l in flate2d][:20000]
            self._pset(t, "ViddeArch_Plansymbol", {"Linjer": json.dumps(linjer, separators=(",", ":"))})
            try:
                import ifcopenshell.util.representation as urep
                kont = urep.get_context(self.f, "Plan", "Annotation", "PLAN_VIEW")
                if kont is not None:
                    P = self.tilp
                    items = [self.f.createIfcPolyline([self.f.createIfcCartesianPoint((P(x), P(y))) for x, y in l]) for l in linjer[:4000]]
                    r2 = self.f.createIfcShapeRepresentation(kont, "Annotation", "Curve2D", [self.f.createIfcGeometricCurveSet(items)])
                    API("geometry.assign_representation", self.f, product=t, representation=r2)
            except Exception:
                pass
        return t

    def plansymbol(self, el):
        """2D-symbolet fra produsentens tegning, i verdens koordinater (meter), eller None."""
        if hasattr(self, "landskap_symbol") and (el.ObjectType or "") in ("KANTSTEIN", "STOTTEMUR", "GJERDE"):
            return self.landskap_symbol(el)
        t = uel.get_type(el)
        d = (uel.get_pset(t, "ViddeArch_Plansymbol") or {}) if t is not None else {}
        if not d.get("Linjer"):
            return None
        try:
            linjer = json.loads(d["Linjer"])
        except Exception:
            return None
        m = upl.get_local_placement(el.ObjectPlacement).copy()
        m[:3, 3] *= self.skala
        ut = []
        for l in linjer:
            q = np.c_[np.array(l, float), np.zeros(len(l)), np.ones(len(l))] @ m.T
            ut.append(q[:, :2])
        return ut

    def importer_forhandsvis(self, sti):
        """Hva filen inneholder: for IFC listen over objekter og typer, for nett størrelsen."""
        ext = os.path.splitext(sti)[1].lower()
        if ext in CAD:
            return self._cad_forhandsvis(sti)
        if ext == ".ifc":
            f = ifcopenshell.open(sti)
            ut = []
            for t in f.by_type("IfcTypeProduct"):
                ut.append({"id": t.GlobalId, "navn": t.Name or t.is_a(), "klasse": t.is_a(), "type": True})
            for k in KLASSER:
                for el in f.by_type(k):
                    if uel.get_type(el) is None:
                        ut.append({"id": el.GlobalId, "navn": el.Name or el.is_a(), "klasse": el.is_a(), "type": False})
            return {"format": "ifc", "objekter": ut[:400]}
        v, fl = les_nett(sti)
        if not len(v):
            raise ValueError("Fant ingen trekanter i filen")
        st = (v.max(axis=0) - v.min(axis=0)).tolist()
        return {"format": ext[1:], "trekanter": int(len(fl)), "storrelse": st}

    def _mesh_type(self, sti, navn, enhet=1.0, opp="z", klasse="IfcFurnitureType"):
        ext = os.path.splitext(sti)[1].lower()
        v, fl = les_nett(sti)
        v = v * float(enhet)
        if opp == "y":  # glTF og mange OBJ-filer har y opp: (x, y, z) -> (x, -z, y)
            v = np.c_[v[:, 0], -v[:, 2], v[:, 1]]
        # origo nederst i midten av fotavtrykket
        v = v - np.array([(v[:, 0].min() + v[:, 0].max()) / 2, (v[:, 1].min() + v[:, 1].max()) / 2, v[:, 2].min()])
        for t in self.f.by_type(klasse):
            if t.Name == navn:
                return t
        t = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
        rep = API("geometry.add_mesh_representation", self.f, context=self.body, vertices=[v.tolist()], faces=[fl.tolist()])
        # typen får formen som RepresentationMap, så alle forekomster deler den
        API("geometry.assign_representation", self.f, product=t, representation=rep)
        self._pset(t, "ViddeArch_Import", {"Kilde": os.path.basename(sti)})
        return t

    def importer(self, sti, punkt, etasje_id, valgte=None, navn=None, enhet=1.0, opp="z", vinkel=0.0, hoyde=None):
        """Importerer fra fil og plasserer ved punktet i etasjen. IFC: de valgte objektene/typene (alle om ingen er valgt)."""
        ext = os.path.splitext(sti)[1].lower()
        e, kote, _ = self._etasje_info(etasje_id)

        def plasser(el, dx=0.0, dy=0.0):
            import math
            a = math.radians(vinkel)
            m = np.array([[math.cos(a), -math.sin(a), 0, punkt[0] + dx], [math.sin(a), math.cos(a), 0, punkt[1] + dy], [0, 0, 1, kote], [0, 0, 0, 1]], float)
            API("geometry.edit_object_placement", self.f, product=el, matrix=m, is_si=True)
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])

        def fn():
            nye = set()
            if ext == ".ifc":
                lib = ifcopenshell.open(sti)
                kandidater = [lib.by_guid(g) for g in valgte] if valgte else (list(lib.by_type("IfcTypeProduct")) or [x for k in KLASSER for x in lib.by_type(k)])
                dx = 0.0
                for k in kandidater:
                    ny = API("project.append_asset", self.f, library=lib, element=k)
                    if ny.is_a("IfcTypeProduct"):
                        kl = ny.is_a()[:-4] if ny.is_a().endswith("Type") else "IfcFurniture"
                        try:
                            el = API("root.create_entity", self.f, ifc_class=kl, name=ny.Name)
                        except Exception:
                            el = API("root.create_entity", self.f, ifc_class="IfcFurniture", name=ny.Name)
                        API("type.assign_type", self.f, related_objects=[el], relating_type=ny)
                    else:
                        el = ny
                    plasser(el, dx)
                    nye.add(el.GlobalId)
                    dx += 1.2
            elif ext in CAD:
                blokker = valgte or ["*"]
                dx = 0.0
                for bk in blokker:
                    info = next((b for b in self._cad_forhandsvis(sti)["blokker"] if b["id"] == str(bk)), None)
                    nv = navn if (navn and len(blokker) == 1) else ((info or {}).get("navn") if bk != "*" else None) or os.path.splitext(os.path.basename(sti))[0]
                    t = self._cad_type(sti, bk, nv, enhet, hoyde)
                    el = API("root.create_entity", self.f, ifc_class="IfcFurniture", name=t.Name)
                    API("type.assign_type", self.f, related_objects=[el], relating_type=t)
                    plasser(el, dx)
                    nye.add(el.GlobalId)
                    dx += 1.2
            else:
                t = self._mesh_type(sti, navn or os.path.splitext(os.path.basename(sti))[0], enhet, opp)
                el = API("root.create_entity", self.f, ifc_class="IfcFurniture", name=t.Name)
                API("type.assign_type", self.f, related_objects=[el], relating_type=t)
                plasser(el)
                nye.add(el.GlobalId)
            return {"nye": sorted(nye)}, nye
        return self.kjor(fn)

    # ---------- mitt bibliotek ----------
    @staticmethod
    def mitt_bibliotek(mappe):
        ut = []
        if mappe and os.path.isdir(mappe):
            for n in sorted(os.listdir(mappe)):
                if os.path.splitext(n)[1].lower() in FORMATER:
                    meta = {}
                    mp = os.path.join(mappe, n + ".json")
                    if os.path.exists(mp):
                        try:
                            meta = json.load(open(mp))
                        except Exception:
                            meta = {}
                    ut.append({"fil": os.path.join(mappe, n), "navn": meta.get("navn") or os.path.splitext(n)[0], "kategori": meta.get("kategori") or "Importert",
                               "enhet": meta.get("enhet", 1.0), "opp": meta.get("opp", "z"), "storrelse": meta.get("storrelse"),
                               "valgte": meta.get("valgte"), "hoyde": meta.get("hoyde")})
        return {"objekter": ut}

    def legg_i_bibliotek(self, sti, mappe, navn, kategori="Importert", enhet=1.0, opp="z", valgte=None, hoyde=None):
        os.makedirs(mappe, exist_ok=True)
        mal = os.path.join(mappe, os.path.basename(sti))
        if os.path.abspath(sti) != os.path.abspath(mal):
            shutil.copy2(sti, mal)
            if sti.lower().endswith(".gltf"):
                # ta med .bin og teksturer som ligger ved siden av
                for n in os.listdir(os.path.dirname(sti)):
                    if n.lower().endswith((".bin", ".png", ".jpg", ".jpeg")):
                        shutil.copy2(os.path.join(os.path.dirname(sti), n), os.path.join(mappe, n))
        st = None
        try:
            st = self.importer_forhandsvis(mal).get("storrelse")
        except Exception:
            pass
        if mal.lower().endswith(CAD):
            # én tegning kan gi flere bibliotekdeler (én per blokk): metadata per blokk-valg
            base, ext_ = os.path.splitext(mal)
            if valgte and len(valgte) == 1 and valgte[0] != "*":
                ny = f"{base} – {''.join(c for c in navn if c.isalnum() or c in ' -_')}{ext_}"
                if not os.path.exists(ny):
                    shutil.copy2(mal, ny)
                mal = ny
        json.dump({"navn": navn, "kategori": kategori, "enhet": enhet, "opp": opp, "storrelse": st, "valgte": valgte, "hoyde": hoyde}, open(mal + ".json", "w"))
        return {"fil": mal}


class EgneObjekter:
    """Egne objekter (som «Lagre utvalg som objekt» i ArchiCAD): delene som er valgt, lagres som én bibliotekdel i
    Mitt bibliotek (en liten IFC-fil med en type og formen), og kan settes inn igjen med Objekt-verktøyet eller
    importen – i dette og andre prosjekter. Origo er nederst i midten av utvalget."""

    def lagre_som_objekt(self, ids, mappe, navn, kategori="Egne objekter", klasse="IfcFurnitureType"):
        import re
        import ifcopenshell.api as _api
        navn = str(navn or "").strip()
        if not navn:
            raise ValueError("Objektet må ha et navn")
        if klasse not in ("IfcFurnitureType", "IfcBuildingElementProxyType", "IfcSanitaryTerminalType", "IfcLightFixtureType"):
            raise ValueError("Ukjent objekttype")
        deler = []
        for g in ids or []:
            try:
                el = self.f.by_guid(g)
            except RuntimeError:
                continue
            if el.is_a("IfcOpeningElement") or el.is_a("IfcSpace") or el.is_a("IfcAnnotation"):
                continue
            mh = self._mesh(el)
            if mh:
                deler.append((el, mh[0], mh[1]))
        if not deler:
            raise ValueError("Velg delene som skal bli et objekt (vegger, møbler, søyler …)")
        alle = np.vstack([v for _, v, _ in deler])
        base = np.array([(alle[:, 0].min() + alle[:, 0].max()) / 2, (alle[:, 1].min() + alle[:, 1].max()) / 2, alle[:, 2].min()])
        st = (alle.max(axis=0) - alle.min(axis=0)).tolist()
        os.makedirs(mappe, exist_ok=True)
        filnavn = re.sub(r"[^\w\- .]", "", navn).strip() or "Objekt"
        sti = os.path.join(mappe, filnavn + ".ifc")
        n = 2
        while os.path.exists(sti):
            sti = os.path.join(mappe, f"{filnavn} {n}.ifc")
            n += 1
        lib = _api.run("project.create_file", version="IFC4")
        _api.run("root.create_entity", lib, ifc_class="IfcProject", name=navn)
        mm = _api.run("unit.add_si_unit", lib, unit_type="LENGTHUNIT", prefix="MILLI")
        _api.run("unit.assign_unit", lib, units=[mm])
        modell = _api.run("context.add_context", lib, context_type="Model")
        body = _api.run("context.add_context", lib, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=modell)
        items = []
        for el, V, F in deler:
            pl = lib.createIfcCartesianPointList3D([tuple(float(c) * 1000.0 for c in (p - base)) for p in V])
            fs = lib.createIfcTriangulatedFaceSet(pl, None, True, [tuple(int(i) + 1 for i in f) for f in F], None)
            farge = self._farge_av_del(el)
            try:
                stil = _api.run("style.add_style", lib, name=f"{el.Name or el.is_a()}")
                _api.run("style.add_surface_style", lib, style=stil, ifc_class="IfcSurfaceStyleShading",
                         attributes={"SurfaceColour": {"Name": None, "Red": farge[0], "Green": farge[1], "Blue": farge[2]}})
                _api.run("style.assign_item_style", lib, item=fs, style=stil)
            except Exception:
                pass
            items.append(fs)
        rep = lib.createIfcShapeRepresentation(body, "Body", "Tessellation", items)
        t = _api.run("root.create_entity", lib, ifc_class=klasse, name=navn)
        _api.run("geometry.assign_representation", lib, product=t, representation=rep)
        ps = _api.run("pset.add_pset", lib, product=t, name="ViddeArch_Objekt")
        _api.run("pset.edit_pset", lib, pset=ps, properties={"Kategori": str(kategori or "Egne objekter"), "Deler": len(deler),
                                                              "Kilde": ", ".join(sorted({el.is_a() for el, _, _ in deler}))})
        lib.write(sti)
        json.dump({"navn": navn, "kategori": kategori or "Egne objekter", "enhet": 1.0, "opp": "z", "storrelse": st, "egen": True}, open(sti + ".json", "w"))
        return {"fil": sti, "navn": navn, "storrelse": st, "deler": len(deler)}

    def _farge_av_del(self, el):
        m = uel.get_material(el, should_inherit=True)
        try:
            if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
                m = m.ForLayerSet
            if m is not None and m.is_a("IfcMaterialLayerSet") and m.MaterialLayers:
                m = m.MaterialLayers[0].Material
            if m is not None and m.is_a("IfcMaterial"):
                f = self._mat_farge(m)
                if f:
                    return f
        except Exception:
            pass
        return [0.8, 0.8, 0.8]

    @staticmethod
    def slett_fra_bibliotek(fil):
        if not fil or not os.path.isfile(fil) or os.path.splitext(fil)[1].lower() not in FORMATER:
            raise ValueError("Fant ikke objektet i biblioteket")
        os.remove(fil)
        if os.path.exists(fil + ".json"):
            os.remove(fil + ".json")
        return {"slettet": fil}
