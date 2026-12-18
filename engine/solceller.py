# Solcellepaneler på tak (IfcSolarDevice SOLARPANEL): fyller en takflate med paneler innenfor en kantavstand,
# utenom piper, takvinduer og andre hull. Flaten velges automatisk (den som vender mest mot sør) eller etter nummer.
import math
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.api
API = ifcopenshell.api.run


class Solceller:
    def _takflater(self, tak):
        """Takets toppflater: [(normal, punkt, polygon i (u, v), u, v, areal)] – én per plan."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        mh = self._mesh(tak)
        if not mh:
            raise ValueError("Fant ikke geometrien til taket")
        v, f = mh
        grupper = []
        for t in f:
            p = v[t]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            L = np.linalg.norm(n)
            if L < 1e-9:
                continue
            n = n / L
            if n[2] < 0.15:
                continue  # undersider og loddrette kanter
            d = float(n @ p[0])
            for g in grupper:
                if float(n @ g["n"]) > 0.9999 and abs(d - g["d"]) < 0.005:
                    g["tri"].append(p)
                    break
            else:
                grupper.append({"n": n, "d": d, "tri": [p]})
        ut = []
        for g in grupper:
            n = g["n"]
            u = np.cross([0.0, 0.0, 1.0], n)
            u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0.0, 0.0])
            vv = np.cross(n, u)
            o = g["tri"][0][0]
            poly = unary_union([Polygon([((q - o) @ u, (q - o) @ vv) for q in p]) for p in g["tri"]]).buffer(1e-5).buffer(-1e-5)
            if poly.area < 1.0:
                continue
            ut.append({"n": n, "o": o, "u": u, "v": vv, "poly": poly, "areal": float(poly.area)})
        # topplaget på taket: flatene som ligger øverst (ikke undersiden av utstikk o.l. med samme normal)
        return ut

    def _sorvendt(self, flate):
        info = self.prosjektinfo() if hasattr(self, "prosjektinfo") else {}
        a = math.radians(float((info or {}).get("nordvinkel") or 0))
        sor = np.array([math.sin(a), -math.cos(a)])
        h = flate["n"][:2]
        return float(h @ sor) / max(np.linalg.norm(h), 1e-9) if np.linalg.norm(h) > 1e-6 else 0.0

    def solceller(self, tak_id, flate=None, staende=True, bredde=1.134, hoyde=1.722, kant=0.3, watt=420):
        """Fyller én takflate med solcellepaneler. flate = nummer i takflatene (None = den som vender mest mot sør).
        staende: langsiden opp-ned langs fallet. kant: fri avstand til takkant, møne, piper og vinduer (m)."""
        tak = self.f.by_guid(tak_id)
        if not tak.is_a("IfcRoof"):
            raise ValueError("Velg et tak")
        bredde, hoyde, kant, watt = float(bredde), float(hoyde), float(kant), float(watt)
        if not (0.3 <= bredde <= 3 and 0.3 <= hoyde <= 3):
            raise ValueError("Panelet må være mellom 300 og 3000 mm")
        flater = self._takflater(tak)
        if not flater:
            raise ValueError("Taket har ingen flate som er stor nok til solceller")
        if flate is None:
            idx = max(range(len(flater)), key=lambda i: (round(self._sorvendt(flater[i]), 2), flater[i]["areal"]))
        else:
            idx = int(flate)
            if not (0 <= idx < len(flater)):
                raise ValueError("Takflaten finnes ikke")
        F = flater[idx]
        pw, ph = (bredde, hoyde) if staende else (hoyde, bredde)
        mellom = 0.02
        inne = F["poly"].buffer(-kant, join_style=2)
        if inne.is_empty:
            raise ValueError("Takflaten er for liten med denne kantavstanden")
        from shapely.geometry import box
        x0, y0, x1, y1 = inne.bounds
        nx = int((x1 - x0 + mellom) // (pw + mellom))
        ny = int((y1 - y0 + mellom) // (ph + mellom))
        # gridet sentreres på flaten; panelene som ikke får plass helt (hjørner, hull) hoppes over
        sx = x0 + ((x1 - x0) - (nx * (pw + mellom) - mellom)) / 2
        sy = y0 + ((y1 - y0) - (ny * (ph + mellom) - mellom)) / 2
        plass = []
        for j in range(ny):
            for i in range(nx):
                a, b = sx + i * (pw + mellom), sy + j * (ph + mellom)
                r = box(a, b, a + pw, b + ph)
                if inne.contains(r):
                    plass.append((a, b))
        if not plass:
            raise ValueError("Det er ikke plass til noen paneler på takflaten")
        P = self.tilp
        beh = self._beholder(tak)

        def fn():
            berort = set(self._fjern_solceller(tak))
            el = API("root.create_entity", self.f, ifc_class="IfcSolarDevice", name="Solcellepaneler", predefined_type="SOLARPANEL")
            items = []
            n, u = F["n"], F["u"]
            for a, b in plass:
                hj = F["o"] + F["u"] * a + F["v"] * b + n * 0.1  # 100 mm over taket (skinner og feste)
                pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([P(float(x)) for x in hj]),
                                                       self.f.createIfcDirection([float(x) for x in n]), self.f.createIfcDirection([float(x) for x in u]))
                prof = self.f.createIfcRectangleProfileDef("AREA", None, self.f.createIfcAxis2Placement2D(self.f.createIfcCartesianPoint([P(pw / 2), P(ph / 2)]), None), P(pw), P(ph))
                items.append(self.f.createIfcExtrudedAreaSolid(prof, pos, self.f.createIfcDirection([0.0, 0.0, 1.0]), P(0.035)))
            API("geometry.assign_representation", self.f, product=el, representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", items))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            stil = self._overflatestil("Solcellepanel", (0.08, 0.12, 0.22))
            for it in items:
                try:
                    API("style.assign_item_style", self.f, item=it, style=stil)
                except Exception:
                    pass
            if beh:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
            kwp = round(len(plass) * watt / 1000, 2)
            helning = round(math.degrees(math.acos(min(1.0, float(n[2])))), 1)
            self._pset(el, "ViddeArch_Solceller", {"Tak": tak.GlobalId, "Flate": idx if flate is not None else -1, "Staende": bool(staende), "Bredde": bredde,
                                                    "Hoyde": hoyde, "Kant": kant, "Watt": watt, "Antall": len(plass), "kWp": kwp})
            self._pset(el, "Pset_SolarDeviceTypeCommon", {"NominalPower": float(len(plass) * watt), "TotalArea": float(len(plass) * pw * ph)})
            return {"id": el.GlobalId, "antall": len(plass), "kwp": kwp, "helning": helning, "flate": idx, "flater": len(flater)}, berort | {el.GlobalId, tak.GlobalId}
        return self.kjor(fn)

    def _solceller_for(self, tak_guid):
        return [el for el in self.f.by_type("IfcSolarDevice") if (uel.get_pset(el, "ViddeArch_Solceller") or {}).get("Tak") == tak_guid]

    def _fjern_solceller(self, tak):
        borte = []
        for el in self._solceller_for(tak.GlobalId):
            borte.append(el.GlobalId)
            API("root.remove_product", self.f, product=el)
        return borte

    def solcelle_data(self, tak):
        el = self._solceller_for(tak.GlobalId)
        if not el:
            return None
        d = uel.get_pset(el[0], "ViddeArch_Solceller") or {}
        return {"flate": None if int(d.get("Flate", -1)) < 0 else int(d["Flate"]), "staende": bool(d.get("Staende", True)), "bredde": float(d.get("Bredde", 1.134)),
                "hoyde": float(d.get("Hoyde", 1.722)), "kant": float(d.get("Kant", 0.3)), "watt": float(d.get("Watt", 420)), "antall": int(d.get("Antall", 0)),
                "kwp": float(d.get("kWp", 0))}

    def fjern_solceller(self, tak_id):
        tak = self.f.by_guid(tak_id)

        def fn():
            b = self._fjern_solceller(tak)
            if not b:
                raise ValueError("Taket har ingen solceller")
            return {"fjernet": len(b)}, set(b) | {tak.GlobalId}
        return self.kjor(fn)
