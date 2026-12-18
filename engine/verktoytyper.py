"""Ferdige typer for verktøyene som ikke har lagoppbygde typer (tak, søyle, rekkverk, glassfasade, trapp): hver type har
navn, gruppe, parametre til verktøyet og et lite forhåndsbilde (tegnes i brukerflaten ut fra «bilde»). Når en del
lages, får den en ekte IFC-type (IfcRoofType, IfcColumnType …) med materiale, så typen følger med i lister og IFC."""
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run

# tak: lag fra oversiden og ned (samme materialer som vegger og dekker)
TAK = {
    "Saltak, takstein, sperretak 223": ("Skrå tak", [("Takstein", 0.030), ("Lekter og lufting", 0.072), ("Undertak", 0.003), ("Sperrer og isolasjon", 0.223), ("Dampsperre", 0.0002), ("Gips", 0.0125)]),
    "Saltak, stålplater, sperretak 223": ("Skrå tak", [("Stålplater", 0.010), ("Lekter og lufting", 0.072), ("Undertak", 0.003), ("Sperrer og isolasjon", 0.223), ("Dampsperre", 0.0002), ("Gips", 0.0125)]),
    "Saltak, takpapp på sutak, sperretak 250": ("Skrå tak", [("Takpapp", 0.005), ("Sutak (rupanel)", 0.023), ("Lufting", 0.048), ("Undertak", 0.003), ("Sperrer og isolasjon", 0.250), ("Dampsperre", 0.0002), ("Gips", 0.0125)]),
    "Torvtak, sperretak 223": ("Skrå tak", [("Torv", 0.150), ("Drensmatte", 0.008), ("Takbelegg", 0.004), ("Sutak (rupanel)", 0.023), ("Lufting", 0.048), ("Sperrer og isolasjon", 0.223), ("Dampsperre", 0.0002), ("Gips", 0.0125)]),
    "Sedumtak, skrått, sperretak 223": ("Skrå tak", [("Sedummatte", 0.030), ("Vekstmedium", 0.020), ("Rotsperre", 0.001), ("Takbelegg", 0.004), ("Sutak (rupanel)", 0.023), ("Lufting", 0.048), ("Sperrer og isolasjon", 0.223), ("Dampsperre", 0.0002), ("Gips", 0.0125)]),
    "Skifertak, sperretak 223": ("Skrå tak", [("Skifer", 0.020), ("Lekter og lufting", 0.072), ("Undertak", 0.003), ("Sperrer og isolasjon", 0.223), ("Dampsperre", 0.0002), ("Gips", 0.0125)]),
    "Flatt tak, takbelegg på 300 isolasjon, betong": ("Flate tak", [("Takbelegg", 0.006), ("Isolasjon med fall", 0.300), ("Dampsperre", 0.0002), ("Betong", 0.220)]),
    "Sedumtak, flatt, 300 isolasjon, betong": ("Flate tak", [("Sedummatte", 0.030), ("Vekstmedium", 0.050), ("Drensmatte", 0.025), ("Rotsperre", 0.001), ("Takbelegg", 0.006), ("Isolasjon med fall", 0.300), ("Dampsperre", 0.0002), ("Betong", 0.220)]),
    "Grønt tak, intensivt (gress), betong": ("Flate tak", [("Torv", 0.050), ("Vekstmedium", 0.200), ("Filterduk", 0.002), ("Drensmatte", 0.040), ("Rotsperre", 0.001), ("Takbelegg", 0.006), ("Isolasjon med fall", 0.300), ("Dampsperre", 0.0002), ("Betong", 0.250)]),
    "Flatt tak, takbelegg, trebjelker": ("Flate tak", [("Takbelegg", 0.006), ("Sutak (rupanel)", 0.022), ("Isolasjon med fall", 0.100), ("Bjelkelag og isolasjon", 0.250), ("Dampsperre", 0.0002), ("Gips", 0.0125)]),
}
EKSTRA_MAT = {
    "Stålplater": ("steel", (0.32, 0.34, 0.38)), "Takpapp": ("membrane", (0.18, 0.18, 0.2)), "Sutak (rupanel)": ("wood", (0.82, 0.72, 0.55)),
    "Torv": ("vegetation", (0.36, 0.48, 0.24)), "Sedummatte": ("vegetation", (0.52, 0.55, 0.30)), "Vekstmedium": ("soil", (0.42, 0.34, 0.26)),
    "Drensmatte": ("plastic", (0.15, 0.15, 0.16)), "Rotsperre": ("membrane", (0.20, 0.22, 0.24)), "Filterduk": ("membrane", (0.85, 0.85, 0.82)), "Skifer": ("stone", (0.28, 0.30, 0.33)), "Glass": ("glass", (0.62, 0.76, 0.84)),
    "Aluminium": ("aluminium", (0.78, 0.79, 0.8)), "Tre (furu)": ("wood", (0.86, 0.72, 0.52)), "Eik": ("wood", (0.72, 0.55, 0.36)),
}

TYPER = {
    "tak": [{"navn": n, "gruppe": g, "p": {"tykkelse": round(sum(t for _, t in lag), 4)}, "lag": lag, "bilde": {"art": "lag"}} for n, (g, lag) in TAK.items()],
    "soyle": [
        {"navn": "Betongsøyle 200 × 200", "gruppe": "Betong", "p": {"form": "rektangel", "bredde": 0.2, "dybde": 0.2, "materiale": "betong"}, "bilde": {"art": "soyle", "form": "rektangel", "mat": "betong"}},
        {"navn": "Betongsøyle 300 × 300", "gruppe": "Betong", "p": {"form": "rektangel", "bredde": 0.3, "dybde": 0.3, "materiale": "betong"}, "bilde": {"art": "soyle", "form": "rektangel", "mat": "betong"}},
        {"navn": "Betongsøyle Ø300", "gruppe": "Betong", "p": {"form": "rund", "bredde": 0.3, "dybde": 0.3, "materiale": "betong"}, "bilde": {"art": "soyle", "form": "rund", "mat": "betong"}},
        {"navn": "Stålsøyle 100 × 100 (hulprofil)", "gruppe": "Stål", "p": {"form": "rektangel", "bredde": 0.1, "dybde": 0.1, "materiale": "stål"}, "bilde": {"art": "soyle", "form": "rektangel", "mat": "stål"}},
        {"navn": "Stålsøyle Ø114 (rør)", "gruppe": "Stål", "p": {"form": "rund", "bredde": 0.114, "dybde": 0.114, "materiale": "stål"}, "bilde": {"art": "soyle", "form": "rund", "mat": "stål"}},
        {"navn": "Limtresøyle 140 × 140", "gruppe": "Tre", "p": {"form": "rektangel", "bredde": 0.14, "dybde": 0.14, "materiale": "tre"}, "bilde": {"art": "soyle", "form": "rektangel", "mat": "tre"}},
        {"navn": "Limtresøyle 190 × 190", "gruppe": "Tre", "p": {"form": "rektangel", "bredde": 0.19, "dybde": 0.19, "materiale": "tre"}, "bilde": {"art": "soyle", "form": "rektangel", "mat": "tre"}},
    ],
    "rekkverk": [
        {"navn": "Spilerekkverk stål 1000", "gruppe": "Stål", "p": {"hoyde": 1.0, "fylling": "spiler", "materiale": "stål"}, "bilde": {"art": "rekkverk", "fylling": "spiler", "mat": "stål"}},
        {"navn": "Spilerekkverk tre 1000", "gruppe": "Tre", "p": {"hoyde": 1.0, "fylling": "spiler", "materiale": "tre"}, "bilde": {"art": "rekkverk", "fylling": "spiler", "mat": "tre"}},
        {"navn": "Glassrekkverk 1000", "gruppe": "Glass", "p": {"hoyde": 1.0, "fylling": "glass", "materiale": "stål"}, "bilde": {"art": "rekkverk", "fylling": "glass", "mat": "stål"}},
        {"navn": "Glassrekkverk 1200 (over 0,5 m fall)", "gruppe": "Glass", "p": {"hoyde": 1.2, "fylling": "glass", "materiale": "stål"}, "bilde": {"art": "rekkverk", "fylling": "glass", "mat": "stål"}},
        {"navn": "Stakittgjerde tre 1000", "gruppe": "Gjerde", "p": {"hoyde": 1.0, "fylling": "stakitt", "materiale": "tre"}, "bilde": {"art": "rekkverk", "fylling": "spiler", "mat": "tre"}},
        {"navn": "Stakittgjerde tre 1200", "gruppe": "Gjerde", "p": {"hoyde": 1.2, "fylling": "stakitt", "materiale": "tre"}, "bilde": {"art": "rekkverk", "fylling": "spiler", "mat": "tre"}},
        {"navn": "Håndløper på vegg 900", "gruppe": "Håndløper", "p": {"hoyde": 0.9, "fylling": "ingen", "materiale": "tre"}, "bilde": {"art": "rekkverk", "fylling": "ingen", "mat": "tre"}},
    ],
    "glassfasade": [
        {"navn": "Aluminium 50, felt 1200", "gruppe": "Aluminium", "p": {"rute": 1.2, "losholt": 0, "profil": 0.05, "dybde": 0.15}, "bilde": {"art": "glassfasade", "felt": 3, "losholt": False}},
        {"navn": "Aluminium 60, felt 900, losholt 2100", "gruppe": "Aluminium", "p": {"rute": 0.9, "losholt": 2.1, "profil": 0.06, "dybde": 0.18}, "bilde": {"art": "glassfasade", "felt": 4, "losholt": True}},
        {"navn": "Tre-aluminium 70, felt 1200, losholt 2400", "gruppe": "Tre-aluminium", "p": {"rute": 1.2, "losholt": 2.4, "profil": 0.07, "dybde": 0.2}, "bilde": {"art": "glassfasade", "felt": 3, "losholt": True, "tre": True}},
        {"navn": "Butikkfasade, felt 1800", "gruppe": "Aluminium", "p": {"rute": 1.8, "losholt": 0, "profil": 0.06, "dybde": 0.15}, "bilde": {"art": "glassfasade", "felt": 2, "losholt": False}},
    ],
    "trapp": [
        {"navn": "Rett trapp, tre, bredde 900", "gruppe": "Tre", "p": {"form": "rett", "bredde": 0.9, "materiale": "tre"}, "bilde": {"art": "trapp", "form": "rett"}},
        {"navn": "Rett trapp, betong, bredde 1200", "gruppe": "Betong", "p": {"form": "rett", "bredde": 1.2, "materiale": "betong"}, "bilde": {"art": "trapp", "form": "rett"}},
        {"navn": "Kvartsvingt (L) trapp, tre, bredde 900", "gruppe": "Tre", "p": {"form": "L", "bredde": 0.9, "materiale": "tre"}, "bilde": {"art": "trapp", "form": "L"}},
        {"navn": "U-trapp med repos, betong, bredde 1200", "gruppe": "Betong", "p": {"form": "U", "bredde": 1.2, "materiale": "betong"}, "bilde": {"art": "trapp", "form": "U"}},
        {"navn": "Rett trapp, stål med tretrinn, bredde 1000", "gruppe": "Stål", "p": {"form": "rett", "bredde": 1.0, "materiale": "stål"}, "bilde": {"art": "trapp", "form": "rett"}},
    ],
}
IFCTYPE = {"tak": "IfcRoofType", "soyle": "IfcColumnType", "rekkverk": "IfcRailingType", "glassfasade": "IfcCurtainWallType", "trapp": "IfcStairType"}
PREDEF = {"tak": None, "soyle": "COLUMN", "rekkverk": "GUARDRAIL", "glassfasade": None, "trapp": None}


class Verktoytyper:
    def verktoytyper(self):
        """Typene per verktøy, med lag og farger for forhåndsbildene."""
        ut = {}
        for v, liste in TYPER.items():
            rader = []
            for x in liste:
                r = {k: x[k] for k in ("navn", "gruppe", "p", "bilde")}
                if x.get("lag"):
                    r["lag"] = [{"materiale": m, "tykkelse": t, "farge": self._farge_for(m)} for m, t in x["lag"]]
                    r["tykkelse"] = round(sum(t for _, t in x["lag"]), 4)
                rader.append(r)
            ut[v] = rader
        # egne søyletyper fra typebehandleren
        for t in self.alle("IfcColumnType"):
            d = uel.get_pset(t, "ViddeArch_Type") or {}
            if d.get("Gruppe") == "Egne typer" and d.get("Form"):
                ut["soyle"].insert(0, {"navn": t.Name, "gruppe": "Egne typer", "p": {"form": d["Form"], "bredde": d.get("Bredde"), "dybde": d.get("Dybde"), "materiale": d.get("Materiale") or "betong"},
                                       "bilde": {"art": "soyle", "form": d["Form"], "mat": d.get("Materiale") or "betong"}})
        return {"typer": ut}

    def _farge_for(self, navn):
        try:
            import materialer as _mb
            d = _mb.oppslag(_mb.ALIAS.get(navn, navn))
            if d:
                return list(d["f"])
        except Exception:
            pass
        import mal
        return list((mal.MAT.get(navn) or EKSTRA_MAT.get(navn) or ("", (0.8, 0.8, 0.8)))[1])

    def _kat_for(self, navn):
        import mal
        return (mal.MAT.get(navn) or EKSTRA_MAT.get(navn) or ("", None))[0]

    def bruk_verktoytype(self, gid, verktoy, navn):
        """Gir delen IFC-typen for verktøytypen (lages første gang), med materialer."""
        if not navn or verktoy not in TYPER:
            return
        x = next((t for t in TYPER[verktoy] if t["navn"] == navn), None)
        if x is None:
            # egen type fra prosjektet med samme navn
            egen = next((t for t in self.alle(IFCTYPE[verktoy]) if t.Name == navn), None)
            if egen is not None:
                try:
                    API("type.assign_type", self.f, related_objects=[self.f.by_guid(gid)], relating_type=egen)
                except Exception:
                    pass
            return
        try:
            el = self.f.by_guid(gid)
        except RuntimeError:
            return
        klasse = IFCTYPE[verktoy]
        typ = next((t for t in self.alle(klasse) if t.Name == navn), None)
        if typ is None:
            typ = API("root.create_entity", self.f, ifc_class=klasse, name=navn, predefined_type=PREDEF.get(verktoy) or "NOTDEFINED")
            self._pset(typ, "ViddeArch_Type", {"Gruppe": x["gruppe"], "Verktoy": verktoy})
            if x.get("lag"):
                sett = API("material.add_material_set", self.f, name=navn, set_type="IfcMaterialLayerSet")
                for m, t in x["lag"]:
                    ly = API("material.add_layer", self.f, layer_set=sett, material=self._materiale(m, self._kat_for(m), tuple(self._farge_for(m))))
                    API("material.edit_layer", self.f, layer=ly, attributes={"LayerThickness": self.tilp(t)})
                API("material.assign_material", self.f, products=[typ], type="IfcMaterialLayerSet", material=sett)
        pt = uel.get_predefined_type(el) if hasattr(uel, "get_predefined_type") else None
        API("type.assign_type", self.f, related_objects=[el], relating_type=typ)
        # type.assign_type tømmer delens PredefinedType – sett den tilbake
        try:
            if pt and hasattr(el, "PredefinedType") and el.PredefinedType in (None, "NOTDEFINED"):
                el.PredefinedType = pt
        except Exception:
            pass
        if x.get("lag"):
            # taket viser materialet fra typen (sjiktene), ikke delens eget enkeltmateriale
            try:
                API("material.unassign_material", self.f, products=[el])
            except Exception:
                pass

    def lag_med_type(self, lag, verktoy, navn, type_id=None):
        """Kjører lag() (som lager én del) og gir delen verktøytypen eller en egen type fra prosjektet – i samme angresteg."""
        def fn():
            res, berort = lag()
            if isinstance(res, dict) and res.get("id"):
                if type_id:
                    try:
                        typ = self.f.by_guid(type_id)
                        el = self.f.by_guid(res["id"])
                        API("type.assign_type", self.f, related_objects=[el], relating_type=typ)
                        if uel.get_material(typ) is not None:
                            API("material.unassign_material", self.f, products=[el])
                    except Exception:
                        pass
                elif navn:
                    self.bruk_verktoytype(res["id"], verktoy, navn)
            return res, berort
        return self.kjor(fn)
