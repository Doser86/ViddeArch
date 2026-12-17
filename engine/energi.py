# ViddeArch – steg 6: energigrunnlag. Arealer og U-verdier fra modellen per bygningsdel og retning,
# sum U·A, og eksport (Excel og forenklet gbXML). Dette er IKKE en beregning etter NS 3031 – den lages
# når standarden er kjøpt. Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import datetime
import math
import uuid
from xml.sax.saxutils import escape

import numpy as np
import ifcopenshell.util.element as uel


def _retning(nx, ny):
    """Himmelretning for en ytterflate med normal (nx, ny), der y er nord i modellen."""
    v = (math.degrees(math.atan2(nx, ny)) + 360) % 360  # 0 = nord, 90 = øst
    navn = ["Nord", "Nordøst", "Øst", "Sørøst", "Sør", "Sørvest", "Vest", "Nordvest"]
    return navn[int(((v + 22.5) % 360) // 45)], v


class Energi:
    def _uverdi(self, el):
        return self._felles(el, "ThermalTransmittance")

    def _bygg_midt(self):
        pts = []
        for w in self.alle("IfcWall"):
            a = self._vegg_akse(w)
            if a:
                pts += [a[0][:2], a[1][:2]]
        return np.mean(np.array(pts, float), axis=0) if pts else np.zeros(2)

    def energigrunnlag(self):
        midt = self._bygg_midt()
        deler = []
        mangler = []

        def legg(el, del_, areal, u, retning=None, vinkel=None):
            rad = {"id": el.GlobalId, "del": del_, "navn": el.Name or "", "type": (uel.get_type(el).Name if uel.get_type(el) else ""),
                   "etasje": self._etasje_navn(el), "areal": float(areal), "u": u, "ua": float(areal) * u if u else None,
                   "retning": retning, "vinkel": vinkel}
            deler.append(rad)
            if not u:
                mangler.append(rad)

        for w in self.alle("IfcWall"):
            if self._felles(w, "IsExternal") is not True:
                continue
            m, k = self.mengde(w)
            a = self._vegg_akse(w)
            ret = vink = None
            if a:
                dx, dy = a[1][0] - a[0][0], a[1][1] - a[0][1]
                L = math.hypot(dx, dy) or 1
                nx, ny = dy / L, -dx / L
                mp = np.array([(a[0][0] + a[1][0]) / 2, (a[0][1] + a[1][1]) / 2])
                if np.dot(mp - midt, [nx, ny]) < 0:
                    nx, ny = -nx, -ny
                ret, vink = _retning(nx, ny)
            legg(w, "Yttervegg", m.get("arealNetto", 0), self._uverdi(w), ret, vink)
            # vinduer og dører i veggen får samme retning
            for r in getattr(w, "HasOpenings", []) or []:
                for fyll in [x.RelatedBuildingElement for x in (getattr(r.RelatedOpeningElement, "HasFillings", []) or [])]:
                    mm, _ = self.mengde(fyll)
                    legg(fyll, "Vindu" if fyll.is_a("IfcWindow") else "Dør", mm.get("arealNetto", 0), self._uverdi(fyll), ret, vink)
        for t in self.alle("IfcRoof"):
            m, _ = self.mengde(t)
            legg(t, "Tak", m.get("arealNetto", 0), self._uverdi(t))
        for s in self.alle("IfcSlab"):
            pt = getattr(s, "PredefinedType", None)
            if pt == "ROOF":
                m, _ = self.mengde(s)
                legg(s, "Tak", m.get("arealNetto", 0), self._uverdi(s))
            elif pt == "BASESLAB" or (self._felles(s, "IsExternal") is True):
                m, _ = self.mengde(s)
                legg(s, "Gulv mot grunn/ute", m.get("arealNetto", 0), self._uverdi(s))
        # oppvarmet areal: rommene, ellers BTA
        bra = sum((self.rom_info(r)["rom"].get("areal") or 0) for r in self.alle("IfcSpace"))
        kilde_bra = "rom"
        if not bra:
            bra = sum(b["bta"] for b in self.bta())
            kilde_bra = "BTA (ingen rom i modellen)"
        sum_ua = sum(d["ua"] for d in deler if d["ua"])
        per_del = {}
        for d in deler:
            p = per_del.setdefault(d["del"], {"del": d["del"], "areal": 0.0, "ua": 0.0, "uten": 0})
            p["areal"] += d["areal"]
            p["ua"] += d["ua"] or 0
            p["uten"] += 0 if d["u"] else 1
        per_retning = {}
        for d in deler:
            if d["retning"] and d["del"] in ("Vindu", "Dør"):
                per_retning[d["retning"]] = per_retning.get(d["retning"], 0) + d["areal"]
        vindu_dor = sum(d["areal"] for d in deler if d["del"] in ("Vindu", "Dør"))
        return {"deler": deler, "perDel": list(per_del.values()), "vinduPerRetning": per_retning, "mangler": len(mangler),
                "bra": bra, "braKilde": kilde_bra, "sumUA": sum_ua, "uaPerBra": (sum_ua / bra) if bra else None,
                "vinduDorAndel": (vindu_dor / bra) if bra else None}

    def gbxml(self, sti):
        """Forenklet gbXML (versjon 6.01) med rom og ytterflater (vegger med vinduer/dører, tak, gulv).
        Ikke prøvd mot SIMIEN; prøv også IFC-fila direkte."""
        e = self.energigrunnlag()
        midt = self._bygg_midt()
        x = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<gbXML xmlns="http://www.gbxml.org/schema" version="6.01" temperatureUnit="C" lengthUnit="Meters" areaUnit="SquareMeters" volumeUnit="CubicMeters" useSIUnitsForResults="true">',
             '<Campus id="campus"><Location><Name>ViddeArch</Name></Location>',
             f'<Building id="bygg" buildingType="Unknown"><Area>{e["bra"]:.2f}</Area>']
        for sp in self.alle("IfcSpace"):
            info = self.rom_info(sp)["rom"]
            m, _ = self.mengde(sp)
            x.append(f'<Space id="s_{sp.GlobalId}"><Name>{escape((info["nummer"] + " " + info["navn"]).strip())}</Name>'
                     f'<Area>{(info.get("areal") or 0):.2f}</Area><Volume>{(m.get("volum") or 0):.2f}</Volume></Space>')
        x.append("</Building>")

        def poly(pts):
            return "<PlanarGeometry><PolyLoop>" + "".join(f"<CartesianPoint><Coordinate>{p[0]:.4f}</Coordinate><Coordinate>{p[1]:.4f}</Coordinate><Coordinate>{p[2]:.4f}</Coordinate></CartesianPoint>" for p in pts) + "</PolyLoop></PlanarGeometry>"

        for w in self.alle("IfcWall"):
            if self._felles(w, "IsExternal") is not True:
                continue
            a = self._vegg_akse(w)
            if not a:
                continue
            H = self._vegg_hoyde(w)
            p0, p1 = np.array(a[0], float), np.array(a[1], float)
            z0 = float(p0[2])
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dy) or 1
            ux, uy = dx / L, dy / L
            nx, ny = uy, -ux
            if np.dot((p0[:2] + p1[:2]) / 2 - midt, [nx, ny]) < 0:
                nx, ny = -nx, -ny
            u = self._uverdi(w)
            ap = []
            for r in getattr(w, "HasOpenings", []) or []:
                for fyll in [q.RelatedBuildingElement for q in (getattr(r.RelatedOpeningElement, "HasFillings", []) or [])]:
                    B = self.tilm(fyll.OverallWidth or 0)
                    Hf = self.tilm(fyll.OverallHeight or 0)
                    import ifcopenshell.util.placement as upl
                    m = upl.get_local_placement(fyll.ObjectPlacement)
                    fx, fy, fz = m[0][3] * self.skala, m[1][3] * self.skala, m[2][3] * self.skala
                    s0 = (fx - p0[0]) * ux + (fy - p0[1]) * uy
                    pts = [(p0[0] + ux * s, p0[1] + uy * s, z) for s, z in ((s0, fz), (s0 + B, fz), (s0 + B, fz + Hf), (s0, fz + Hf))]
                    typ = "OperableWindow" if fyll.is_a("IfcWindow") else "NonSlidingDoor"
                    uf = self._uverdi(fyll)
                    ap.append(f'<Opening id="o_{fyll.GlobalId}" openingType="{typ}"><Name>{escape(fyll.Name or "")}</Name>{poly(pts)}'
                              + (f'<U-value unit="WPerSquareMeterK">{uf}</U-value>' if uf else "") + "</Opening>")
            pts = [(p0[0], p0[1], z0), (p1[0], p1[1], z0), (p1[0], p1[1], z0 + H), (p0[0], p0[1], z0 + H)]
            x.append(f'<Surface id="w_{w.GlobalId}" surfaceType="ExteriorWall"><Name>{escape(w.Name or "Yttervegg")}</Name>'
                     f'<RectangularGeometry><Azimuth>{_retning(nx, ny)[1]:.1f}</Azimuth><Tilt>90</Tilt><Width>{L:.3f}</Width><Height>{H:.3f}</Height></RectangularGeometry>'
                     + poly(pts) + "".join(ap) + (f'<U-value unit="WPerSquareMeterK">{u}</U-value>' if u else "") + "</Surface>")
        for el, typ in [(t, "Roof") for t in self.alle("IfcRoof")] + [(s, "SlabOnGrade") for s in self.alle("IfcSlab") if getattr(s, "PredefinedType", None) == "BASESLAB"]:
            mh = self._mesh(el)
            if not mh:
                continue
            v, f = mh
            A, n, _ = self._mesh_tall(v, f)
            velg = n[:, 2] > 0.2 if typ == "Roof" else n[:, 2] > 0.9
            for i, t in enumerate(np.where(velg)[0][:400]):
                x.append(f'<Surface id="{typ[0].lower()}_{el.GlobalId}_{i}" surfaceType="{typ}">' + poly(v[f[t]]) + "</Surface>")
        dato = datetime.datetime.now().isoformat(timespec="seconds")
        x += ["</Campus>", f'<DocumentHistory><CreatedBy programId="ViddeArch" date="{dato}" personId="ViddeArch"/></DocumentHistory>', "</gbXML>"]
        with open(sti, "w", encoding="utf-8") as fh:
            fh.write("\n".join(x))
        return {"sti": sti}
