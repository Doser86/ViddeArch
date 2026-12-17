# ViddeArch – steg 6: VVS og ventilasjon. Systemer, kanaler og rør (med bend), ventiler, aggregat, porter og lister.
# Alle mål inn er i meter. Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run

# system -> (IFC4 PredefinedType, farge, art)
SYSTEMER = {
    "Tilluft": ("VENTILATION", (0.35, 0.62, 0.95), "luft"),
    "Avtrekk": ("EXHAUST", (0.95, 0.78, 0.30), "luft"),
    "Kaldtvann": ("DOMESTICCOLDWATER", (0.25, 0.55, 0.95), "vann"),
    "Varmtvann": ("DOMESTICHOTWATER", (0.92, 0.30, 0.30), "vann"),
    "Spillvann": ("WASTEWATER", (0.55, 0.42, 0.30), "vann"),
    "Varme tur": ("HEATING", (0.95, 0.45, 0.20), "vann"),
    "Varme retur": ("HEATING", (0.80, 0.55, 0.85), "vann"),
    "Sprinkler": ("FIREPROTECTION", (0.85, 0.15, 0.20), "vann"),
}
VVS_KLASSER = ("IfcDuctSegment", "IfcDuctFitting", "IfcPipeSegment", "IfcPipeFitting", "IfcAirTerminal", "IfcUnitaryEquipment",
               "IfcFlowSegment", "IfcFlowFitting", "IfcFlowTerminal", "IfcEnergyConversionDevice")


class VVS:
    def _vvs_system(self, navn):
        ifc2x3 = self.f.schema == "IFC2X3"
        klasse = "IfcSystem" if ifc2x3 else "IfcDistributionSystem"
        for s in self.alle(klasse):
            if s.Name == navn and (ifc2x3 or not s.is_a("IfcDistributionCircuit")):
                return s
        s = API("system.add_system", self.f, ifc_class=klasse)
        s.Name = navn
        if not ifc2x3 and navn in SYSTEMER:
            try:
                s.PredefinedType = SYSTEMER[navn][0]
            except Exception:
                pass
        self._pset(s, "ViddeArch_VVS", {"System": navn})
        return s

    def vvs_systemer(self):
        ut = []
        ifc2x3 = self.f.schema == "IFC2X3"
        for s in self.alle("IfcSystem" if ifc2x3 else "IfcDistributionSystem"):
            if s.is_a("IfcDistributionCircuit") or (ifc2x3 and uel.get_pset(s, "ViddeArch_Kurs")):
                continue
            ut.append({"id": s.GlobalId, "navn": s.Name or "", "type": getattr(s, "PredefinedType", None) or ""})
        return {"systemer": ut, "standard": list(SYSTEMER.keys())}

    def _vvs_klasse(self, ifc4, objekttype):
        if self.f.schema == "IFC2X3":
            return {"IfcDuctSegment": "IfcFlowSegment", "IfcPipeSegment": "IfcFlowSegment", "IfcDuctFitting": "IfcFlowFitting",
                    "IfcPipeFitting": "IfcFlowFitting", "IfcAirTerminal": "IfcFlowTerminal", "IfcUnitaryEquipment": "IfcEnergyConversionDevice"}[ifc4], objekttype
        return ifc4, None

    def _profil(self, sb, form, d, b, h):
        P = self.tilp
        if form == "rund":
            return sb.profile(sb.circle(radius=P(d / 2)))
        return sb.profile(sb.rectangle(size=(P(b), P(h)), position=(-P(b) / 2, -P(h) / 2)))

    def kanal(self, punkter, etasje_id, system="Tilluft", form="rund", d=0.16, b=0.3, h=0.2, hoyde=2.6, art="kanal"):
        """Kanal (art='kanal') eller rør (art='ror') langs punktene, med senter i gitt høyde over gulv.
        Én del per rett strekk, og et bend der retningen endres. Delene kobles med porter."""
        if len(punkter) < 2:
            raise ValueError("Trenger minst to punkter")
        e, kote, eh = self._etasje_info(etasje_id)
        farge = SYSTEMER.get(system, ("", (0.6, 0.6, 0.65), ""))[1]
        seg_k, fit_k = ("IfcDuctSegment", "IfcDuctFitting") if art == "kanal" else ("IfcPipeSegment", "IfcPipeFitting")
        dim = d if form == "rund" else max(b, h)

        def fn():
            P = self.tilp
            sb = self._sb()
            sys_ = self._vvs_system(system)
            nye, forrige_port = [], None
            z = float(hoyde)
            for i in range(len(punkter) - 1):
                a, c = np.array(punkter[i], float), np.array(punkter[i + 1], float)
                L = float(np.linalg.norm(c - a))
                if L < 1e-4:
                    continue
                u = (c - a) / L
                prof = self._profil(sb, form, d, b, h)
                item = sb.extrude(prof, magnitude=P(L), position=(0.0, 0.0, 0.0),
                                  position_z_axis=(1.0, 0.0, 0.0), position_x_axis=(0.0, 1.0, 0.0))
                klasse, ot = self._vvs_klasse(seg_k, art)
                el = API("root.create_entity", self.f, ifc_class=klasse, name=("Kanal" if art == "kanal" else "Rør") + (f" Ø{round(d * 1000)}" if form == "rund" else f" {round(b * 1000)}×{round(h * 1000)}"))
                if ot:
                    el.ObjectType = ot
                API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [item]))
                self._plasser_si(el, self._ramme((a[0], a[1], kote + z), u))
                API("spatial.assign_container", self.f, relating_structure=e, products=[el])
                self._sett_materiale(el, f"{system}", "", farge)
                self._pset(el, "ViddeArch_VVS", {"System": system, "Form": form, "Diameter": float(d) if form == "rund" else None,
                                                 "Bredde": float(b) if form != "rund" else None, "Hoyde": float(h) if form != "rund" else None,
                                                 "Lengde": L, "Art": art, "Senterhoyde": z})
                API("system.assign_system", self.f, products=[el], system=sys_)
                p_inn, p_ut = self._porter(el)
                if forrige_port is not None and p_inn is not None:
                    try:
                        API("system.connect_port", self.f, port1=forrige_port, port2=p_inn, direction="NOTDEFINED")
                    except Exception:
                        pass
                forrige_port = p_ut
                nye.append(el.GlobalId)
                # bend i neste knekkpunkt
                if i < len(punkter) - 2:
                    c2 = np.array(punkter[i + 2], float)
                    v2 = c2 - c
                    if np.linalg.norm(v2) > 1e-4 and abs(float(np.dot(u, v2 / np.linalg.norm(v2)))) < 0.999:
                        kl, ot2 = self._vvs_klasse(fit_k, "bend")
                        bend = API("root.create_entity", self.f, ifc_class=kl, name="Bend")
                        if ot2:
                            bend.ObjectType = ot2
                        elif hasattr(bend, "PredefinedType"):
                            try:
                                bend.PredefinedType = "BEND"
                            except Exception:
                                pass
                        if form == "rund":
                            bitem = sb.sphere(P(d / 2 * 1.08)) if hasattr(sb, "sphere") else None
                        else:
                            bitem = None
                        if bitem is None:
                            s_ = dim * 1.08
                            bp = sb.profile(sb.rectangle(size=(P(s_), P(s_)), position=(-P(s_) / 2, -P(s_) / 2)))
                            bitem = sb.extrude(bp, magnitude=P(s_), position=(0.0, 0.0, -P(s_) / 2))
                        API("geometry.assign_representation", self.f, product=bend, representation=sb.get_representation(self.body, [bitem]))
                        self._plasser_si(bend, self._ramme((c[0], c[1], kote + z), u))
                        API("spatial.assign_container", self.f, relating_structure=e, products=[bend])
                        self._sett_materiale(bend, f"{system}", "", farge)
                        self._pset(bend, "ViddeArch_VVS", {"System": system, "Art": "bend"})
                        API("system.assign_system", self.f, products=[bend], system=sys_)
                        nye.append(bend.GlobalId)
            return {"ider": nye}, set(nye)
        return self.kjor(fn)

    def _porter(self, el):
        try:
            p1 = API("system.add_port", self.f, element=el)
            p2 = API("system.add_port", self.f, element=el)
            for p, retn in ((p1, "SINK"), (p2, "SOURCE")):
                try:
                    p.FlowDirection = retn
                except Exception:
                    pass
            return p1, p2
        except Exception:
            return None, None

    def ventil(self, punkt, etasje_id, system="Tilluft", luftmengde=50.0, d=0.125, hoyde=None):
        """Tilluft- eller avtrekksventil i taket (eller i gitt høyde). luftmengde i m³/h."""
        e, kote, eh = self._etasje_info(etasje_id)
        z = float(hoyde) if hoyde else eh - 0.05
        farge = SYSTEMER.get(system, ("", (0.8, 0.8, 0.8), ""))[1]

        def fn():
            P = self.tilp
            sb = self._sb()
            plate = sb.extrude(sb.profile(sb.circle(radius=P(d * 0.95))), magnitude=P(0.02), position=(0.0, 0.0, P(z - 0.02)))
            hals = sb.extrude(sb.profile(sb.circle(radius=P(d / 2))), magnitude=P(0.12), position=(0.0, 0.0, P(z)))
            klasse, ot = self._vvs_klasse("IfcAirTerminal", "ventil")
            el = API("root.create_entity", self.f, ifc_class=klasse, name=f"{system}sventil Ø{round(d * 1000)}")
            if ot:
                el.ObjectType = ot
            elif hasattr(el, "PredefinedType"):
                try:
                    el.PredefinedType = "DIFFUSER"
                except Exception:
                    pass
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [plate, hals]))
            self._plasser_si(el, self._ramme((punkt[0], punkt[1], kote), (1, 0)))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, f"{system}", "", farge)
            self._pset(el, "ViddeArch_VVS", {"System": system, "Art": "ventil", "Luftmengde": float(luftmengde), "Diameter": float(d)})
            if self.f.schema != "IFC2X3":
                self._pset(el, "Pset_AirTerminalOccurrence", {"AirFlowRate": float(luftmengde) / 3600.0})
            API("system.assign_system", self.f, products=[el], system=self._vvs_system(system))
            self._porter(el)
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    def aggregat(self, punkt, etasje_id, b=1.2, d=0.6, h=1.1, luftmengde=None):
        e, kote, eh = self._etasje_info(etasje_id)

        def fn():
            P = self.tilp
            sb = self._sb()
            item = sb.extrude(sb.profile(sb.rectangle(size=(P(b), P(d)), position=(-P(b) / 2, -P(d) / 2))), magnitude=P(h))
            klasse, ot = self._vvs_klasse("IfcUnitaryEquipment", "ventilasjonsaggregat")
            el = API("root.create_entity", self.f, ifc_class=klasse, name="Ventilasjonsaggregat")
            if ot:
                el.ObjectType = ot
            elif hasattr(el, "PredefinedType"):
                try:
                    el.PredefinedType = "AIRHANDLER"
                except Exception:
                    pass
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, [item]))
            self._plasser_si(el, self._ramme((punkt[0], punkt[1], kote), (1, 0)))
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, "Aggregat", "", (0.78, 0.8, 0.84))
            self._pset(el, "ViddeArch_VVS", {"System": "Aggregat", "Art": "aggregat", "Luftmengde": float(luftmengde) if luftmengde else None})
            for navn in ("Tilluft", "Avtrekk"):
                API("system.assign_system", self.f, products=[el], system=self._vvs_system(navn))
            return {"id": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)

    # ---------- lister ----------
    def er_vvs(self, el):
        return bool(uel.get_pset(el, "ViddeArch_VVS")) or any(el.is_a(k) for k in VVS_KLASSER if k not in ("IfcFlowTerminal", "IfcFlowSegment", "IfcFlowFitting")) \
            or (el.is_a("IfcFlowSegment") and not self.er_elektro(el))

    def vvsliste(self):
        """Lengder per system og dimensjon, antall bend, ventiler og luftmengder per rom."""
        from shapely.geometry import Point, Polygon
        strekk, ventiler = {}, []
        for el in self.f.by_type("IfcProduct"):
            d = uel.get_pset(el, "ViddeArch_VVS")
            if not d:
                continue
            art = d.get("Art")
            if art in ("kanal", "ror"):
                dim = f'Ø{round(d["Diameter"] * 1000)}' if d.get("Form") == "rund" else f'{round((d.get("Bredde") or 0) * 1000)}×{round((d.get("Hoyde") or 0) * 1000)}'
                k = (d.get("System") or "", "Kanal" if art == "kanal" else "Rør", dim)
                s = strekk.setdefault(k, {"system": k[0], "art": k[1], "dimensjon": k[2], "lengde": 0.0, "deler": 0, "bend": 0})
                s["lengde"] += float(d.get("Lengde") or 0)
                s["deler"] += 1
            elif art == "bend":
                for s in strekk.values():
                    pass
                k2 = (d.get("System") or "", "bend")
                strekk.setdefault(k2, {"system": k2[0], "art": "Bend", "dimensjon": "", "lengde": 0.0, "deler": 0, "bend": 0})["bend"] += 1
            elif art == "ventil":
                m = np.asarray(__import__("ifcopenshell.util.placement", fromlist=["x"]).get_local_placement(el.ObjectPlacement), float)
                ventiler.append({"id": el.GlobalId, "system": d.get("System") or "", "luftmengde": d.get("Luftmengde"), "etasje": self._etasje_navn(el),
                                 "xy": (m[0][3] * self.skala, m[1][3] * self.skala), "rom": ""})
        # ventiler -> rom (punkt i romomrisset)
        rom = []
        for sp in self.alle("IfcSpace"):
            info = self.rom_info(sp)["rom"]
            try:
                mh = self._mesh(sp)
                if not mh:
                    continue
                v, f = mh
                from shapely.ops import unary_union
                poly = unary_union([Polygon(v[t][:, :2]) for t in f if Polygon(v[t][:, :2]).area > 1e-8])
                rom.append((sp, info, poly))
            except Exception:
                continue
        perrom = {}
        for vt in ventiler:
            for sp, info, poly in rom:
                if poly.contains(Point(vt["xy"])):
                    vt["rom"] = f'{info["nummer"]} {info["navn"]}'.strip()
                    r = perrom.setdefault(sp.GlobalId, {"id": sp.GlobalId, "rom": vt["rom"], "areal": info.get("areal"), "tilluft": 0.0, "avtrekk": 0.0})
                    if vt["system"] == "Tilluft":
                        r["tilluft"] += vt["luftmengde"] or 0
                    elif vt["system"] == "Avtrekk":
                        r["avtrekk"] += vt["luftmengde"] or 0
                    break
        for v in ventiler:
            v.pop("xy", None)
        return {"strekk": sorted(strekk.values(), key=lambda s: (s["system"], s["art"], s["dimensjon"])), "ventiler": ventiler,
                "rom": sorted(perrom.values(), key=lambda r: r["rom"]), **self.vvs_systemer()}

    def _vvs_plan(self, el, zc):
        """Omriss sett ovenfra. Stiplet når delen ligger over kuttet (vanlig for kanaler i himling)."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        mh = self._mesh(el)
        if not mh:
            return []
        v, f = mh
        over = v[:, 2].min() > zc
        tri = [Polygon(v[t][:, :2]) for t in f]
        tri = [p for p in tri if p.is_valid and p.area > 1e-9]
        if not tri:
            return []
        omr = unary_union(tri)
        prim = []
        for g in getattr(omr, "geoms", [omr]):
            ringer = [g.exterior] + list(g.interiors)
            for r in ringer:
                c = list(r.coords)
                for a, b in zip(c, c[1:]):
                    prim.append({"t": "linje", "a": a, "b": b, "lag": "vvs", "stiplet": over})
        return prim
