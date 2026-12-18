# ViddeArch – plater og kubbing mellom bjelker (f.eks. mellom bjelkelaget på en balkong): velg bjelkene, så fylles
# hvert felt mellom to nabobjelker med plate (oppe, nede eller midt i høyden) eller kubbing med valgt c/c.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_MellomBjelker"


class MellomBjelker:
    def _bjelke_boks(self, el):
        """(retning, normal, senterlinje-offset, t0, t1, bredde, z-bunn, z-topp) for en rett, vannrett bjelke ut fra formen."""
        mh = self._mesh(el)
        if not mh:
            return None
        v = mh[0]
        xy = v[:, :2] - v[:, :2].mean(0)
        _, _, vt = np.linalg.svd(xy, full_matrices=False)
        d = vt[0] / np.linalg.norm(vt[0])
        if d[0] < -1e-9 or (abs(d[0]) < 1e-9 and d[1] < 0):
            d = -d
        nrm = np.array([-d[1], d[0]])
        ts = v[:, :2] @ d
        ns = v[:, :2] @ nrm
        return {"d": d, "n": nrm, "n0": float(ns.min()), "n1": float(ns.max()), "t0": float(ts.min()), "t1": float(ts.max()),
                "z0": float(v[:, 2].min()), "z1": float(v[:, 2].max())}

    def mellom_bjelker(self, ids, art="plate", plassering="topp", tykkelse=0.022, cc=0.6, materiale=None):
        """art: «plate» (heldekkende mellom bjelkene) eller «kubbing» (klosser med cc). plassering for plate: topp/bunn/midt."""
        if art not in ("plate", "kubbing"):
            raise ValueError("Velg plate eller kubbing")
        if plassering not in ("topp", "bunn", "midt"):
            raise ValueError("Plassering må være topp, bunn eller midt")
        tykkelse, cc = float(tykkelse), float(cc)
        if not (0.006 <= tykkelse <= 0.2):
            raise ValueError("Tykkelsen må være mellom 6 og 200 mm")
        if art == "kubbing" and not (0.2 <= cc <= 3.0):
            raise ValueError("Kubbingen må stå mellom 200 og 3000 mm fra hverandre")
        bj = []
        for g in ids:
            el = self.f.by_guid(g)
            if el.is_a("IfcBeam") or el.is_a("IfcMember"):
                b = self._bjelke_boks(el)
                if b:
                    bj.append((el, b))
        if len(bj) < 2:
            raise ValueError("Velg minst to bjelker som ligger ved siden av hverandre")
        d0 = bj[0][1]["d"]
        if any(abs(float(abs(b["d"] @ d0)) - 1) > 0.01 for _e, b in bj):
            raise ValueError("Bjelkene må være parallelle")
        nrm = np.array([-d0[1], d0[0]])
        # alle i samme retning og sortert på tvers
        rader = []
        for el, b in bj:
            ns = sorted([b["n0"] * float(b["n"] @ nrm), b["n1"] * float(b["n"] @ nrm)])
            ts = sorted([b["t0"] * float(b["d"] @ d0), b["t1"] * float(b["d"] @ d0)])
            rader.append({"el": el, "n0": ns[0], "n1": ns[1], "t0": ts[0], "t1": ts[1], "z0": b["z0"], "z1": b["z1"]})
        rader.sort(key=lambda r: r["n0"])
        felt = []
        for a, b in zip(rader, rader[1:]):
            gap = b["n0"] - a["n1"]
            if gap < 0.02 or gap > 3.0:
                continue
            t0, t1 = max(a["t0"], b["t0"]), min(a["t1"], b["t1"])
            if t1 - t0 < 0.05:
                continue
            felt.append((a, b, gap, t0, t1))
        if not felt:
            raise ValueError("Fant ingen felt mellom bjelkene (mellomrom 20–3000 mm som overlapper)")
        P = self.tilp
        dz3 = np.array([d0[0], d0[1], 0.0])
        nz3 = np.array([nrm[0], nrm[1], 0.0])

        def boks(t0, t1, n0, n1, z0, z1):
            sentrum = dz3 * ((t0 + t1) / 2) + nz3 * ((n0 + n1) / 2) + np.array([0.0, 0.0, z0])
            pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([P(float(c)) for c in sentrum]),
                                                   self.f.createIfcDirection([0.0, 0.0, 1.0]), self.f.createIfcDirection([float(d0[0]), float(d0[1]), 0.0]))
            prof = self.f.createIfcRectangleProfileDef("AREA", None, None, P(t1 - t0), P(n1 - n0))
            return self.f.createIfcExtrudedAreaSolid(prof, pos, self.f.createIfcDirection([0.0, 0.0, 1.0]), P(z1 - z0))

        def fn():
            items, areal, antall = [], 0.0, 0
            for a, b, gap, t0, t1 in felt:
                zt, zb = min(a["z1"], b["z1"]), max(a["z0"], b["z0"])
                if art == "plate":
                    if plassering == "topp":
                        z0, z1 = zt - tykkelse, zt
                    elif plassering == "bunn":
                        z0, z1 = zb, zb + tykkelse
                    else:
                        m = (zt + zb) / 2
                        z0, z1 = m - tykkelse / 2, m + tykkelse / 2
                    items.append(boks(t0, t1, a["n1"], b["n0"], z0, z1))
                    areal += (t1 - t0) * gap
                    antall += 1
                else:
                    n = max(1, int((t1 - t0) // cc) + 1)
                    rest = (t1 - t0) - (n - 1) * cc
                    for i in range(n):
                        tm = t0 + rest / 2 + i * cc
                        items.append(boks(tm - tykkelse / 2, tm + tykkelse / 2, a["n1"], b["n0"], zb, zt))
                        antall += 1
            klasse = "IfcPlate" if art == "plate" else "IfcMember"
            navn = "Plater mellom bjelker" if art == "plate" else "Kubbing"
            el = API("root.create_entity", self.f, ifc_class=klasse, name=navn)
            el.PredefinedType = "USERDEFINED"
            el.ObjectType = navn
            API("geometry.assign_representation", self.f, product=el, representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", items))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            beh = self._beholder(rader[0]["el"])
            if beh:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
            mat = materiale or ("Konstruksjonskryssfiner 22" if art == "plate" else "Konstruksjonsvirke C24")
            self._sett_materiale(el, mat, "wood", (0.86, 0.74, 0.55) if art == "plate" else (0.84, 0.70, 0.48))
            self._pset(el, PSET, {"Art": art, "Plassering": plassering, "Tykkelse": tykkelse, "Cc": cc, "Antall": antall, "Areal": round(areal, 2),
                                  "Bjelker": ";".join(r["el"].GlobalId for r in rader)})
            if art == "plate":
                self._pset(el, "Qto_PlateBaseQuantities", {"NetArea": round(areal, 3), "Width": tykkelse})
            return {"id": el.GlobalId, "antall": antall, "areal": round(areal, 2), "felt": len(felt)}, {el.GlobalId}
        return self.kjor(fn)
