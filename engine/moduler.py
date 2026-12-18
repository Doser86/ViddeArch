# ViddeArch – kopiering med dører og vinduer, kopier til etasjer, og moduler (like leiligheter):
# én original og mange kopier som kan oppdateres fra originalen, som hotlink-moduler i ArchiCAD.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import json
import math
import uuid

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run


def _T(dx=0.0, dy=0.0, dz=0.0, vinkel=0.0, senter=(0.0, 0.0)):
    """Transformasjon i meter: roter om senter i planet, så flytt."""
    a = math.radians(vinkel)
    c, s = math.cos(a), math.sin(a)
    R = np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)
    S = np.eye(4); S[0, 3], S[1, 3] = senter
    Si = np.eye(4); Si[0, 3], Si[1, 3] = -senter[0], -senter[1]
    F = np.eye(4); F[:3, 3] = (dx, dy, dz)
    return F @ S @ R @ Si


class Moduler:
    def _abs(self, el):
        m = upl.get_local_placement(el.ObjectPlacement).copy()
        m[:3, 3] *= self.skala
        return m

    def _ut_av_grupper(self, el):
        # copy_class tar med gruppemedlemskap: en kopi skal ikke høre til originalens gruppe
        for rel in list(getattr(el, "HasAssignments", []) or []):
            if rel.is_a("IfcRelAssignsToGroup") and rel.RelatingGroup.ObjectType != "ARBEIDSARK":  # arbeidsarket beholdes
                API("group.unassign_group", self.f, products=[el], group=rel.RelatingGroup)

    def _kopier_med_apninger(self, ids, T, etasje=None):
        """Kopierer delene med transformasjonen T (4×4, meter). Vegger får med seg åpninger, dører og vinduer.
        etasje: flytt kopiene til denne etasjen (ellers samme etasje som originalen). Gir {original: kopi}."""
        kart = {}
        for gid in ids:
            el = self.f.by_guid(gid)
            if el.is_a("IfcOpeningElement") or getattr(el, "FillsVoids", None) or not getattr(el, "ObjectPlacement", None):
                continue
            m = self._abs(el)
            ny = self._kopi_med_form(el)
            self._ut_av_grupper(ny)
            beh = etasje if etasje is not None else self._beholder(el)
            if beh is not None:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[ny])
            API("geometry.edit_object_placement", self.f, product=ny, matrix=T @ m, is_si=True)
            kart[gid] = ny
            for rel in list(getattr(el, "HasOpenings", []) or []):
                op = rel.RelatedOpeningElement
                mo = self._abs(op)
                nop = API("root.copy_class", self.f, product=op)
                if op.Representation is not None:
                    nop.Representation = ifcopenshell.util.element.copy_deep(self.f, op.Representation, exclude=["IfcGeometricRepresentationContext"])
                API("geometry.edit_object_placement", self.f, product=nop, matrix=T @ mo, is_si=True)
                API("feature.add_feature", self.f, feature=nop, element=ny)
                for fr in list(getattr(op, "HasFillings", []) or []):
                    fyll = fr.RelatedBuildingElement
                    mf = self._abs(fyll)
                    nf = self._kopi_med_form(fyll)
                    self._ut_av_grupper(nf)
                    if beh is not None:
                        API("spatial.assign_container", self.f, relating_structure=beh, products=[nf])
                    API("geometry.edit_object_placement", self.f, product=nf, matrix=T @ mf, is_si=True)
                    API("feature.add_filling", self.f, opening=nop, element=nf)
                    kart[fyll.GlobalId] = nf
        for ny in kart.values():
            if ny.is_a("IfcWall"):
                try:
                    self._regenerer_vegg(ny)
                except Exception:
                    pass
        return kart

    # ---------- kopier ----------
    def kopier_full(self, ids, dx, dy, antall=1):
        """Kopier med dører og vinduer, eventuelt flere ganger på rad."""
        def fn():
            nye = set()
            for i in range(1, int(antall) + 1):
                nye |= {x.GlobalId for x in self._kopier_med_apninger(ids, _T(dx * i, dy * i)).values()}
            return {"nye": sorted(nye)}, nye
        return self.kjor(fn)

    def kopier_til_etasjer(self, ids, etasjer):
        """Kopierer delene til andre etasjer på samme sted i planen (like etasjer i blokk eller oppgang)."""
        def fn():
            nye = set()
            kilde = {}
            for gid in ids:
                b = self._beholder(self.f.by_guid(gid))
                kilde[gid] = self.etasje_kote(b) if b is not None and b.is_a("IfcBuildingStorey") else 0.0
            for eid in etasjer:
                e = self.etasje(eid)
                kz = self.etasje_kote(e)
                grupper = {}
                for gid in ids:
                    grupper.setdefault(kilde[gid], []).append(gid)
                for z0, liste in grupper.items():
                    nye |= {x.GlobalId for x in self._kopier_med_apninger(liste, _T(dz=kz - z0), etasje=e).values()}
            return {"nye": sorted(nye)}, nye
        return self.kjor(fn)

    # ---------- moduler ----------
    def _moduler(self):
        ut = []
        for g in self.f.by_type("IfcGroup"):
            d = uel.get_pset(g, "ViddeArch_Modul") or {}
            if d.get("Id"):
                ut.append((g, d))
        return ut

    def _medlemmer(self, g):
        ids = []
        for rel in getattr(g, "IsGroupedBy", []) or []:
            ids += [x.GlobalId for x in rel.RelatedObjects if hasattr(x, "GlobalId") and x.is_a("IfcElement")]
        return ids

    def moduler(self):
        ut = {}
        for g, d in self._moduler():
            m = ut.setdefault(d["Id"], {"id": d["Id"], "navn": d.get("Navn") or "Modul", "original": None, "kopier": []})
            rad = {"gruppe": g.GlobalId, "antall": len(self._medlemmer(g)), "etasje": d.get("Etasje") or ""}
            if d.get("Rolle") == "original":
                m["original"] = rad
            else:
                m["kopier"].append(rad)
        return {"moduler": list(ut.values())}

    def lag_modul(self, ids, navn="Leilighet"):
        """Gjør delene til en modul. Dører og vinduer i veggene følger med automatisk."""
        def fn():
            alle = set(ids)
            for gid in ids:
                for rel in getattr(self.f.by_guid(gid), "HasOpenings", []) or []:
                    for fr in rel.RelatedOpeningElement.HasFillings or []:
                        alle.add(fr.RelatedBuildingElement.GlobalId)
            g = API("root.create_entity", self.f, ifc_class="IfcGroup", name=f"Modul {navn}")
            API("group.assign_group", self.f, products=[self.f.by_guid(i) for i in alle], group=g)
            mid = uuid.uuid4().hex[:12]
            beh = self._beholder(self.f.by_guid(ids[0]))
            self._pset(g, "ViddeArch_Modul", {"Id": mid, "Navn": navn, "Rolle": "original", "Transform": json.dumps(np.eye(4).tolist()),
                                              "Etasje": beh.Name if beh is not None else ""})
            return {"id": mid, "gruppe": g.GlobalId}, set()
        return self.kjor(fn)[0]

    def legg_til_modul(self, modul_id, ids):
        def fn():
            for g, d in self._moduler():
                if d["Id"] == modul_id and d.get("Rolle") == "original":
                    API("group.assign_group", self.f, products=[self.f.by_guid(i) for i in ids], group=g)
                    return {"antall": len(ids)}, set()
            raise ValueError("Fant ikke modulen")
        return self.kjor(fn)[0]

    def plasser_modul(self, modul_id, dx=0.0, dy=0.0, vinkel=0.0, etasje=None, speil=False):
        """Plasserer en kopi av modulen, flyttet og rotert i forhold til originalen, eventuelt i en annen etasje."""
        orig = next(((g, d) for g, d in self._moduler() if d["Id"] == modul_id and d.get("Rolle") == "original"), None)
        if orig is None:
            raise ValueError("Fant ikke modulen")
        g0, d0 = orig
        ids = self._medlemmer(g0)
        # rotasjonssenter: midt i modulens fotavtrykk
        xs, ys, z0s = [], [], []
        for gid in ids:
            m = self._abs(self.f.by_guid(gid))
            xs.append(m[0][3]); ys.append(m[1][3])
            b = self._beholder(self.f.by_guid(gid))
            z0s.append(self.etasje_kote(b) if b is not None and b.is_a("IfcBuildingStorey") else 0.0)
        senter = (float(np.mean(xs)), float(np.mean(ys))) if xs else (0.0, 0.0)
        e = self.etasje(etasje) if etasje else None
        dz = (self.etasje_kote(e) - min(z0s)) if e is not None and z0s else 0.0
        T = _T(dx, dy, dz, vinkel, senter)

        def fn():
            kart = self._kopier_med_apninger([i for i in ids if not getattr(self.f.by_guid(i), "FillsVoids", None)], T, etasje=e)
            g = API("root.create_entity", self.f, ifc_class="IfcGroup", name=f"Modul {d0.get('Navn')} (kopi)")
            API("group.assign_group", self.f, products=list(kart.values()), group=g)
            self._pset(g, "ViddeArch_Modul", {"Id": modul_id, "Navn": d0.get("Navn"), "Rolle": "kopi", "Transform": json.dumps(T.tolist()),
                                              "Etasje": (e.Name if e is not None else d0.get("Etasje") or "")})
            nye = {x.GlobalId for x in kart.values()}
            return {"gruppe": g.GlobalId, "nye": sorted(nye)}, nye
        return self.kjor(fn)

    def oppdater_moduler(self, modul_id):
        """Bygger alle kopiene på nytt fra originalen, med hver kopis plassering. Endringer i originalen kommer med."""
        orig = next(((g, d) for g, d in self._moduler() if d["Id"] == modul_id and d.get("Rolle") == "original"), None)
        if orig is None:
            raise ValueError("Fant ikke modulen")
        g0, d0 = orig
        ids = [i for i in self._medlemmer(g0) if not getattr(self.f.by_guid(i), "FillsVoids", None)]

        def fn():
            berort, borte = set(), set()
            for g, d in self._moduler():
                if d["Id"] != modul_id or d.get("Rolle") != "kopi":
                    continue
                T = np.array(json.loads(d.get("Transform") or "[]") or np.eye(4).tolist(), float)
                gamle = self._medlemmer(g)
                etasje = None
                if gamle:
                    etasje = self._beholder(self.f.by_guid(gamle[0]))
                for gid in gamle:
                    el = self.f.by_guid(gid)
                    for rel in list(getattr(el, "HasOpenings", []) or []):
                        try:
                            API("root.remove_product", self.f, product=rel.RelatedOpeningElement)
                        except Exception:
                            pass
                for gid in gamle:
                    try:
                        API("root.remove_product", self.f, product=self.f.by_guid(gid))
                        borte.add(gid)
                    except Exception:
                        pass
                kart = self._kopier_med_apninger(ids, T, etasje=etasje if etasje is not None and etasje.is_a("IfcBuildingStorey") else None)
                API("group.assign_group", self.f, products=list(kart.values()), group=g)
                berort |= {x.GlobalId for x in kart.values()}
            return {"oppdatert": len(berort), "borte": sorted(borte)}, berort | borte
        return self.kjor(fn)

    def loesriv(self, gruppe_gid):
        """Gjør en kopi til vanlige deler (den oppdateres ikke lenger fra originalen)."""
        def fn():
            g = self.f.by_guid(gruppe_gid)
            API("group.remove_group", self.f, group=g)
            return {"ok": True}, set()
        return self.kjor(fn)[0]
