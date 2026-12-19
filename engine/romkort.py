# ViddeArch – romkort: ett ark per rom med planutsnitt av rommet og en tabell med mål, overflater og farger,
# romkrav og møbler (fra romskjemaet). Brukes i interiør- og brukerprosesser.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.


class Romkort:
    def romkort_defs(self):
        if self.f is None:
            return []
        ut = []
        for sp in self.alle("IfcSpace"):
            if hasattr(self, "er_parkering") and self.er_parkering(sp):
                continue
            beh = sp.Decomposes[0].RelatingObject if sp.Decomposes else self._beholder(sp)
            if beh is None or not beh.is_a("IfcBuildingStorey"):
                continue
            ut.append({"id": "romkort-" + sp.GlobalId, "type": "romkort", "navn": f"Romkort – {sp.Name or ''} {sp.LongName or ''}".strip(), "rom": sp.GlobalId, "etasje": beh.GlobalId})
        return sorted(ut, key=lambda d: d["navn"])

    def tegn_romkort(self, rom_id, skala=50):
        sp = self.f.by_guid(rom_id)
        beh = sp.Decomposes[0].RelatingObject if sp.Decomposes else self._beholder(sp)
        poly, _, _ = self._rom_polygon(sp)
        if poly is None or poly.is_empty:
            raise ValueError("Rommet har ikke noe omriss")
        x0, y0, x1, y1 = poly.bounds
        boks = (x0 - 0.6, y0 - 0.6, x1 + 0.6, y1 + 0.6)
        t = self.tegn_plan(beh.GlobalId, 1.2, False, "")
        prim = [p for p in self._klipp(t["prim"], boks) if not p.get("detaljmerke")]
        rad = next((r for r in self.romskjema()["rader"] if r["id"] == rom_id), None)
        if rad is None:
            return {"prim": prim, "navn": f"Romkort – {sp.Name or ''}", "type": "romkort"}
        mm = float(skala or 50) / 1000.0  # 1 mm på arket i modellmeter
        tx, ty, dy = boks[2] + 12 * mm, boks[3], 4.2 * mm
        linjer = [("t", f"{rad['nummer']} {rad['navn']}".strip(), 4.0), ("", f"{rad['etasje']}", 2.4), ("", "", 2.0),
                  ("h", "Mål", 2.8),
                  ("", f"Gulv {rad['mengde'].get('gulv', 0):.1f} m² · høyde {rad['mengde'].get('hoyde', 0):.2f} m".replace(".", ","), 2.2),
                  ("", f"Vegger {rad['mengde'].get('veggNetto', 0):.1f} m² netto · lister {rad['mengde'].get('lister', 0):.1f} m".replace(".", ","), 2.2),
                  ("", f"Dører {rad['mengde'].get('dorer', 0)} · vinduer {rad['mengde'].get('vinduer', 0)}", 2.2), ("", "", 2.0),
                  ("h", "Overflater og farger", 2.8)]
        for f, navn in (("gulv", "Gulv"), ("vegg", "Vegg"), ("himling", "Himling"), ("list", "List")):
            ov = rad["overflater"].get(f) or "–"
            kode = (rad["farger"].get(f) or {}).get("kode") or ""
            linjer.append(("f" + f, f"{navn}: {ov}" + (f" · {kode}" if kode else ""), 2.2))
        linjer += [("", "", 2.0), ("h", "Romkrav", 2.8)]
        for k, navn in (("bruk", "Bruk"), ("lux", "Belysning"), ("lyd", "Lyd"), ("temperatur", "Temperatur"), ("merknad", "Merknad")):
            linjer.append(("", f"{navn}: {rad['krav'].get(k) or '–'}", 2.2))
        linjer += [("", "", 2.0), ("h", "Møbler og utstyr", 2.8)]
        for m in rad["mobler"] or [{"navn": "–", "antall": 0}]:
            linjer.append(("", f"{m['antall']} × {m['navn']}" if m["antall"] else "–", 2.2))
        y = ty
        for art, tekst, h in linjer:
            if art.startswith("f"):
                farge = (rad["farger"].get(art[1:]) or {}).get("farge")
                if farge:
                    prim.append({"t": "flate", "ytre": [(tx, y - 0.5 * mm), (tx + 3 * mm, y - 0.5 * mm), (tx + 3 * mm, y + 2.5 * mm), (tx, y + 2.5 * mm)], "fyll": farge, "lag": "sone"})
                prim.append({"t": "tekst", "p": (tx + 4.5 * mm, y), "tekst": tekst, "h": h, "lag": "tekst", "anker": "start"})
            elif tekst:
                prim.append({"t": "tekst", "p": (tx, y), "tekst": tekst, "h": h, "lag": "tekst", "anker": "start"})
            y -= dy * (h / 2.2) if art in ("t", "h") else dy
        return {"prim": prim, "navn": f"Romkort – {rad['nummer']} {rad['navn']}".strip(), "type": "romkort"}
