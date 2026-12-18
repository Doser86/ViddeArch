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
FORMATER = (".ifc", ".obj", ".glb", ".gltf")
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
    def importer_forhandsvis(self, sti):
        """Hva filen inneholder: for IFC listen over objekter og typer, for nett størrelsen."""
        ext = os.path.splitext(sti)[1].lower()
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
        v, fl = (les_obj(sti) if ext == ".obj" else les_gltf(sti))
        if not len(v):
            raise ValueError("Fant ingen trekanter i filen")
        st = (v.max(axis=0) - v.min(axis=0)).tolist()
        return {"format": ext[1:], "trekanter": int(len(fl)), "storrelse": st}

    def _mesh_type(self, sti, navn, enhet=1.0, opp="z", klasse="IfcFurnitureType"):
        ext = os.path.splitext(sti)[1].lower()
        v, fl = (les_obj(sti) if ext == ".obj" else les_gltf(sti))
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

    def importer(self, sti, punkt, etasje_id, valgte=None, navn=None, enhet=1.0, opp="z", vinkel=0.0):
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
                               "enhet": meta.get("enhet", 1.0), "opp": meta.get("opp", "z"), "storrelse": meta.get("storrelse")})
        return {"objekter": ut}

    def legg_i_bibliotek(self, sti, mappe, navn, kategori="Importert", enhet=1.0, opp="z"):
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
        json.dump({"navn": navn, "kategori": kategori, "enhet": enhet, "opp": opp, "storrelse": st}, open(mal + ".json", "w"))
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
