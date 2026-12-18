# Farger på enkeltdeler: hvert materiale på en del (kledning, takstein, karm, dørblad …) kan få egen farge,
# uten å endre materialet i resten av prosjektet. Lagres i IFC som egenskap (ViddeArch_Farge) og brukes i 3D og render.
import json
import re

import ifcopenshell.util.element as uel

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def hex_til_rgb(h):
    return [int(h[1:3], 16) / 255.0, int(h[3:5], 16) / 255.0, int(h[5:7], 16) / 255.0]


def rgb_til_hex(c):
    return "#" + "".join(f"{max(0, min(255, round(float(x) * 255))):02x}" for x in c[:3])


class Farger:
    def fargeoverstyring(self, el):
        d = uel.get_pset(el, "ViddeArch_Farge") or {}
        try:
            v = json.loads(d.get("Materialer") or "{}")
        except Exception:
            v = {}
        return {k: x for k, x in v.items() if isinstance(x, str) and HEX.match(x)} if isinstance(v, dict) else {}

    def _bruk_farger(self, el, mats):
        ov = self.fargeoverstyring(el)
        if not ov:
            return mats
        for m in mats:
            n = m.get("navn") or ""
            if n in ov:
                m["farge"] = hex_til_rgb(ov[n])
                m["overstyrt"] = True
        return mats

    def farger_for(self, gid):
        """Materialene som synes på delen, med fargen de har nå og om den er endret for denne delen."""
        el = self.f.by_guid(gid)
        ov = self.fargeoverstyring(el)
        g = self.geometri([gid])["elementer"]
        ut, sett = [], set()
        for m in (g[0]["mat"] if g else []):
            n = m.get("navn") or ""
            if not n or n in sett:
                continue
            sett.add(n)
            ut.append({"materiale": n, "farge": rgb_til_hex(m["farge"]), "endret": n in ov, "glass": (m.get("gjennomsiktig") or 0) > 0.3})
        return {"materialer": ut}

    def sett_farge(self, ids, materiale, farge):
        """Gir materialet på de valgte delene en egen farge (#rrggbb). Tom farge setter den tilbake til materialets egen."""
        if not ids:
            raise ValueError("Velg en eller flere deler")
        if farge and not HEX.match(str(farge)):
            raise ValueError("Fargen må skrives som #rrggbb")
        if not materiale:
            raise ValueError("Velg hvilket materiale som skal få ny farge")

        def fn():
            b = set()
            for gid in ids:
                el = self.f.by_guid(gid)
                ov = self.fargeoverstyring(el)
                if farge:
                    ov[materiale] = str(farge).lower()
                else:
                    ov.pop(materiale, None)
                self._pset(el, "ViddeArch_Farge", {"Materialer": json.dumps(ov, ensure_ascii=False)})
                b.add(gid)
            return {"antall": len(b)}, b
        return self.kjor(fn)
