"""ViddeArch-prosjektfil (.vidarch) – vårt eget lagringsformat, som .pln i ArchiCAD.

Fila er et zip-arkiv med:
  modell.ifc      – hele modellen (IFC4, åpnes av alle BIM-program om den pakkes ut)
  prosjekt.json   – formatversjon, programversjon, når den ble lagret, referansemodeller og innstillinger for visningen
  miniatyr.jpg    – lite bilde av modellen, vises i «Siste prosjekter»
  ressurser/      – innebygde filer (f.eks. referansemodeller som skal følge med)

Lagring skjer trygt: først til en midlertidig fil, så byttes den inn. Forrige versjon beholdes som en sikkerhetskopi
(<navn>.vidarch.bak), slik ArchiCAD gjør med .BPN. IFC lagres ikke lenger som prosjektfil, men eksporteres (Fil → Eksporter)."""
import base64
import datetime
import json
import os
import shutil
import tempfile
import zipfile

import ifcopenshell

FILTYPE = ".vidarch"
FORMAT = "ViddeArch-prosjekt"
FORMATVERSJON = 1


def er_prosjektfil(sti):
    if not sti or not os.path.isfile(sti):
        return False
    try:
        with zipfile.ZipFile(sti) as z:
            return "prosjekt.json" in z.namelist() and "modell.ifc" in z.namelist()
    except zipfile.BadZipFile:
        return False


class Prosjektfil:
    def _prosjektinfo_ut(self, ui=None):
        refs = []
        for rid, r in (getattr(self, "ref", None) or {}).items():
            refs.append({"navn": r.get("navn"), "sti": r.get("sti")})
        return {"format": FORMAT, "formatversjon": FORMATVERSJON, "program": "ViddeArch", "programversjon": getattr(self, "VERSJON_APP", None),
                "lagret": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                "referanser": refs, "ui": ui or getattr(self, "_ui_tilstand", None) or {}}

    def lagre_prosjekt(self, sti, miniatyr=None, ui=None):
        """Lagrer prosjektet som .vidarch. miniatyr: data-URL eller base64 for et JPEG-bilde."""
        if not sti.lower().endswith(FILTYPE):
            sti += FILTYPE
        try:
            self.tildel_standardlag()
        except Exception:
            pass
        try:
            self.oppdater_formler()
        except Exception:
            pass
        mappe = os.path.dirname(os.path.abspath(sti)) or "."
        os.makedirs(mappe, exist_ok=True)
        fd, tmp = tempfile.mkstemp(suffix=".tmp", dir=mappe)
        os.close(fd)
        tmp_ifc = tmp + ".ifc"
        try:
            self.f.write(tmp_ifc)
            info = self._prosjektinfo_ut(ui)
            with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
                z.write(tmp_ifc, "modell.ifc")
                z.writestr("prosjekt.json", json.dumps(info, ensure_ascii=False, indent=1))
                bilde = miniatyr or getattr(self, "_miniatyr", None)
                if bilde:
                    try:
                        z.writestr("miniatyr.jpg", base64.b64decode(str(bilde).split(",")[-1]))
                    except (ValueError, TypeError):
                        pass
            # kontroll: fila kan leses før den erstatter den gamle
            with zipfile.ZipFile(tmp) as z:
                if z.testzip() is not None:
                    raise ValueError("Lagringen ble ufullstendig. Prøv igjen, eller lagre et annet sted.")
            if os.path.exists(sti):
                try:
                    shutil.copy2(sti, sti + ".bak")
                except OSError:
                    pass
            os.replace(tmp, sti)
        finally:
            for p in (tmp, tmp_ifc):
                try:
                    os.remove(p)
                except OSError:
                    pass
        if miniatyr:
            self._miniatyr = miniatyr
        if ui is not None:
            self._ui_tilstand = ui
        self.sti = sti
        self.endret = False
        return sti

    def aapne_prosjekt(self, sti):
        """Åpner en .vidarch-fil. Returnerer innstillingene for visningen og referanser som ikke ble funnet."""
        with zipfile.ZipFile(sti) as z:
            info = json.loads(z.read("prosjekt.json").decode("utf-8"))
            if info.get("format") != FORMAT:
                raise ValueError("Fila er ikke et ViddeArch-prosjekt")
            if int(info.get("formatversjon") or 0) > FORMATVERSJON:
                raise ValueError("Prosjektet er lagret med en nyere versjon av ViddeArch. Oppdater programmet for å åpne det.")
            d = tempfile.mkdtemp(prefix="vidarch-")
            ifc = os.path.join(d, "modell.ifc")
            with open(ifc, "wb") as fh:
                fh.write(z.read("modell.ifc"))
            mini = None
            if "miniatyr.jpg" in z.namelist():
                mini = "data:image/jpeg;base64," + base64.b64encode(z.read("miniatyr.jpg")).decode()
        try:
            self.aapne(ifc)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        self.sti = sti
        self._miniatyr = mini
        self._ui_tilstand = info.get("ui") or {}
        mangler = []
        for r in info.get("referanser") or []:
            p = r.get("sti")
            if p and not os.path.isabs(p):
                p = os.path.join(os.path.dirname(sti), p)
            if p and os.path.isfile(p):
                try:
                    self.legg_til_referanse(p)
                except Exception:
                    mangler.append(r.get("navn") or p)
            else:
                mangler.append(r.get("navn") or p or "?")
        self.endret = False
        return {"ui": self._ui_tilstand, "manglendeReferanser": mangler, "lagret": info.get("lagret"), "programversjon": info.get("programversjon")}

    def eksporter_ifc(self, sti, versjon="IFC4"):
        """Eksporterer modellen som IFC for andre program (rådgivere, byggesøknad, kontroll)."""
        if not sti.lower().endswith(".ifc"):
            sti += ".ifc"
        try:
            self.tildel_standardlag()
        except Exception:
            pass
        self.f.write(sti)
        return sti

    @staticmethod
    def miniatyr_av(sti):
        """Bildet i en prosjektfil, for «Siste prosjekter» (uten å åpne modellen)."""
        try:
            with zipfile.ZipFile(sti) as z:
                if "miniatyr.jpg" in z.namelist():
                    return "data:image/jpeg;base64," + base64.b64encode(z.read("miniatyr.jpg")).decode()
        except (OSError, zipfile.BadZipFile):
            pass
        return None
