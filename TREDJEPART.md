# Tredjepartskode i ViddeArch

ViddeArch bygges **bare** fra vår egen kopi av kildene (utgivelsen `kilder-N` i dette repoet, laget av arbeidsflyten «Kopier kilder»).
Ingenting hentes fra PyPI, npm eller andres servere når programmet bygges. Kildekoden og lisenstekstene ligger i kopien og i programmet (`resources/lisenser`).

Lisensen til hver kopiert del følger med kopien. Det betyr dette for oss:

| Del | Lisens | Hva vi kan | Plan |
|---|---|---|---|
| Egen DXF-skriver og -leser (`engine/egen_dxf.py`) | Vår egen | Alt | – |
| Egen Excel-skriver (`engine/egen_xlsx.py`) | Vår egen | Alt | – |
| three.js, three-mesh-bvh, three-gpu-pathtracer | MIT | Endre og lukke fritt, behold copyright-linjen | Beholdes |
| React, Vite, TypeScript, pdf.js | MIT / Apache-2.0 | Endre og lukke fritt | Beholdes |
| Electron (Chromium, Node) | MIT og flere | Endre og lukke fritt | Beholdes |
| numpy, shapely | BSD | Endre og lukke fritt | shapely erstattes av egen polygonkode |
| GEOS (inne i shapely) | LGPL-2.1 | Bruke i lukket program; endringer i GEOS må deles | Erstattes av egen polygonkode |
| IfcOpenShell, ifctester, ifcdiff, bcf-client | LGPL-3.0 | Bruke i lukket program; endringer i selve biblioteket må deles | Erstattes av egen IFC-motor over tid |
| Inter (skrift) | OFL-1.1 | Bruke og legge ved fritt | Beholdes |

Fjernet: **LibreDWG** (GPL-3). GPL ville gjort hele ViddeArch GPL. DWG kommer tilbake med vår egen DWG-skriver.
Fjernet: **ezdxf** og **openpyxl** – erstattet av vår egen kode.
