"""Egenskapsbehandler (som Property Manager i ArchiCAD): prosjektets egne egenskaper med navn, gruppe, type, standardverdi
og hvilke deler de gjelder. Verdiene lagres i et egenskapssett med gruppens navn på hver del, så de følger med i IFC
(Pset) og kan brukes i lister, søk og grafiske overstyringer."""
import json

import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
TYPER = ("tekst", "tall", "janei", "liste", "formel")
# mengdene en formel kan bruke: {navn} i formelen
MENGDENAVN = ("lengde", "hoyde", "bredde", "tykkelse", "arealNetto", "arealBrutto", "volum", "aapninger", "antall")


def regn_formel(uttrykk, verdier):
    """Regner ut en formel trygt (bare tall, + − × ÷ ^, parenteser, round/min/max/abs og {navn} for verdier).
    Som ArchiCADs uttrykksbaserte egenskaper. Gir ValueError med forklaring ved feil."""
    import ast
    import re
    import operator as op
    navn = {}

    def bytt(m):
        k = m.group(1).strip()
        if k not in verdier or verdier[k] in (None, ""):
            raise ValueError(f"Formelen bruker «{k}», som ikke finnes for denne delen")
        try:
            navn["v%d" % len(navn)] = float(str(verdier[k]).replace(",", "."))
        except ValueError:
            raise ValueError(f"«{k}» er ikke et tall og kan ikke brukes i formelen")
        return "v%d" % (len(navn) - 1)
    kode = re.sub(r"\{([^{}]+)\}", bytt, str(uttrykk)).replace("^", "**").replace("×", "*").replace("÷", "/").replace(",", ".")
    try:
        tre = ast.parse(kode, mode="eval")
    except SyntaxError:
        raise ValueError("Formelen kan ikke leses – bruk tall, + − * / ^, parenteser og {navn}")
    ops = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.Pow: op.pow, ast.USub: op.neg, ast.UAdd: op.pos}
    fn = {"round": round, "min": min, "max": max, "abs": abs}

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.Name) and n.id in navn:
            return navn[n.id]
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Div) and b == 0:
                raise ValueError("Formelen deler på null")
            if isinstance(n.op, ast.Pow) and abs(b) > 10:
                raise ValueError("For stor eksponent i formelen")
            return ops[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in ops:
            return ops[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in fn and not n.keywords:
            return fn[n.func.id](*[ev(a) for a in n.args])
        raise ValueError("Formelen kan bare bruke tall, + − * / ^, parenteser, round, min, max, abs og {navn}")
    return float(ev(tre))
KLASSER = ("IfcWall", "IfcSlab", "IfcRoof", "IfcDoor", "IfcWindow", "IfcColumn", "IfcBeam", "IfcStair", "IfcRailing", "IfcSpace", "IfcCovering",
           "IfcCurtainWall", "IfcFurnishingElement", "IfcBuildingElementProxy")


class Egenskapsbehandler:
    def egenskapsdefinisjoner(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, "ViddeArch_Egenskaper") or {}
        try:
            return json.loads(d.get("Liste") or "[]")
        except Exception:
            return []

    def sett_egenskapsdefinisjoner(self, liste):
        ren = []
        sett = set()
        for x in liste or []:
            navn = str(x.get("navn") or "").strip()
            gruppe = str(x.get("gruppe") or "Prosjektdata").strip() or "Prosjektdata"
            if not navn:
                raise ValueError("Hver egenskap må ha et navn")
            if gruppe.startswith(("Pset_", "Qto_", "ViddeArch_")):
                raise ValueError("Gruppenavnet kan ikke begynne med Pset_, Qto_ eller ViddeArch_ – de er reservert")
            if (gruppe, navn) in sett:
                raise ValueError(f"Egenskapen «{navn}» finnes to ganger i gruppen «{gruppe}»")
            sett.add((gruppe, navn))
            typ = x.get("type") if x.get("type") in TYPER else "tekst"
            valg = [str(v) for v in (x.get("valg") or []) if str(v).strip()] if typ == "liste" else []
            if typ == "liste" and not valg:
                raise ValueError(f"Egenskapen «{navn}» er en liste og trenger minst ett valg")
            gjelder = [k for k in (x.get("gjelder") or []) if k in KLASSER]
            formel = str(x.get("formel") or "").strip() if typ == "formel" else ""
            if typ == "formel":
                if not formel:
                    raise ValueError(f"Egenskapen «{navn}» er en formel og trenger et uttrykk, f.eks. {{arealNetto}} * 1,1")
                try:
                    regn_formel(formel, {k: 1.0 for k in __import__("re").findall(r"\{([^{}]+)\}", formel)})
                except ValueError as e:
                    raise ValueError(f"Formelen for «{navn}»: {e}")
            ren.append({"navn": navn, "gruppe": gruppe, "type": typ, "valg": valg, "standard": x.get("standard"), "gjelder": gjelder,
                        "beskrivelse": str(x.get("beskrivelse") or ""), "formel": formel})

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Egenskaper", {"Liste": json.dumps(ren, ensure_ascii=False)})
            return {"definisjoner": ren}, set()
        return self.kjor(fn)[0]

    def _verdi(self, d, v):
        if d["type"] == "formel":
            raise ValueError(f"«{d['navn']}» regnes ut av formelen og kan ikke skrives inn")
        if v in (None, ""):
            return None
        if d["type"] == "tall":
            try:
                return float(str(v).replace(",", "."))
            except ValueError:
                raise ValueError(f"«{d['navn']}» må være et tall")
        if d["type"] == "janei":
            return bool(v) if not isinstance(v, str) else v.lower() in ("ja", "true", "1", "yes")
        if d["type"] == "liste" and str(v) not in d["valg"]:
            raise ValueError(f"«{v}» er ikke et av valgene for «{d['navn']}»")
        return str(v)

    def egne_egenskaper(self, gid):
        """Egenskapene som gjelder for delen, med verdien (eller standardverdien)."""
        el = self.f.by_guid(gid)
        ut = []
        for d in self.egenskapsdefinisjoner():
            if d["gjelder"] and not any(el.is_a(k) for k in d["gjelder"]):
                continue
            ps = uel.get_pset(el, d["gruppe"]) or {}
            v = ps.get(d["navn"])
            feil = None
            if d.get("type") == "formel":
                try:
                    v = round(regn_formel(d["formel"], self._formelverdier(el)), 4)
                except ValueError as e:
                    v, feil = None, str(e)
            ut.append({**d, "verdi": v, "satt": d["navn"] in ps, "feil": feil})
        return ut

    def _formelverdier(self, el):
        """Verdiene en formel kan bruke: delens mengder og de andre egne egenskapene (etter navn)."""
        verdier = {}
        try:
            verdier.update({k: v for k, v in self.mengde(el)[0].items() if isinstance(v, (int, float))})
        except Exception:
            pass
        for d in self.egenskapsdefinisjoner():
            if d.get("type") in ("tall",):
                v = (uel.get_pset(el, d["gruppe"]) or {}).get(d["navn"])
                if v is None and d.get("standard") not in (None, ""):
                    v = d["standard"]
                if v is not None:
                    verdier[d["navn"]] = v
        return verdier

    def oppdater_formler(self):
        """Regner ut alle formel-egenskaper og skriver verdiene inn i IFC-fila (gjøres når prosjektet lagres)."""
        defs = [d for d in self.egenskapsdefinisjoner() if d.get("type") == "formel"]
        if not defs:
            return 0
        n = 0
        for d in defs:
            klasser = d["gjelder"] or list(KLASSER)
            for k in klasser:
                for el in self.alle(k):
                    try:
                        v = round(regn_formel(d["formel"], self._formelverdier(el)), 4)
                    except ValueError:
                        continue
                    self._pset(el, d["gruppe"], {d["navn"]: v})
                    n += 1
        return n

    def sett_egen_egenskap(self, ids, gruppe, navn, verdi):
        d = next((x for x in self.egenskapsdefinisjoner() if x["gruppe"] == gruppe and x["navn"] == navn), None)
        if d is None:
            raise ValueError("Egenskapen finnes ikke – lag den i Egenskapsbehandleren først")
        v = self._verdi(d, verdi)

        def fn():
            berort = set()
            for g in ids:
                el = self.f.by_guid(g)
                if d["gjelder"] and not any(el.is_a(k) for k in d["gjelder"]):
                    continue
                self._pset(el, gruppe, {navn: v})
                berort.add(g)
            return {"endret": len(berort)}, berort
        return self.kjor(fn)
