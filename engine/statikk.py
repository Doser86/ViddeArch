# ViddeArch – statikk: rammeberegning av søyler og bjelker i modellen, lastkombinasjoner og kontroll av stål, tre og betong.
# Bygger en beregningsmodell av de bærende søylene og bjelkene (knuter, opplager, tverrsnitt og materiale fra typene),
# legger på egenvekt, laster fra dekker og tak og egne laster, løser hvert lasttilfelle med beregningskjernen (fem.py)
# og kombinerer etter Eurokode. Egne regler og formler – ingen tekst fra standardene. Resultatene er veiledende:
# lastnedføringen fra dekker er forenklet, og den som prosjekterer har ansvaret og skal kontrollere.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import numpy as np
import ifcopenshell.util.element as uel

from fem import Ramme
from tverrsnitt import tverrsnitt, materiale, rektangel, KMOD, KDEF, GAMMA_M0, GAMMA_M1

PSET_S = "ViddeArch_Statikk"        # på prosjektet: innstillinger
PSET_L = "ViddeArch_Statikklast"    # på en del: egne laster
G_TYNGDE = 9.81
# lastfaktorer og kombinasjonsfaktorer (norsk nasjonalt tillegg): ψ0, ψ1, ψ2
PSI = {"Q": (0.7, 0.5, 0.3), "S": (0.7, 0.5, 0.2), "W": (0.6, 0.2, 0.0)}
GAMMA_G_A, GAMMA_G_B, XI, GAMMA_Q = 1.35, 1.35 * 0.89, 0.89, 1.5
TILFELLER = {"G": "Egenlast og permanent last", "Q": "Nyttelast", "S": "Snølast", "W": "Vindlast"}
VARIGHET_TILFELLE = {"G": 0, "Q": 2, "S": 3, "W": 3}   # permanent, middels, kort, kort (indeks i KMOD)


class Statikk:
    # ---------------------------------------------------------------- innstillinger
    def statikk_innstillinger(self):
        d = uel.get_pset(self.f.by_type("IfcProject")[0], PSET_S) or {}
        return {"opplager": d.get("Opplager") or "ledd", "forbindelse": d.get("Forbindelse") or "auto", "klimaklasse": int(d.get("Klimaklasse") or 1),
                "vind": float(d.get("Vind") or 0.0), "vindretning": float(d.get("Vindretning") or 0.0),
                "vindAuto": d.get("VindAuto") is not False, "vindbredde": float(d.get("Vindbredde") or 3.0), "avstivet": d.get("Avstivet") is not False}

    def sett_statikk(self, **v):
        ok = {}
        if "opplager" in v:
            if v["opplager"] not in ("ledd", "innspent"):
                raise ValueError("Opplager må være ledd eller innspent")
            ok["Opplager"] = v["opplager"]
        if "forbindelse" in v:
            if v["forbindelse"] not in ("auto", "stiv", "ledd"):
                raise ValueError("Forbindelse må være auto, stiv eller ledd")
            ok["Forbindelse"] = v["forbindelse"]
        if "klimaklasse" in v:
            if int(v["klimaklasse"]) not in (1, 2, 3):
                raise ValueError("Klimaklasse må være 1, 2 eller 3")
            ok["Klimaklasse"] = int(v["klimaklasse"])
        if "vind" in v:
            if not 0 <= float(v["vind"]) <= 5:
                raise ValueError("Vindtrykket må være mellom 0 og 5 kN/m²")
            ok["Vind"] = float(v["vind"])
        if "vindretning" in v:
            ok["Vindretning"] = float(v["vindretning"]) % 360
        if "avstivet" in v:
            ok["Avstivet"] = bool(v["avstivet"])
        if "vindAuto" in v:
            ok["VindAuto"] = bool(v["vindAuto"])
        if "vindbredde" in v:
            if not 0.2 <= float(v["vindbredde"]) <= 30:
                raise ValueError("Belastningsbredden for vind må være mellom 0,2 og 30 m")
            ok["Vindbredde"] = float(v["vindbredde"])

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET_S, ok)
            return self.statikk_innstillinger(), set()
        return self.kjor(fn)[0]

    def statikklaster(self, gid):
        el = self.f.by_guid(gid)
        d = uel.get_pset(el, PSET_L) or {}
        return {k: float(d.get(n) or 0.0) for k, n in (("gLinje", "GLinje"), ("qLinje", "QLinje"), ("gPunkt", "GPunkt"), ("qPunkt", "QPunkt"))}

    def sett_statikklast(self, ids, gLinje=None, qLinje=None, gPunkt=None, qPunkt=None):
        """Egne laster på søyler og bjelker: jevnt fordelt (kN/m) og punktlast (kN, midt på bjelken / på toppen av søylen), permanent og nyttelast."""
        verdi = {}
        for k, n, v in (("gLinje", "GLinje", gLinje), ("qLinje", "QLinje", qLinje), ("gPunkt", "GPunkt", gPunkt), ("qPunkt", "QPunkt", qPunkt)):
            if v is not None:
                v = float(v)
                if abs(v) > 10000:
                    raise ValueError("Lasten er utenfor rimelige verdier")
                verdi[n] = v

        def fn():
            for g in ids:
                el = self.f.by_guid(g)
                if not el.is_a() in ("IfcBeam", "IfcColumn", "IfcMember"):
                    raise ValueError("Egne laster kan settes på søyler og bjelker")
                self._pset(el, PSET_L, verdi)
            return {"ids": list(ids)}, set()
        return self.kjor(fn)[0]

    # ---------------------------------------------------------------- modellen
    def _statikk_tverrsnitt(self, el):
        """(tverrsnitt i mm, materiale, profilnavn) fra typen; ellers rektangelet i formen."""
        mat = uel.get_material(el, should_inherit=True)
        navn, matnavn = None, ""
        try:
            for x in self.f.traverse(mat) if mat else []:
                if x.is_a("IfcProfileDef") and getattr(x, "ProfileName", None) and navn is None:
                    navn = x.ProfileName
                if x.is_a("IfcMaterial") and not matnavn:
                    matnavn = x.Name or ""
        except Exception:
            pass
        ts = None
        if navn:
            try:
                ts = tverrsnitt(navn)
            except Exception:
                ts = None
        if ts is None:
            mal = self._bjelke_maal(el) if hasattr(self, "_bjelke_maal") else None
            if mal:
                ts = {"navn": f"{round(mal[0] * 1000)}×{round(mal[1] * 1000)}", **rektangel(mal[0] * 1000, mal[1] * 1000)}
            else:
                mh = self._mesh(el)
                if mh:
                    v = mh[0]
                    dx, dy = float(np.ptp(v[:, 0])), float(np.ptp(v[:, 1]))
                    b, h = (min(dx, dy), max(dx, dy)) if el.is_a("IfcColumn") else (min(dx, dy), float(np.ptp(v[:, 2])))
                    ts = {"navn": f"{round(b * 1000)}×{round(h * 1000)}", **rektangel(b * 1000, h * 1000)}
        m = materiale(matnavn) or materiale(navn or "")
        if m is None:
            m = materiale("S355") if (navn and navn.split()[0].upper() in ("IPE", "HEA", "HEB", "HEM", "UPE", "KFHR", "VKR")) else materiale("C24")
        return ts, m

    def _statikk_akse(self, el):
        mh = self._mesh(el)
        if not mh:
            return None
        v = mh[0]
        if el.is_a("IfcColumn"):
            c = v[:, :2].mean(0)
            return np.array([c[0], c[1], v[:, 2].min()]), np.array([c[0], c[1], v[:, 2].max()])
        bx = self._bjelke_boks(el)
        if not bx:
            return None
        nm = (bx["n0"] + bx["n1"]) / 2
        d, n = bx["d"], bx["n"]
        # bjelken regnes i overkant (der dekket og søylene møtes)
        z = bx["z1"]
        return np.array([*(d * bx["t0"] + n * nm), z]), np.array([*(d * bx["t1"] + n * nm), z])

    def statikkmodell(self):
        """Søyler og bjelker som staver: [{id, navn, a, b, ts, mat, art}] med knutepunkter slått sammen og bjelker delt der søyler eller andre bjelker møter dem."""
        deler = []
        for el in list(self.f.by_type("IfcColumn")) + list(self.f.by_type("IfcBeam")):
            if not getattr(el, "Representation", None) or not self._baerende(el):
                continue
            if hasattr(self, "skjult_alternativ") and self.skjult_alternativ(el):
                continue
            ak = self._statikk_akse(el)
            if ak is None or np.linalg.norm(ak[1] - ak[0]) < 0.05:
                continue
            ts, m = self._statikk_tverrsnitt(el)
            if ts is None:
                continue
            deler.append({"id": el.GlobalId, "navn": el.Name or ("Søyle" if el.is_a("IfcColumn") else "Bjelke"), "a": ak[0], "b": ak[1], "ts": ts, "mat": m,
                          "art": "søyle" if el.is_a("IfcColumn") else "bjelke"})
        # søyletopper som står under en bjelke løftes/senkes til bjelkens akse, så de henger sammen
        TOL = 0.25
        for s in deler:
            if s["art"] != "søyle":
                continue
            for b in deler:
                if b["art"] != "bjelke":
                    continue
                p = s["b"]; A, B = b["a"], b["b"]
                d = B - A; L = np.linalg.norm(d)
                t = float(np.dot(p[:2] - A[:2], d[:2]) / max(L * L, 1e-9))
                if -0.02 <= t <= 1.02:
                    q = A + t * d
                    if np.linalg.norm(q[:2] - p[:2]) < TOL and abs(q[2] - p[2]) < 0.8:
                        s["b"] = q.copy()
        return deler

    def _bygg_ramme(self, deler, inn):
        R = Ramme()
        punkter = [d["a"] for d in deler] + [d["b"] for d in deler]
        staver = []
        for d in deler:
            A, B = d["a"], d["b"]
            L = np.linalg.norm(B - A); u = (B - A) / L
            # del staven der andre staver har endepunkt på den
            ts_ = [0.0, 1.0]
            for p in punkter:
                t = float(np.dot(p - A, u) / L)
                if 0.01 < t < 0.99 and np.linalg.norm(A + t * L * u - p) < 0.05:
                    ts_.append(t)
            ts_ = sorted(set(round(x, 4) for x in ts_))
            m, ts = d["mat"], d["ts"]
            E = m["E"] * 1e6 if m["art"] != "betong" else m["Ecm"] * 1e6
            G = (m.get("G") or E / 1e6 / 2.4) * 1e6
            biter = []
            for t0, t1 in zip(ts_[:-1], ts_[1:]):
                ka, kb = R.knute(A + t0 * L * u, 0.05), R.knute(A + t1 * L * u, 0.05)
                if ka == kb:
                    continue
                fr = {}
                if d["art"] == "bjelke":
                    ledd = inn["forbindelse"] == "ledd" or (inn["forbindelse"] == "auto" and m["art"] == "tre")
                    if ledd:
                        if t0 == 0.0:
                            fr["a"] = [False, True, True]
                        if t1 == 1.0:
                            fr["b"] = [False, True, True]
                si = R.stav(ka, kb, E, G, ts["A"] * 1e-6, ts["Iy"] * 1e-12, ts["Iz"] * 1e-12, max(ts["It"], 1.0) * 1e-12, navn=d["navn"], frigjort=fr)
                biter.append(si)
            staver.append({**d, "biter": biter, "L": float(L)})
        # opplager: knuter på laveste nivå under søyler (eller bjelkeender når det ikke finnes søyler)
        zmin = min(min(d["a"][2], d["b"][2]) for d in deler)
        sokkel = [i for i, p in enumerate(R.knuter) if p[2] <= zmin + 0.3]
        if not any(d["art"] == "søyle" for d in deler):
            sokkel = [i for i in range(len(R.knuter)) if sum(1 for s in R.staver if i in (s["a"], s["b"])) == 1]
        for i in sokkel:
            if inn["opplager"] == "innspent":
                R.opplager(i)
            else:
                R.opplager(i, True, True, True, False, False, True)
        # avstivning: vegger og dekkeskiver holder søyletoppene sidelengs (vanlig forutsetning når bygget er avstivet)
        if inn["avstivet"]:
            for st in staver:
                if st["art"] == "søyle" and st["biter"]:
                    k = R.staver[st["biter"][-1]]["b"]
                    if k not in sokkel and k not in R.fast:
                        R.opplager(k, True, True, False, False, False, False)
        return R, staver, sokkel

    def _takvinkel(self, el):
        mh = self._mesh(el)
        if not mh:
            return 0.0
        v = mh[0]
        topp = v[v[:, 2] > v[:, 2].min() + 0.5 * np.ptp(v[:, 2])] if np.ptp(v[:, 2]) > 0.05 else v
        if len(topp) < 3:
            return 0.0
        c = topp - topp.mean(0)
        n = np.linalg.svd(c, full_matrices=False)[2][-1]
        return float(math.degrees(math.acos(min(1.0, abs(n[2])))))

    def _dekkelaster(self, deler):
        """Laster fra dekker og tak til bjelkene som bærer dem: {stav-id: {"G": kN/m, "Q": kN/m, "S": kN/m}}, laster uten bjelker under,
        og lastgrunnlaget per flate (egenlast fra sjiktene, nyttelastkategori, snølast etter takvinkel)."""
        from shapely.geometry import LineString
        lt = self.laster()
        lg = self.lastgrunnlag()
        ut, ubaaret, grunnlag = {}, [], []
        flater = []

        def legg_til(s, tak):
            try:
                poly, zt = self._dekke_topp(s)
            except Exception:
                return
            if poly is None:
                return
            mh = self._mesh(s)
            tk = float(zt - mh[0][:, 2].min()) if mh else 0.2
            egen = self.egenlast_sjikt(s)
            kilde = "sjikt"
            if egen is None:
                mat = " ".join(m.Name or "" for m in self.f.traverse(uel.get_material(s)) if m.is_a("IfcMaterial")) if uel.get_material(s) else ""
                egen = (25.0 * tk if "betong" in mat.lower() else 0.0) + (lt["egenlastTak"] if tak else lt["egenlastDekke"])
                kilde = "standard"
            kat, qk, psi = ("H", 0.0, (0, 0, 0)) if tak else self.nyttelast_for(s, lg)
            vinkel = self._takvinkel(s) if tak else 0.0
            sno = self.snolast_tak(vinkel, lg) if tak else 0.0
            # areal i plan (snø og nyttelast regnes på horisontal projeksjon)
            flater.append({"id": s.GlobalId, "poly": poly, "z": zt, "G": egen, "Q": qk, "S": sno, "psi": psi})
            grunnlag.append({"id": s.GlobalId, "navn": s.Name or ("Tak" if tak else "Dekke"), "tak": tak, "egenlast": round(egen, 2), "egenlastKilde": kilde,
                             "kategori": kat, "nyttelast": qk, "takvinkel": round(vinkel, 1), "snolast": sno, "areal": round(poly.area, 2)})
        for s in self.f.by_type("IfcSlab"):
            if getattr(s, "Representation", None) and not uel.get_aggregate(s):
                legg_til(s, uel.get_predefined_type(s) == "ROOF")
        for r in self.f.by_type("IfcRoof"):
            for s in uel.get_decomposition(r):
                if s.is_a("IfcSlab") and getattr(s, "Representation", None):
                    legg_til(s, True)
        for fl in flater:
            omr = fl["poly"].buffer(0.3)
            bjelker = []
            for d in deler:
                if d["art"] != "bjelke":
                    continue
                ls = LineString([d["a"][:2], d["b"][:2]])
                if omr.contains(ls) and -1.5 <= fl["z"] - d["a"][2] <= 0.8:
                    bjelker.append((d, ls.length))
            areal = fl["poly"].area
            sumL = sum(L for _, L in bjelker)
            if not bjelker or sumL < 1e-6:
                ubaaret.append({"id": fl["id"], "areal": round(areal, 2)})
                continue
            for d, _ in bjelker:
                v = ut.setdefault(d["id"], {"G": 0.0, "Q": 0.0, "S": 0.0, "psiQ": (0, 0, 0)})
                for k in ("G", "Q", "S"):
                    v[k] += fl[k] * areal / sumL
                v["psiQ"] = tuple(max(a, b) for a, b in zip(v["psiQ"], fl["psi"]))
        return ut, ubaaret, grunnlag

    # ---------------------------------------------------------------- beregning
    def statikkberegning(self):
        deler = self.statikkmodell()
        if not deler:
            raise ValueError("Fant ingen bærende søyler eller bjelker å regne på")
        inn = self.statikk_innstillinger()
        R0, staver, sokkel = self._bygg_ramme(deler, inn)
        dekke, ubaaret, grunnlag = self._dekkelaster(deler)
        lg = self.lastgrunnlag()
        psiQ = tuple(max([d["psiQ"][i] for d in dekke.values()] + [PSI["Q"][i] if not dekke else 0]) for i in range(3))
        for st_ in staver:
            st_["avstivet"] = st_["id"] in dekke  # dekket på toppen holder trykkflensen
        tilfeller = {}
        for tf in ("G", "Q", "S", "W"):
            R, st, _ = self._bygg_ramme(deler, inn)
            har = False
            for s in st:
                m, ts = s["mat"], s["ts"]
                rho = m.get("rho") or 500.0
                egen = ts["A"] * 1e-6 * rho * G_TYNGDE  # N/m
                el_laster = self.statikklaster(s["id"])
                for bi in s["biter"]:
                    if tf == "G":
                        R.linjelast(bi, (0, 0, -egen)); har = True
                    if s["art"] == "bjelke":
                        q = (dekke.get(s["id"], {}).get(tf, 0.0) + (el_laster["gLinje"] if tf == "G" else el_laster["qLinje"] if tf == "Q" else 0.0)) * 1e3
                        if q:
                            R.linjelast(bi, (0, 0, -q)); har = True
                    if tf == "W" and s["art"] == "søyle" and (inn["vind"] > 0 or inn["vindAuto"]):
                        a = math.radians(inn["vindretning"])
                        # vindtrykk på fasaden (trykk + sug, utvendig formfaktor 0,8 + 0,5) over søylens belastningsbredde
                        qflate = inn["vind"] if inn["vind"] > 0 else 1.3 * lg["qpTak"]
                        qw = qflate * 1e3 * inn["vindbredde"]
                        R.linjelast(bi, (qw * math.sin(a), qw * math.cos(a), 0)); har = True
                P = el_laster["gPunkt"] if tf == "G" else el_laster["qPunkt"] if tf == "Q" else 0.0
                if P:
                    if s["art"] == "søyle":
                        R.punktlast(R.staver[s["biter"][-1]]["b"], (0, 0, -P * 1e3))
                    else:
                        mid = R.knute((s["a"] + s["b"]) / 2, 0.05)
                        if not any(mid in (R.staver[b]["a"], R.staver[b]["b"]) for b in s["biter"]):
                            mid = R.staver[s["biter"][len(s["biter"]) // 2]]["a"]
                        R.punktlast(mid, (0, 0, -P * 1e3))
                    har = True
            if har:
                tilfeller[tf] = (R.los(), R)
        if "G" not in tilfeller:
            raise ValueError("Ingen laster å regne på")
        return {"deler": staver, "tilfeller": tilfeller, "sokkel": sokkel, "ramme": R0, "ubaaret": ubaaret, "inn": inn, "grunnlag": grunnlag, "lg": lg, "psiQ": psiQ}

    @staticmethod
    def _kombinasjoner(har, psi=None, kfi=1.0):
        """Bruddgrense (to uttrykk, hver variabel last som dominerende) og bruksgrense (karakteristisk og tilnærmet permanent)."""
        var = [k for k in ("Q", "S", "W") if k in har]
        P = {**PSI, **(psi or {})}
        uls = [("6.10a", {"G": GAMMA_G_A * kfi, **{k: GAMMA_Q * kfi * P[k][0] for k in var}})]
        for led in var or [None]:
            f = {"G": GAMMA_G_B * kfi}
            for k in var:
                f[k] = GAMMA_Q * kfi * (1.0 if k == led else P[k][0])
            uls.append((f"6.10b{' ' + led if led else ''}", f))
        sls_k = []
        for led in var or [None]:
            f = {"G": 1.0}
            for k in var:
                f[k] = 1.0 if k == led else P[k][0]
            sls_k.append((f"Karakteristisk{' ' + led if led else ''}", f))
        sls_p = ("Tilnærmet permanent", {"G": 1.0, **{k: P[k][2] for k in var}})
        return uls, sls_k, sls_p

    def statikk(self):
        """Hele beregningen: per del utnyttelse (bruddgrense), nedbøyning (bruksgrense), største snittkrefter og opplagerkrefter."""
        b = self.statikkberegning()
        tf = b["tilfeller"]
        kfi = {1: 0.9, 2: 1.0, 3: 1.1}.get(int(b["lg"]["konsekvensklasse"]), 1.0)
        uls, sls_k, sls_p = self._kombinasjoner(set(tf), {"Q": b["psiQ"]}, kfi)
        lt = self.laster()
        kk = b["inn"]["klimaklasse"]
        resultat = []
        for s in b["deler"]:
            punkter_per_tf = {k: [p for bi in s["biter"] for p in v[0]["staver"][bi]["punkter"]] for k, v in tf.items()}
            n = len(next(iter(punkter_per_tf.values())))

            def komb(f, felt):
                return [sum(f.get(k, 0) * punkter_per_tf[k][i][felt] for k in punkter_per_tf) for i in range(n)]
            beste = None
            for navn, f in uls:
                N = komb(f, "N"); My = komb(f, "My"); Mz = komb(f, "Mz"); Vz = komb(f, "Vz"); Vy = komb(f, "Vy")
                varighet = max([VARIGHET_TILFELLE[k] for k in f if k in tf] + [0])
                u = self._kontroll(s, N, My, Mz, Vz, Vy, kk, varighet)
                if beste is None or u["utnyttelse"] > beste["utnyttelse"]:
                    beste = {**u, "kombinasjon": navn, "Mmaks": max(max(abs(x) for x in My), max(abs(x) for x in Mz)) / 1e3,
                             "Vmaks": max(max(abs(x) for x in Vz), max(abs(x) for x in Vy)) / 1e3, "Nmaks": max(N, key=abs) / 1e3}
            # nedbøyning (bjelker): karakteristisk kombinasjon, og for tre med kryp (kdef) i den tilnærmet permanente
            nedb = 0.0
            for navn, f in sls_k:
                w = komb(f, "dz")
                nedb = max(nedb, max(abs(x) for x in w))
            if s["mat"]["art"] == "tre":
                wp = komb(sls_p[1], "dz")
                nedb += KDEF[kk] * max(abs(x) for x in wp)
            spenn = max((tf["G"][0]["staver"][bi]["L"] for bi in s["biter"]), default=s["L"])
            grense = spenn / (lt["nedboyningDekke"] or 300) if s["art"] == "bjelke" else None
            nedb_u = (nedb / grense) if grense else 0.0
            utn = max(beste["utnyttelse"], nedb_u)
            resultat.append({"id": s["id"], "navn": s["navn"], "art": s["art"], "profil": s["ts"]["navn"], "materiale": s["mat"]["klasse"],
                             "lengde": round(s["L"], 3), "utnyttelse": round(utn, 3), "styrende": beste["styrende"] if beste["utnyttelse"] >= nedb_u else "nedbøyning",
                             "kombinasjon": beste["kombinasjon"], "M": round(beste["Mmaks"], 2), "V": round(beste["Vmaks"], 2), "N": round(beste["Nmaks"], 2),
                             "nedboyning": round(nedb * 1000, 1), "nedboyningGrense": round(grense * 1000, 1) if grense else None,
                             "ok": utn <= 1.0 + 1e-6, "detaljer": beste["detaljer"]})
        # opplagerkrefter i bruddgrense (største kombinasjon per knute) og karakteristisk
        R0 = b["ramme"]
        opplager = []
        for k in b["sokkel"]:
            def rk(f):
                return [sum(f.get(t, 0) * tf[t][0]["reaksjoner"].get(k, [0] * 6)[i] for t in tf) for i in range(6)]
            ul = max((rk(f) for _, f in uls), key=lambda r: abs(r[2]))
            ka = rk({**{t: 1.0 for t in tf}})
            opplager.append({"knute": int(k), "p": [round(c, 3) for c in R0.knuter[k]], "Fz": round(ul[2] / 1e3, 2), "Fx": round(ul[0] / 1e3, 2), "Fy": round(ul[1] / 1e3, 2),
                             "FzKar": round(ka[2] / 1e3, 2)})
        return {"deler": sorted(resultat, key=lambda r: -r["utnyttelse"]), "opplager": opplager, "ubaaret": b["ubaaret"], "lastgrunnlag": b["grunnlag"],
                "sted": {k: b["lg"][k] for k in ("kommune", "hoyde", "sk", "qpTak", "bygghoyde", "terreng", "vb0", "konsekvensklasse")},
                "tilfeller": [{"id": k, "navn": TILFELLER[k]} for k in tf], "kombinasjoner": [n for n, _ in uls] + [n for n, _ in sls_k] + [sls_p[0]],
                "innstillinger": b["inn"], "feil": sum(1 for r in resultat if not r["ok"]),
                "merknad": "Veiledende beregning: egenlast fra sjiktene, nyttelast etter kategori og snø- og vindlast fra lastgrunnlaget for stedet. Lastnedføringen fra dekker og tak er forenklet (lasten deles likt på bjelkene under), vind regnes på søylene over belastningsbredden, og vegger og dekker regnes ikke som bærende skiver. Verdiene for kommunen (snø og vind) må hentes fra standarden av den som prosjekterer, og den som prosjekterer har ansvaret."}

    # ---------------------------------------------------------------- kontroller
    def _kontroll(self, s, N, My, Mz, Vz, Vy, kk, varighet):
        m, ts = s["mat"], s["ts"]
        L = s["L"]
        Nmaks = max(N, key=abs); Mymaks = max(abs(x) for x in My); Mzmaks = max(abs(x) for x in Mz)
        Vmaks = max(max(abs(x) for x in Vz), max(abs(x) for x in Vy))
        det = {}
        if m["art"] == "stal":
            t = max(ts.get("tf") or 0, ts.get("t") or 0)
            fy = (m["fy"] if t <= 40 else m["fy"] - 20) * 1e6
            A, Wy, Wz = ts["A"] * 1e-6, ts["Wply"] * 1e-9, ts["Wplz"] * 1e-9
            Npl = A * fy / GAMMA_M0
            Mpy, Mpz = Wy * fy / GAMMA_M0, Wz * fy / GAMMA_M0
            Vpl = ts["Avz"] * 1e-6 * fy / (math.sqrt(3) * GAMMA_M0)
            tverr = abs(Nmaks) / Npl + Mymaks / Mpy + Mzmaks / Mpz
            det["tverrsnitt"] = tverr
            det["skjær"] = Vmaks / Vpl
            if s["art"] == "bjelke" and ts["form"] in ("I", "U") and Mymaks > 0 and not s.get("avstivet"):
                # vipping (bjelke uten avstivet trykkflens): fritt opplagt, jevn last (C1 = 1,13), knekklengde = stavlengden
                E, Gm = m["E"] * 1e6, m["G"] * 1e6
                Iz, Iw, It = ts["Iz"] * 1e-12, ts["Iw"] * 1e-18, ts["It"] * 1e-12
                Mcr = 1.13 * math.pi ** 2 * E * Iz / L ** 2 * math.sqrt(Iw / Iz + L ** 2 * Gm * It / (math.pi ** 2 * E * Iz))
                lam = math.sqrt(Wy * fy / Mcr)
                alfa = 0.34 if ts["h"] / ts["b"] <= 2 else 0.49
                phi = 0.5 * (1 + alfa * (lam - 0.2) + lam ** 2)
                chi = min(1.0, 1 / (phi + math.sqrt(max(phi ** 2 - lam ** 2, 0))))
                det["vipping"] = Mymaks / (chi * Mpy * GAMMA_M0 / GAMMA_M1) + abs(Nmaks) / Npl + Mzmaks / Mpz
            if Nmaks < 0:  # trykk: knekking om svak akse (knekklengde = stavlengde), knekkurve etter profilform
                E = m["E"] * 1e6
                lam = L / (ts["iz"] * 1e-3) / (math.pi * math.sqrt(E / fy))
                alfa = {"I": 0.34, "RHS": 0.21, "CHS": 0.21, "U": 0.49}.get(ts["form"], 0.49)
                if ts["form"] == "I" and ts["h"] / ts["b"] <= 1.2:
                    alfa = 0.49
                phi = 0.5 * (1 + alfa * (lam - 0.2) + lam ** 2)
                chi = min(1.0, 1 / (phi + math.sqrt(max(phi ** 2 - lam ** 2, 0))))
                det["knekking"] = abs(Nmaks) / (chi * A * fy / GAMMA_M1) + Mymaks / Mpy + Mzmaks / Mpz
        elif m["art"] == "tre":
            km = KMOD[kk][varighet]
            gm = m["gm"]
            b, h = ts["b"], ts["h"]
            kh = min(1.1 if m["klasse"].startswith("GL") else 1.3, (600 / h) ** 0.1 if m["klasse"].startswith("GL") else (150 / h) ** 0.2) if h < m["kh_hmax"] else 1.0
            fm = km * m["fm"] * kh / gm * 1e6
            fc = km * m["fc0"] / gm * 1e6
            ft = km * m["ft0"] / gm * 1e6
            fv = km * m["fv"] / gm * 1e6
            A = ts["A"] * 1e-6
            sm = Mymaks / (ts["Wely"] * 1e-9) + 0.7 * Mzmaks / (ts["Welz"] * 1e-9)
            sm2 = 0.7 * Mymaks / (ts["Wely"] * 1e-9) + Mzmaks / (ts["Welz"] * 1e-9)
            sn = abs(Nmaks) / A
            if Nmaks < 0:
                E05 = m["E05"] * 1e6
                lam = L / (min(ts["iy"], ts["iz"]) * 1e-3) / math.pi * math.sqrt(m["fc0"] * 1e6 / E05)
                bc = 0.1 if m["klasse"].startswith("GL") else 0.2
                k = 0.5 * (1 + bc * (lam - 0.3) + lam ** 2)
                kc = min(1.0, 1 / (k + math.sqrt(max(k ** 2 - lam ** 2, 0))))
                det["trykk og bøyning"] = sn / (kc * fc) + max(sm, sm2) / fm
            else:
                det["strekk og bøyning"] = sn / ft + max(sm, sm2) / fm
            det["skjær"] = 1.5 * Vmaks / (0.67 * A) / fv
        else:  # betong: bøyning med nødvendig armering, og trykk
            fcd = m["fcd"] * 1e6
            b, h = ts["b"] / 1000, ts["h"] / 1000
            d = h - 0.05
            mu = Mymaks / (fcd * b * d * d) if d > 0 else 9
            det["bøyning"] = mu / 0.275
            As = Mymaks / (0.9 * d * 500e6 / 1.15) * 1e6 if d > 0 else 0
            det["_armering_mm2"] = As
            if Nmaks < 0:
                det["trykk"] = abs(Nmaks) / (0.8 * fcd * b * h)
        verdier = {k: v for k, v in det.items() if not k.startswith("_")}
        styrende = max(verdier, key=verdier.get)
        return {"utnyttelse": float(verdier[styrende]), "styrende": styrende, "detaljer": {k: round(float(v), 3) for k, v in det.items()}}
