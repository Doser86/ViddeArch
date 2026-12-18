"""Del opp i 2D (som «Del opp i gjeldende visning» i ArchiCAD): valgte deler gjøres om til 2D-linjer, skravurer og tekst
slik de vises i planen akkurat nå. Brukes til detaljer og skisser som skal tegnes videre fritt. Originalen kan beholdes."""


class Eksploder:
    def eksploder(self, ids, etasje_id, behold=False):
        if not ids:
            raise ValueError("Velg delene som skal deles opp i 2D")
        t = self.tegn({"type": "plan", "etasje": etasje_id, "skala": 50})
        valgt = set(ids)
        # skravurstrekene blir én skravur per kuttflate i stedet for mange løse linjer
        biter = [p for p in t["prim"] if p.get("el") in valgt and p.get("lag") != "skravur"]
        if not biter:
            raise ValueError("De valgte delene vises ikke i planen")

        def fn():
            nye = []
            for p in biter:
                try:
                    if p["t"] == "linje":
                        nye.append(self.lagre_annotasjon(etasje_id, "linje", [list(p["a"][:2]), list(p["b"][:2])])["id"])
                    elif p["t"] == "flate" and len(p.get("ytre") or []) >= 3:
                        pts = [list(map(float, q[:2])) for q in p["ytre"]]
                        if pts[0] != pts[-1]:
                            pts.append(pts[0])
                        fyll = p.get("fyll")
                        if p.get("lag") in ("kutt", "sjikt") and any(q.get("el") == p.get("el") and q.get("lag") == "skravur" for q in t["prim"]):
                            nye.append(self.lagre_annotasjon(etasje_id, "skravur", pts[:-1], "Betong")["id"])
                        nye.append(self.lagre_annotasjon(etasje_id, "linje", pts)["id"])
                    elif p["t"] == "sirkel":
                        c, r = p["p"], float(p["r"])
                        import math
                        pts = [[c[0] + r * math.cos(2 * math.pi * i / 48), c[1] + r * math.sin(2 * math.pi * i / 48)] for i in range(49)]
                        nye.append(self.lagre_annotasjon(etasje_id, "linje", pts)["id"])
                    elif p["t"] == "tekst" and str(p.get("tekst") or "").strip():
                        nye.append(self.lagre_annotasjon(etasje_id, "tekst", [list(p["p"][:2])], str(p["tekst"]), float(p.get("h") or 2.5))["id"])
                except Exception:
                    continue
            berort = set()
            if not behold:
                _r, b = self.slett([g for g in ids])
                berort |= set(b)
            return {"nye": len(nye), "slettet": not behold}, berort
        return self.kjor(fn)
