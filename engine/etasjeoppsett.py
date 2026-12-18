"""Etasjeinnstillinger (som «Etasjeinnstillinger» i ArchiCAD): bygg opp etasjene selv – legg til over og under,
slett, gi navn, sett høyden på hver etasje og koten på den nederste. Koten til etasjene over regnes ut fra høydene,
så endrer du høyden på én etasje, flyttes alle over med (og vegger som går til etasjen over følger med)."""
import ifcopenshell.util.element as uel


class Etasjeoppsett:
    def _lagret_hoyde(self, e):
        d = uel.get_pset(e, "ViddeArch_Etasje") or {}
        try:
            h = float(d.get("Hoyde"))
            return h if h > 0 else None
        except (TypeError, ValueError):
            return None

    def etasjeoppsett(self, rader, nederste_kote=None, slett_innhold=False):
        """rader: liste nederst → øverst med {id (tom for ny), navn, hoyde (m)}. nederste_kote (m) gjelder den første raden.
        Etasjer som ikke er med i lista, slettes (med innhold bare når slett_innhold er satt)."""
        if not rader:
            raise ValueError("Prosjektet må ha minst én etasje")
        for r in rader:
            h = float(r.get("hoyde") or 0)
            if h <= 0.5 or h > 50:
                raise ValueError(f"Etasjehøyden for «{r.get('navn') or '?'}» må være mellom 0,5 og 50 m")
            if not (r.get("navn") or "").strip():
                raise ValueError("Alle etasjer må ha et navn")
        finnes = {e["id"]: e for e in self.etasjer()}
        behold = {r["id"] for r in rader if r.get("id")}
        borte = [gid for gid in finnes if gid not in behold]
        fulle = []
        for gid in borte:
            e = self.f.by_guid(gid)
            innhold = [x for x in uel.get_decomposition(e) if x.is_a("IfcProduct")]
            if innhold:
                fulle.append((e.Name, len(innhold), [x.GlobalId for x in innhold]))
        if fulle and not slett_innhold:
            navn = ", ".join(f"«{n}» ({k} deler)" for n, k, _ in fulle)
            raise ValueError(f"Etasjen {navn} har innhold. Flytt delene til en annen etasje først, eller kryss av for å slette innholdet også.")
        kote0 = float(nederste_kote) if nederste_kote is not None else (min((e["kote"] for e in finnes.values()), default=0.0))

        def fn():
            berort = set()
            import ifcopenshell.api as api
            for _, _, ids in fulle:
                self.slett(ids)
            for gid in borte:
                api.run("root.remove_product", self.f, product=self.f.by_guid(gid))
            kote = kote0
            ut = []
            for r in rader:
                h = float(r["hoyde"])
                if r.get("id") and r["id"] in finnes:
                    gid = r["id"]
                    gammel = finnes[gid]
                    self.endre_etasje(gid, r["navn"].strip(), kote if abs(gammel["kote"] - kote) > 1e-6 else None)
                    e = self.f.by_guid(gid)
                else:
                    e = self._ny_etasje(r["navn"].strip(), kote)
                self._pset(e, "ViddeArch_Etasje", {"Hoyde": h})
                ut.append(e.GlobalId)
                kote += h
            berort |= self._oppdater_toppkobling()
            return {"etasjer": ut}, berort
        return self.kjor(fn)[0]
