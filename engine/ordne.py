# ViddeArch – ordne og finne deler: hev/senk, juster og fordel, lås, finn og velg, avrund og fas hjørner på flater.
import math
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.api
API = ifcopenshell.api.run

JUSTER = ("venstre", "hoyre", "topp", "bunn", "midtX", "midtY")


class Ordne:
    # ---------------------------------------------------------------- lås
    def er_last(self, el):
        return bool((uel.get_pset(el, "ViddeArch_Las") or {}).get("Last"))

    def las(self, ids, last=True):
        def fn():
            n = set()
            for gid in ids:
                try:
                    el = self.f.by_guid(gid)
                except RuntimeError:
                    continue
                self._pset(el, "ViddeArch_Las", {"Last": bool(last)})
                n.add(gid)
            return {"antall": len(n), "last": bool(last)}, n
        return self.kjor(fn)

    def sjekk_ulast(self, ids):
        """Stopper endring av låste deler med en forklaring (som i ArchiCAD)."""
        for gid in ids or []:
            try:
                el = self.f.by_guid(gid)
            except Exception:
                continue
            if self.er_last(el):
                navn = el.Name or el.is_a()
                raise ValueError(f"{navn} er låst. Lås den opp først (Rediger → Lås opp).")

    # ---------------------------------------------------------------- juster og fordel
    def _planboks(self, el):
        a = self._anno_punkter(el) if hasattr(self, "_anno_punkter") else None
        if a:
            p = np.array(a[1])
            return p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()
        mh = self._mesh(el)
        if not mh:
            return None
        v = mh[0]
        return float(v[:, 0].min()), float(v[:, 1].min()), float(v[:, 0].max()), float(v[:, 1].max())

    def juster(self, ids, kant):
        if kant not in JUSTER:
            raise ValueError("Ukjent justering")
        if len(ids) < 2:
            raise ValueError("Velg minst to deler for å justere")
        self.sjekk_ulast(ids)
        bokser = {gid: self._planboks(self.f.by_guid(gid)) for gid in ids}
        bokser = {k: v for k, v in bokser.items() if v}
        if len(bokser) < 2:
            raise ValueError("Velg minst to deler for å justere")
        B = list(bokser.values())
        mal = {"venstre": min(b[0] for b in B), "hoyre": max(b[2] for b in B), "bunn": min(b[1] for b in B), "topp": max(b[3] for b in B),
               "midtX": (min(b[0] for b in B) + max(b[2] for b in B)) / 2, "midtY": (min(b[1] for b in B) + max(b[3] for b in B)) / 2}[kant]
        flytt = {}
        for gid, b in bokser.items():
            dx = dy = 0.0
            if kant == "venstre":
                dx = mal - b[0]
            elif kant == "hoyre":
                dx = mal - b[2]
            elif kant == "bunn":
                dy = mal - b[1]
            elif kant == "topp":
                dy = mal - b[3]
            elif kant == "midtX":
                dx = mal - (b[0] + b[2]) / 2
            else:
                dy = mal - (b[1] + b[3]) / 2
            if abs(dx) > 1e-6 or abs(dy) > 1e-6:
                flytt[gid] = (dx, dy)
        return self._flytt_hver(flytt)

    def fordel(self, ids, akse="x"):
        """Lik avstand mellom delene langs x eller y; de to ytterste blir stående."""
        if len(ids) < 3:
            raise ValueError("Velg minst tre deler for å fordele")
        self.sjekk_ulast(ids)
        k0, k1 = (0, 2) if akse == "x" else (1, 3)
        bokser = sorted([(gid, b) for gid in ids if (b := self._planboks(self.f.by_guid(gid)))], key=lambda x: (x[1][k0] + x[1][k1]) / 2)
        if len(bokser) < 3:
            raise ValueError("Velg minst tre deler for å fordele")
        start, slutt = bokser[0][1][k1], bokser[-1][1][k0]
        midt = bokser[1:-1]
        bredde = sum(b[k1] - b[k0] for _, b in midt)
        luft = (slutt - start - bredde) / (len(midt) + 1)
        pos = start + luft
        flytt = {}
        for gid, b in midt:
            d = pos - b[k0]
            if abs(d) > 1e-6:
                flytt[gid] = (d, 0.0) if akse == "x" else (0.0, d)
            pos += (b[k1] - b[k0]) + luft
        return self._flytt_hver(flytt)

    def _flytt_hver(self, flytt):
        def fn():
            berort = set()
            for gid, (dx, dy) in flytt.items():
                _r, b = self.flytt([gid], dx, dy)
                berort |= set(b)
            return {"flyttet": list(flytt)}, berort
        return self.kjor(fn)

    # ---------------------------------------------------------------- finn og velg
    def finn(self, klasse="", typenavn="", lag="", materiale="", egenskap="", verdi="", etasje=None):
        ut = []
        for el in self.f.by_type("IfcProduct"):
            if el.is_a("IfcOpeningElement") or el.is_a("IfcBuildingStorey") or el.is_a("IfcSite") or el.is_a("IfcBuilding"):
                continue
            if not getattr(el, "Representation", None) and not el.is_a("IfcAnnotation"):
                continue
            if klasse and not el.is_a(klasse):
                continue
            if etasje:
                beh = uel.get_container(el) or (el.Decomposes[0].RelatingObject if getattr(el, "Decomposes", None) else None)
                if not beh or beh.GlobalId != etasje:
                    continue
            if typenavn:
                t = uel.get_type(el)
                if not t or typenavn.lower() not in (t.Name or "").lower():
                    continue
            if lag and self.lag_av(el) != lag:
                continue
            if materiale:
                navn = [l.get("materiale", "") for l in self._sjikt_av(el)] if hasattr(self, "_sjikt_av") else []
                m = uel.get_material(el, should_skip_usage=True)
                if m is not None and getattr(m, "Name", None):
                    navn.append(m.Name)
                if not any(materiale.lower() in (n or "").lower() for n in navn):
                    continue
            if egenskap:
                v = self._egenskap(el, egenskap) if hasattr(self, "_egenskap") else None
                if v is None or (verdi and verdi.lower() not in str(v).lower()):
                    continue
            ut.append(el.GlobalId)
        return {"ids": ut, "antall": len(ut)}

    # ---------------------------------------------------------------- avrund og fas
    def avrund_hjorner(self, gid, radius, fas=False, hjorner=None):
        """Avrunder (eller faser) hjørnene i en flate. hjorner = liste med indekser, ellers alle."""
        r = float(radius)
        if r <= 0:
            raise ValueError("Radien må være større enn 0")
        el = self.f.by_guid(gid)
        info = self._omriss_info(el)
        if info is None:
            raise ValueError("Formen til denne delen kan ikke endres med hjørnehåndtak")
        P = [np.array(p) for p in info[2]]
        n = len(P)
        valgte = set(range(n)) if hjorner is None else {int(i) % n for i in hjorner}
        ut = []
        for i in range(n):
            if i not in valgte:
                ut.append(P[i].tolist())
                continue
            a, b, c = P[i - 1], P[i], P[(i + 1) % n]
            u, w = a - b, c - b
            lu, lw = np.linalg.norm(u), np.linalg.norm(w)
            if lu < 1e-9 or lw < 1e-9:
                ut.append(b.tolist())
                continue
            u, w = u / lu, w / lw
            vinkel = math.acos(max(-1.0, min(1.0, float(np.dot(u, w)))))
            if vinkel < 1e-3 or abs(vinkel - math.pi) < 1e-3:
                ut.append(b.tolist())
                continue
            t = r / math.tan(vinkel / 2) if not fas else r
            if t > min(lu, lw) / 2 + 1e-9:
                raise ValueError("Radien er for stor for hjørnet – kantene er for korte")
            p1, p2 = b + u * t, b + w * t
            if fas:
                ut += [p1.tolist(), p2.tolist()]
                continue
            # bue fra p1 til p2 med sentrum på halveringslinjen
            h = (u + w) / np.linalg.norm(u + w)
            sentrum = b + h * (r / math.sin(vinkel / 2))
            a0 = math.atan2(p1[1] - sentrum[1], p1[0] - sentrum[0])
            a1 = math.atan2(p2[1] - sentrum[1], p2[0] - sentrum[0])
            da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            steg = max(4, int(abs(da) / math.radians(10)) + 1)
            for k in range(steg + 1):
                v = a0 + da * k / steg
                ut.append([sentrum[0] + r * math.cos(v), sentrum[1] + r * math.sin(v)])
        return self.endre_omriss(gid, ut)


class VeggHjorne:
    def avrund_vegghjorne(self, id1, id2, radius):
        """Avrunder hjørnet der to rette vegger møtes: begge kortes inn og en buet vegg av samme type,
        høyde og lagretning settes inn mellom dem (tangent til begge). Radius målt til referanselinjen."""
        r = float(radius)
        if r <= 0:
            raise ValueError("Radien må være større enn 0")
        if id1 == id2:
            raise ValueError("Velg to forskjellige vegger som møtes i et hjørne")
        try:
            w1, w2 = self.f.by_guid(id1), self.f.by_guid(id2)
        except RuntimeError:
            raise ValueError("Veggen finnes ikke i prosjektet lenger") from None
        for w in (w1, w2):
            if not w.is_a("IfcWall") or uel.get_pset(w, "ViddeArch_Bue"):
                raise ValueError("Avrunding av hjørner virker på to rette vegger")
        a1, a2 = self._vegg_akse(w1), self._vegg_akse(w2)
        if self._beholder(w1) != self._beholder(w2):
            raise ValueError("Veggene må stå i samme etasje")
        P1, Q1 = np.array(a1[0][:2], float), np.array(a1[1][:2], float)
        P2, Q2 = np.array(a2[0][:2], float), np.array(a2[1][:2], float)
        # hjørnet: skjæringen mellom aksene
        d1, d2 = Q1 - P1, Q2 - P2
        k = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(k) < 1e-9 * np.linalg.norm(d1) * np.linalg.norm(d2):
            raise ValueError("Veggene er parallelle og danner ikke noe hjørne")
        t = ((P2[0] - P1[0]) * d2[1] - (P2[1] - P1[1]) * d2[0]) / k
        C = P1 + t * d1
        # hvilken ende av hver vegg ligger i hjørnet
        e1 = "slutt" if np.linalg.norm(Q1 - C) < np.linalg.norm(P1 - C) else "start"
        e2 = "slutt" if np.linalg.norm(Q2 - C) < np.linalg.norm(P2 - C) else "start"
        naer1, fjern1 = (Q1, P1) if e1 == "slutt" else (P1, Q1)
        naer2, fjern2 = (Q2, P2) if e2 == "slutt" else (P2, Q2)
        if np.linalg.norm(naer1 - C) > 0.5 or np.linalg.norm(naer2 - C) > 0.5:
            raise ValueError("Veggene møtes ikke i et hjørne – endene må ligge i hjørnet")
        u1 = (fjern1 - C) / np.linalg.norm(fjern1 - C)
        u2 = (fjern2 - C) / np.linalg.norm(fjern2 - C)
        vinkel = math.acos(max(-1.0, min(1.0, float(np.dot(u1, u2)))))
        if vinkel < 1e-3 or abs(vinkel - math.pi) < 1e-3:
            raise ValueError("Veggene ligger på linje – det er ikke noe hjørne å avrunde")
        inn = r / math.tan(vinkel / 2)
        if inn > np.linalg.norm(fjern1 - C) - 0.05 or inn > np.linalg.norm(fjern2 - C) - 0.05:
            raise ValueError("Radien er for stor – veggene er for korte for denne avrundingen")
        T1, T2 = C + u1 * inn, C + u2 * inn
        b = (u1 + u2) / np.linalg.norm(u1 + u2)
        O = C + b * (r / math.sin(vinkel / 2))
        M = O - b * r
        # buen følger veggretningen: fra veggen som ender i hjørnet til veggen som starter der
        p_fra, p_til = (T1, T2) if e1 == "slutt" else (T2, T1)
        # referanselinje og høyde fra den første veggen
        ref = "ute"
        m = uel.get_material(w1, should_skip_usage=False)
        if m is not None and m.is_a("IfcMaterialLayerSetUsage"):
            T = sum(self.tilm(l.LayerThickness or 0) for l in m.ForLayerSet.MaterialLayers) or 0
            off = self.tilm(m.OffsetFromReferenceLine or 0)
            if T and abs(off + T / 2) < 1e-4:
                ref = "senter"
            elif T and abs(off + T) < 1e-4:
                ref = "inne"
        typ = uel.get_type(w1)
        topp = (uel.get_pset(w1, "ViddeArch_Topp") or {}).get("TilEtasjenOver")
        hoyde = None if topp else self._vegg_hoyde(w1)
        etasje = self._beholder(w1)

        def fn():
            berort = set()
            # hjørneskjøten mellom de to veggene oppheves, ellers trekkes de tilbake til hjørnet
            for x, y in ((w1, w2), (w2, w1)):
                for rel in list(getattr(x, "ConnectedTo", []) or []):
                    if rel.is_a("IfcRelConnectsPathElements") and rel.RelatedElement == y:
                        API("geometry.disconnect_path", self.f, relating_element=x, related_element=y)
            for w, e, ny in ((w1, e1, T1), (w2, e2, T2)):
                res, b_ = self.strekk_vegg(w.GlobalId, e, ny.tolist())
                berort |= set(b_)
            res, b_ = self.buet_vegg(p_fra.tolist(), p_til.tolist(), M.tolist(), etasje.GlobalId,
                                     typ.GlobalId if typ is not None else None, hoyde, ref)
            berort |= set(b_)
            return {"id": res["id"], "radius": r}, berort
        return self.kjor(fn)
