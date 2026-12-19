# ViddeArch – beregningskjerne for statikk: lineær rammeanalyse i 3D med stivhetsmetoden.
# Staver er 2-knuters bjelkeelementer (Euler–Bernoulli) med seks frihetsgrader per knute (ux, uy, uz, rx, ry, rz).
# Gir forskyvninger, opplagerkrefter og snittkrefter langs stavene. Egen kode, ingen eksterne beregningsprogram.
# Enheter: meter, newton, pascal.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import numpy as np


class Ramme:
    """Ramme i 3D. Bruk: knute(), stav(), opplager(), punktlast(), linjelast(), los()."""

    def __init__(self):
        self.knuter = []          # [(x, y, z)]
        self.staver = []          # dict: a, b, E, G, A, Iy, Iz, J, ref (lokal z-retning), navn
        self.fast = {}            # knute -> [bool]*6 (True = holdt)
        self.fjar = {}            # knute -> [k]*6 (fjærstivhet, valgfri)
        self.pkt = {}             # knute -> [Fx, Fy, Fz, Mx, My, Mz] globalt
        self.lin = []             # (stav, qx, qy, qz) jevnt fordelt, globalt N/m

    # ---------- inndata ----------
    def knute(self, p, toleranse=1e-4):
        p = tuple(float(c) for c in p)
        for i, q in enumerate(self.knuter):
            if sum((a - b) ** 2 for a, b in zip(p, q)) < toleranse ** 2:
                return i
        self.knuter.append(p)
        return len(self.knuter) - 1

    def stav(self, a, b, E, G, A, Iy, Iz, J, ref=None, navn="", frigjort=None):
        """Stav fra knute a til b. Iy: bøyning om lokal y (sterk akse for bjelker når lokal z er opp), Iz om lokal z.
        ref: retning som lokal z skal ligge nærmest (standard: global Z, eller global X for loddrette staver).
        frigjort: {"a": [rx,ry,rz], "b": [...]} – leddforbindelse i enden (moment frigjort)."""
        self.staver.append({"a": a, "b": b, "E": float(E), "G": float(G), "A": float(A), "Iy": float(Iy), "Iz": float(Iz),
                            "J": float(J), "ref": ref, "navn": navn, "frigjort": frigjort or {}})
        return len(self.staver) - 1

    def opplager(self, k, ux=True, uy=True, uz=True, rx=True, ry=True, rz=True):
        self.fast[k] = [ux, uy, uz, rx, ry, rz]

    def punktlast(self, k, F=(0, 0, 0), M=(0, 0, 0)):
        v = self.pkt.setdefault(k, [0.0] * 6)
        for i, x in enumerate(list(F) + list(M)):
            v[i] += float(x)

    def linjelast(self, s, q=(0, 0, 0)):
        self.lin.append((s, *[float(x) for x in q]))

    # ---------- elementer ----------
    def _akser(self, s):
        A = np.array(self.knuter[s["a"]]); B = np.array(self.knuter[s["b"]])
        L = float(np.linalg.norm(B - A))
        if L < 1e-9:
            raise ValueError(f"Staven {s['navn'] or ''} har null lengde")
        ex = (B - A) / L
        ref = np.array(s["ref"], float) if s["ref"] is not None else (np.array([1.0, 0, 0]) if abs(ex[2]) > 0.999 else np.array([0, 0, 1.0]))
        ey = np.cross(ref, ex)
        if np.linalg.norm(ey) < 1e-9:
            ey = np.cross(np.array([1.0, 0, 0]), ex)
        ey /= np.linalg.norm(ey)
        ez = np.cross(ex, ey)
        return L, np.vstack([ex, ey, ez])

    @staticmethod
    def _k_lokal(L, E, G, A, Iy, Iz, J):
        k = np.zeros((12, 12))
        EA, GJ = E * A / L, G * J / L
        k[0, 0] = k[6, 6] = EA; k[0, 6] = k[6, 0] = -EA
        k[3, 3] = k[9, 9] = GJ; k[3, 9] = k[9, 3] = -GJ
        # bøyning i x–y-planet (om lokal z, Iz): v og θz
        a, b, c, d = 12 * E * Iz / L ** 3, 6 * E * Iz / L ** 2, 4 * E * Iz / L, 2 * E * Iz / L
        for (i, j, v) in ((1, 1, a), (1, 5, b), (1, 7, -a), (1, 11, b), (5, 5, c), (5, 7, -b), (5, 11, d), (7, 7, a), (7, 11, -b), (11, 11, c)):
            k[i, j] = k[j, i] = v
        # bøyning i x–z-planet (om lokal y, Iy): w og θy (motsatt fortegn på koblingen)
        a, b, c, d = 12 * E * Iy / L ** 3, 6 * E * Iy / L ** 2, 4 * E * Iy / L, 2 * E * Iy / L
        for (i, j, v) in ((2, 2, a), (2, 4, -b), (2, 8, -a), (2, 10, -b), (4, 4, c), (4, 8, b), (4, 10, d), (8, 8, a), (8, 10, b), (10, 10, c)):
            k[i, j] = k[j, i] = v
        return k

    @staticmethod
    def _fastinnspent(L, qy, qz, qx):
        """Ekvivalente knutelaster (lokalt) for jevnt fordelt last."""
        f = np.zeros(12)
        f[0] = f[6] = qx * L / 2
        f[1] = f[7] = qy * L / 2; f[5] = qy * L ** 2 / 12; f[11] = -qy * L ** 2 / 12
        f[2] = f[8] = qz * L / 2; f[4] = -qz * L ** 2 / 12; f[10] = qz * L ** 2 / 12
        return f

    def _kondenser(self, k, f, s):
        """Leddforbindelser: frigjorte rotasjoner kondenseres ut av elementet."""
        fr = s.get("frigjort") or {}
        ut = [3 + i for i, x in enumerate(fr.get("a", [False] * 3)) if x] + [9 + i for i, x in enumerate(fr.get("b", [False] * 3)) if x]
        if not ut:
            return k, f, ut
        beh = [i for i in range(12) if i not in ut]
        krr = k[np.ix_(ut, ut)]
        kbr = k[np.ix_(beh, ut)]
        inv = np.linalg.pinv(krr)
        k2 = np.zeros_like(k); f2 = np.zeros_like(f)
        k2[np.ix_(beh, beh)] = k[np.ix_(beh, beh)] - kbr @ inv @ kbr.T
        f2[beh] = f[beh] - kbr @ inv @ f[ut]
        return k2, f2, ut

    # ---------- løsning ----------
    def los(self, n_punkter=11):
        n = len(self.knuter)
        if not n or not self.staver:
            raise ValueError("Rammen har ingen staver")
        K = np.zeros((6 * n, 6 * n)); F = np.zeros(6 * n)
        for k, v in self.pkt.items():
            F[6 * k:6 * k + 6] += v
        last_per_stav = {}
        for (si, qx, qy, qz) in self.lin:
            last_per_stav.setdefault(si, np.zeros(3))
            last_per_stav[si] += [qx, qy, qz]
        data = []
        for si, s in enumerate(self.staver):
            L, R = self._akser(s)
            T = np.zeros((12, 12))
            for i in range(4):
                T[3 * i:3 * i + 3, 3 * i:3 * i + 3] = R
            kl = self._k_lokal(L, s["E"], s["G"], s["A"], s["Iy"], s["Iz"], s["J"])
            qg = last_per_stav.get(si, np.zeros(3)); ql = R @ qg
            fl = self._fastinnspent(L, ql[1], ql[2], ql[0])
            kl0, fl0 = kl.copy(), fl.copy()
            kl, fl, ut = self._kondenser(kl, fl, s)
            kg = T.T @ kl @ T; fg = T.T @ fl
            idx = list(range(6 * s["a"], 6 * s["a"] + 6)) + list(range(6 * s["b"], 6 * s["b"] + 6))
            K[np.ix_(idx, idx)] += kg; F[idx] += fg
            data.append((L, R, T, kl0, fl0, ql, idx, ut))
        for k, v in self.fjar.items():
            for i, x in enumerate(v):
                K[6 * k + i, 6 * k + i] += float(x or 0)
        holdt = np.zeros(6 * n, bool)
        for k, v in self.fast.items():
            for i, x in enumerate(v):
                holdt[6 * k + i] = bool(x)
        fri = np.where(~holdt)[0]
        # frihetsgrader uten stivhet (f.eks. rotasjon i en ren leddknute) får en liten fjær så systemet kan løses
        diag = np.abs(np.diag(K))
        skala = max(float(diag.max()), 1.0)
        for i in fri:
            if diag[i] < skala * 1e-12:
                K[i, i] += skala * 1e-9
        u = np.zeros(6 * n)
        try:
            u[fri] = np.linalg.solve(K[np.ix_(fri, fri)], F[fri])
        except np.linalg.LinAlgError:
            raise ValueError("Bæresystemet er ustabilt (en mekanisme): sjekk opplager og forbindelser")
        if not np.all(np.isfinite(u)):
            raise ValueError("Bæresystemet er ustabilt (en mekanisme): sjekk opplager og forbindelser")
        Rk = K @ u - F
        reaksjoner = {int(k): [float(x) for x in Rk[6 * k:6 * k + 6]] for k in self.fast}
        staver = []
        for si, (L, R, T, kl, fl, ql, idx, ut) in enumerate(data):
            ue = T @ u[idx]
            if ut:
                # frigjorte ender: stavens egen endevridning regnes ut (den følger ikke knuten)
                beh = [i for i in range(12) if i not in ut]
                ue[ut] = np.linalg.pinv(kl[np.ix_(ut, ut)]) @ (fl[ut] - kl[np.ix_(ut, beh)] @ ue[beh])
            fe = kl @ ue - fl  # endekrefter lokalt (på staven)
            punkter = []
            for t in np.linspace(0, 1, n_punkter):
                x = t * L
                N = -fe[0] - ql[0] * x
                Vy = fe[1] + ql[1] * x
                Vz = fe[2] + ql[2] * x
                Tx = -fe[3]
                Mz = -fe[5] + fe[1] * x + ql[1] * x ** 2 / 2
                My = fe[4] + fe[2] * x + ql[2] * x ** 2 / 2
                # nedbøyning langs staven (lokal y og z) fra kubisk form + fordelt last (relativt til korden)
                w = self._utbøyning(ue, L, x, ql, self.staver[si])
                punkter.append({"x": float(x), "N": float(N), "Vy": float(Vy), "Vz": float(Vz), "T": float(Tx), "My": float(My), "Mz": float(Mz),
                                "dy": float(w[0]), "dz": float(w[1])})
            staver.append({"stav": si, "navn": self.staver[si]["navn"], "L": float(L), "ende": [float(x) for x in fe], "punkter": punkter})
        return {"u": [[float(x) for x in u[6 * k:6 * k + 6]] for k in range(n)], "reaksjoner": reaksjoner, "staver": staver}

    def _utbøyning(self, ue, L, x, ql, s):
        xi = x / L
        N1, N2 = 1 - 3 * xi ** 2 + 2 * xi ** 3, L * (xi - 2 * xi ** 2 + xi ** 3)
        N3, N4 = 3 * xi ** 2 - 2 * xi ** 3, L * (-xi ** 2 + xi ** 3)
        E = s["E"]
        v = N1 * ue[1] + N2 * ue[5] + N3 * ue[7] + N4 * ue[11] + ql[1] * x ** 2 * (L - x) ** 2 / (24 * E * s["Iz"])
        w = N1 * ue[2] - N2 * ue[4] + N3 * ue[8] - N4 * ue[10] + ql[2] * x ** 2 * (L - x) ** 2 / (24 * E * s["Iy"])
        korde_v = (1 - xi) * ue[1] + xi * ue[7]
        korde_w = (1 - xi) * ue[2] + xi * ue[8]
        return v - korde_v, w - korde_w
