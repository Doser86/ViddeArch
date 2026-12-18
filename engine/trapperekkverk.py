# Rekkverk på trapp (som ArchiCADs rekkverk på trapp): følger løpene på skrå, parallelt med inntrinnslinjen,
# og går rundt reposet på yttersiden av svingen. Høyde måles loddrett fra inntrinnsforkanten (regelverdi 0,9 m).
import math
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.api
API = ifcopenshell.api.run

INNTREKK = 0.05  # fra trappens side til senter av rekkverket


class Trapperekkverk:
    def _rekkverk_baner(self, d, side):
        """3D-baner (lister med (x, y, z, langs_lop)) for rekkverket på én side (+1 venstre, -1 høyre), sett oppover."""
        pts = [np.array(p, float) for p in d["punkter"]]
        b, H = d["bredde"], d["hoyde"]
        lop, ekte, n, r = self._trapp_oppsett(pts, b, H, d["maksOpptrinn"], d.get("vendetrinn", 0))
        baner = []
        bane = []
        e = b / 2 - INNTREKK
        for j, x in enumerate(lop):
            u = x["u"]
            nrm = np.array([-u[1], u[0]])
            if x["ekte"]:
                g = x["R"] / x["t"]
                a = x["s"] + nrm * side * e
                c = x["s"] + u * x["R"] + nrm * side * e
                bane.append(("lop", a, x["z0"] + r, c, x["z0"] + (x["t"] + 1) * r, g, r, x["z0"]))
            if x["hjorne"] is not None and j + 1 < len(lop):
                u2 = lop[j + 1]["u"]
                sving = float(u[0] * u2[1] - u[1] * u2[0])
                m = x["hjorne"]
                zl = x["z1"]
                ytre = (sving > 0.05 and side < 0) or (sving < -0.05 and side > 0)
                if abs(sving) <= 0.05:
                    # rett gjennom: langs reposets side
                    a = m - u * (b / 2) + nrm * side * e
                    c = m + u * (b / 2) + nrm * side * e
                    bane.append(("repos", a, zl, c, zl))
                elif ytre:
                    a = m - u * (b / 2) + nrm * side * e
                    hj = m + u * e + nrm * side * e
                    n2 = np.array([-u2[1], u2[0]])
                    c = m + u2 * (b / 2) + n2 * side * e
                    bane.append(("repos", a, zl, hj, zl))
                    bane.append(("repos", hj, zl, c, zl))
                else:
                    # innersiden av svingen: håndlisten brytes og fortsetter på neste løp
                    if bane:
                        baner.append(bane)
                    bane = []
        if bane:
            baner.append(bane)
        return baner

    def trapperekkverk(self, trapp_id, side="begge", hoyde=0.9, fylling="spiler", materiale="stål"):
        """Rekkverk på trappen: side venstre/høyre/begge (sett oppover), fylling spiler (maks 100 mm åpning) eller ingen (håndløper)."""
        trapp = self.f.by_guid(trapp_id)
        d = self.trapp_data(trapp) if trapp.is_a("IfcStair") else None
        if d is None:
            raise ValueError("Velg en løpstrapp laget i ViddeArch")
        if side not in ("venstre", "hoyre", "begge"):
            raise ValueError("Ukjent side for rekkverket")
        if fylling not in ("spiler", "ingen"):
            raise ValueError("Ukjent fylling for rekkverket")
        H = float(hoyde)
        if not (0.6 <= H <= 1.5):
            raise ValueError("Rekkverket må være mellom 600 og 1500 mm høyt")
        e_ = self.f.by_guid(d["etasje"])
        kote = next((s["kote"] for s in self.etasjer() if s["id"] == d["etasje"]), 0.0)
        tre = materiale == "tre"
        sider = {"venstre": [1], "hoyre": [-1], "begge": [1, -1]}[side]

        def fn():
            berort = set(self._fjern_trapperekkverk(trapp))
            P = self.tilp
            sb = self._sb()
            items = []
            lengde = 0.0

            def stang(p, q, b, h):
                """Stang fra p til q (3D, meter) med overkant i linjen."""
                p, q = np.array(p, float), np.array(q, float)
                dv = q - p
                L = float(np.linalg.norm(dv))
                if L < 1e-6:
                    return
                w = dv / L
                x_ = np.array([-w[1], w[0], 0.0])
                x_ = x_ / np.linalg.norm(x_) if np.linalg.norm(x_) > 1e-6 else np.array([1.0, 0.0, 0.0])
                prof = sb.profile(sb.rectangle(size=(P(b), P(h)), position=(-P(b) / 2, -P(h))))
                items.append(sb.extrude(prof, magnitude=P(L), position=tuple(P(float(c)) for c in p),
                                        position_z_axis=tuple(float(c) for c in w), position_x_axis=tuple(float(c) for c in x_)))

            def stolpe(xy, z0, z1, b):
                if z1 - z0 < 0.02:
                    return
                prof = sb.profile(sb.rectangle(size=(P(b), P(b)), position=(P(float(xy[0])) - P(b) / 2, P(float(xy[1])) - P(b) / 2)))
                items.append(sb.extrude(prof, magnitude=P(z1 - z0), position=(0.0, 0.0, P(z0))))

            hl = (0.06, 0.045) if tre else (0.045, 0.045)
            sb_ = 0.07 if tre else 0.05
            for s in sider:
                for bane in self._rekkverk_baner(d, s):
                    for nr, del_ in enumerate(bane):
                        if del_[0] == "lop":
                            _, a, za, c, zc, g, r, z0 = del_
                            L = float(np.linalg.norm(c - a))
                            lengde += L
                            helning = (zc - za) / max(L, 1e-9)
                            stang((*a, za + H), (*c, zc + H), *hl)
                            # tretrinnets overkant under et punkt langs løpet
                            ant_trinn = max(1, int(round(L / g)))
                            trinn_z = lambda t, z0=z0, g=g, r=r, n_=ant_trinn: z0 + (min(int(t / g + 1e-9), n_ - 1) + 1) * r
                            rail_z = lambda t, za=za, h_=helning: za + H + h_ * t
                            ant = max(1, math.ceil(L / 1.2))
                            for k in range(ant + 1):
                                t_ = L * k / ant if k else sb_ / 2 + 0.005  # første stolpe helt inne på første trinn
                                # står på det høyeste trinnet under stolpen (ikke inn i neste trinn)
                                bunn = zc if k == ant else trinn_z(min(t_ + sb_ / 2, L - 1e-3))  # øverste stolpe står på reposet/gulvet
                                stolpe(a + (c - a) * (t_ / L), bunn, rail_z(t_) - hl[1], sb_)
                            if fylling == "spiler":
                                sp = max(1, math.ceil(L / 0.11))
                                for k in range(1, sp):
                                    t_ = L * k / sp
                                    stolpe(a + (c - a) * (t_ / L), trinn_z(min(t_ + 0.0125, L - 1e-3)), rail_z(t_) - hl[1], 0.025 if tre else 0.02)
                        else:
                            _, a, za, c, zc = del_
                            L = float(np.linalg.norm(c - a))
                            lengde += L
                            stang((*a, za + H), (*c, zc + H), *hl)
                            # stolper i hjørnene på reposet; endene har allerede stolpe fra løpene
                            if nr > 0 and bane[nr - 1][0] == "repos":
                                stolpe(a, za, za + H - hl[1], sb_)
                            if fylling == "spiler":
                                sp = max(1, math.ceil(L / 0.11))
                                for k in range(1, sp):
                                    stolpe(a + (c - a) * (k / sp), za, za + H - hl[1], 0.025 if tre else 0.02)
            if not items:
                raise ValueError("Fant ingen løp å sette rekkverk på")
            el = API("root.create_entity", self.f, ifc_class="IfcRailing", name="Trapperekkverk")
            el.PredefinedType = "GUARDRAIL" if fylling == "spiler" else "HANDRAIL"
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, items))
            self._plasser_si(el, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, kote], [0, 0, 0, 1]], float))
            API("spatial.assign_container", self.f, relating_structure=e_, products=[el])
            self._sett_materiale(el, *(("Tre (furu)", "wood", (0.86, 0.72, 0.52)) if tre else ("Stål", "steel", (0.55, 0.58, 0.62))))
            self._pset(el, "ViddeArch_Trapperekkverk", {"Trapp": trapp.GlobalId, "Side": side, "Hoyde": H, "Fylling": fylling, "Materiale": materiale})
            self._pset(el, "Pset_RailingCommon", {"Height": P(H), "IsExternal": False})
            return {"id": el.GlobalId, "lengde": round(lengde, 2)}, berort | {el.GlobalId}
        return self.kjor(fn)

    def _trapperekkverk_for(self, trapp_guid):
        return [el for el in self.f.by_type("IfcRailing") if (uel.get_pset(el, "ViddeArch_Trapperekkverk") or {}).get("Trapp") == trapp_guid]

    def _fjern_trapperekkverk(self, trapp):
        borte = []
        for el in self._trapperekkverk_for(trapp.GlobalId):
            borte.append(el.GlobalId)
            API("root.remove_product", self.f, product=el)
        return borte

    def trapperekkverk_data(self, trapp):
        el = self._trapperekkverk_for(trapp.GlobalId)
        if not el:
            return None
        d = uel.get_pset(el[0], "ViddeArch_Trapperekkverk") or {}
        return {"side": d.get("Side", "begge"), "hoyde": float(d.get("Hoyde", 0.9)), "fylling": d.get("Fylling", "spiler"), "materiale": d.get("Materiale", "stål")}

    def fjern_trapperekkverk(self, trapp_id):
        trapp = self.f.by_guid(trapp_id)

        def fn():
            b = self._fjern_trapperekkverk(trapp)
            if not b:
                raise ValueError("Trappen har ikke rekkverk")
            return {"fjernet": len(b)}, set(b) | {trapp.GlobalId}
        return self.kjor(fn)
