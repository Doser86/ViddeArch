# Carport/pergola: stolper, dragere og tak over et rektangel (to hjørner), som én gruppe.
import math
import numpy as np


class Carport:
    def carport(self, p1, p2, etasje_id, hoyde=2.4, tak="pult", vinkel=3.0):
        """Stolper i limtre i hjørnene og hver 3,6 m på langsidene, dragere 115 × 315 på langsidene og tak over
        (pult med fall bakover, flatt, saltak, eller «ingen» for pergola med bare dragere og lekter)."""
        x0, x1 = sorted([float(p1[0]), float(p2[0])])
        y0, y1 = sorted([float(p1[1]), float(p2[1])])
        if x1 - x0 < 2 or y1 - y0 < 2:
            raise ValueError("Carporten må være minst 2 × 2 m")
        if tak not in ("pult", "flatt", "saltak", "ingen"):
            raise ValueError("Ukjent taktype for carporten")
        hoyde = float(hoyde)
        if not (2.0 <= hoyde <= 4.0):
            raise ValueError("Høyden må være mellom 2000 og 4000 mm")
        lang_x = (x1 - x0) >= (y1 - y0)
        s = 0.07  # stolpene trekkes inn fra kanten
        if lang_x:
            sider = [((x0 + s, y0 + s), (x1 - s, y0 + s)), ((x0 + s, y1 - s), (x1 - s, y1 - s))]
        else:
            sider = [((x0 + s, y0 + s), (x0 + s, y1 - s)), ((x1 - s, y0 + s), (x1 - s, y1 - s))]
        dh = 0.315

        tv = 0.15 / max(math.cos(math.radians(float(vinkel) if tak != "flatt" else 0.0)), 0.2)  # takets loddrette tykkelse
        dybde = (y1 - y0 - 2 * s) if lang_x else (x1 - x0 - 2 * s)
        stig = (dybde - 0.115) * math.tan(math.radians(float(vinkel))) if tak == "pult" else 0.0  # til innerkanten av bakre drager

        def fn():
            ids, berort = [], set()
            for nr, (a, b) in enumerate(sider):
                h_ = hoyde + (stig if nr == 1 else 0.0)  # bakre drager høyere under pulttaket
                a, b = np.array(a), np.array(b)
                L = float(np.linalg.norm(b - a))
                n = max(1, math.ceil(L / 3.6))
                for i in range(n + 1):
                    q = a + (b - a) * (i / n)
                    r, bb = self.profilsoyle([float(q[0]), float(q[1])], etasje_id, "Limtre GL30c", "140×135", h_ - dh, 0.0, True, True)
                    ids.append(r["id"]); berort |= set(bb)
                r, bb = self.profilbjelke([float(a[0]), float(a[1])], [float(b[0]), float(b[1])], etasje_id, "Limtre GL30c", "115×315", h_, None, "overkant", 0.0, True, True)
                ids.append(r["id"]); berort |= set(bb)
            if tak == "ingen":
                # pergola: lekter 48 × 148 på tvers hver 600 mm
                (a1, b1), (a2, b2) = sider
                a1, a2 = np.array(a1), np.array(a2)
                u = (np.array(b1) - a1) / np.linalg.norm(np.array(b1) - a1)
                L = float(np.linalg.norm(np.array(b1) - a1))
                for k in range(int(L / 0.6) + 1):
                    p_, q_ = a1 + u * k * 0.6 - (a2 - a1) / np.linalg.norm(a2 - a1) * 0.3, a2 + u * k * 0.6 + (a2 - a1) / np.linalg.norm(a2 - a1) * 0.3
                    r, bb = self.profilbjelke([float(p_[0]), float(p_[1])], [float(q_[0]), float(q_[1])], etasje_id, "Konstruksjonsvirke C24", "48×148", hoyde + 0.148, None, "overkant", 0.0, False, True)
                    ids.append(r["id"]); berort |= set(bb)
            else:
                pts = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]] if lang_x else [[x0, y1], [x0, y0], [x1, y0], [x1, y1]]
                # taket hviler på dragerne: undersiden i overkant drager langs takfoten (fot regnes ved ytterkanten av omrisset)
                fot = hoyde + tv - s * math.tan(math.radians(float(vinkel))) if tak != "flatt" else hoyde + 0.15
                r, bb = self.tak(pts, etasje_id, tak, float(vinkel) if tak != "flatt" else 0.0, 0.15, 0.3, fot)
                # mål undersiden av taket rett over fremre drager og løft/senk taket så det hviler på dragerne
                el = self.f.by_guid(r["id"])
                v, f = self._mesh(el)
                a0 = np.array(sider[0][0]); b0 = np.array(sider[0][1])
                uu = (b0 - a0) / np.linalg.norm(b0 - a0)
                nv = np.array([-uu[1], uu[0]])
                punkter_ = [a0 + (b0 - a0) * t3 + nv * d3 for t3 in (0.1, 0.5, 0.9) for d3 in (-0.06, 0.06)]
                zu = None
                for m0 in punkter_:
                  zp = None
                  for t_ in f:
                    q = v[t_]
                    nn = np.cross(q[1] - q[0], q[2] - q[0])
                    if np.linalg.norm(nn) < 1e-12 or nn[2] / np.linalg.norm(nn) > -0.2:
                        continue
                    A = np.array([[q[1, 0] - q[0, 0], q[2, 0] - q[0, 0]], [q[1, 1] - q[0, 1], q[2, 1] - q[0, 1]]])
                    if abs(np.linalg.det(A)) < 1e-12:
                        continue
                    ss, tt = np.linalg.solve(A, m0 - q[0, :2])
                    if ss >= -1e-6 and tt >= -1e-6 and ss + tt <= 1 + 1e-6:
                        zz = q[0, 2] + ss * (q[1, 2] - q[0, 2]) + tt * (q[2, 2] - q[0, 2])
                        zp = zz if zp is None else max(zp, zz)
                  if zp is not None:
                      zu = zp if zu is None else min(zu, zp)  # laveste underside over dragerens toppflate
                if zu is not None:
                    kote = next((x["kote"] for x in self.etasjer() if x["id"] == etasje_id), 0.0)
                    dz = (kote + hoyde) - zu
                    if abs(dz) > 1e-4:
                        import ifcopenshell.util.placement as _upl
                        mm = np.array(_upl.get_local_placement(el.ObjectPlacement), float)
                        mm[2][3] += self.tilp(dz)
                        __import__("ifcopenshell.api", fromlist=["x"]).run("geometry.edit_object_placement", self.f, product=el, matrix=mm, is_si=False)
                ids.append(r["id"]); berort |= set(bb)
            g = self.grupper(ids, "Carport" if tak != "ingen" else "Pergola")
            return {"ids": ids, "antall": len(ids)}, berort
        return self.kjor(fn)
