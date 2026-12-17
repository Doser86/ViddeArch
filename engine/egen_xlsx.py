# ViddeArch sin egen Excel-skriver (.xlsx, Office Open XML). Ingen fremmed kode.
import zipfile
from xml.sax.saxutils import escape


def _kol(i):
    """0 → A, 25 → Z, 26 → AA."""
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _ren(s):
    return escape("".join(c for c in str(s) if c in "\t\n\r" or ord(c) >= 32))


def _ark_xml(a):
    kolonner, rader = a["kolonner"], a["rader"]
    tall = set(a.get("tall") or [])
    alle = [kolonner] + [[("" if v is None else v) for v in r] for r in rader]
    ncol = max([len(r) for r in alle] + [1])
    bredder = []
    for i in range(ncol):
        lengst = max([len(str(r[i])) for r in alle if i < len(r)] + [1])
        bredder.append(min(60, max(8, lengst + 2)))
    x = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
         '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">',
         f'<dimension ref="A1:{_kol(ncol - 1)}{len(alle)}"/>',
         '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>',
         '<cols>' + "".join(f'<col min="{i + 1}" max="{i + 1}" width="{w}" customWidth="1"/>' for i, w in enumerate(bredder)) + '</cols>',
         '<sheetData>']
    for ri, r in enumerate(alle, 1):
        celler = []
        for ci, v in enumerate(r):
            ref = f"{_kol(ci)}{ri}"
            if ri == 1:
                celler.append(f'<c r="{ref}" t="inlineStr" s="1"><is><t xml:space="preserve">{_ren(v)}</t></is></c>')
            elif isinstance(v, bool):
                celler.append(f'<c r="{ref}" t="b"><v>{int(v)}</v></c>')
            elif isinstance(v, (int, float)):
                stil = ' s="2"' if ci in tall else ""
                celler.append(f'<c r="{ref}"{stil}><v>{v!r}</v></c>')
            elif v == "":
                continue
            else:
                celler.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{_ren(v)}</t></is></c>')
        x.append(f'<row r="{ri}">' + "".join(celler) + "</row>")
    x.append("</sheetData>")
    x.append(f'<autoFilter ref="A1:{_kol(ncol - 1)}{len(alle)}"/>')
    x.append("</worksheet>")
    return "".join(x), ncol, len(alle)


def skriv_xlsx(sti, ark):
    """ark: [{navn, kolonner: [..], rader: [[..]], tall: [kolonneindekser med tall]}]"""
    navn_brukt = set()
    navn = []
    for a in ark:
        n = "".join(c for c in str(a["navn"]) if c not in '[]:*?/\\')[:31] or "Ark"
        base, k = n, 2
        while n.lower() in navn_brukt:
            n = f"{base[:28]} {k}"
            k += 1
        navn_brukt.add(n.lower())
        navn.append(n)
    with zipfile.ZipFile(sti, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                   + "".join(f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(len(ark)))
                   + '</Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        filtre = []
        for i, a in enumerate(ark):
            xml, ncol, nrad = _ark_xml(a)
            z.writestr(f"xl/worksheets/sheet{i + 1}.xml", xml)
            filtre.append(f'<definedName name="_xlnm._FilterDatabase" localSheetId="{i}" hidden="1">\'{escape(navn[i])}\'!$A$1:${_kol(ncol - 1)}${nrad}</definedName>')
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                   + "".join(f'<sheet name="{escape(n)}" sheetId="{i + 1}" r:id="rId{i + 1}"/>' for i, n in enumerate(navn))
                   + "</sheets><definedNames>" + "".join(filtre) + "</definedNames></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + "".join(f'<Relationship Id="rId{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i + 1}.xml"/>' for i in range(len(ark)))
                   + f'<Relationship Id="rId{len(ark) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                   '<numFmts count="1"><numFmt numFmtId="164" formatCode="#,##0.00"/></numFmts>'
                   '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts>'
                   '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
                   '<fill><patternFill patternType="solid"><fgColor rgb="FF4F46E5"/><bgColor indexed="64"/></patternFill></fill></fills>'
                   '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
                   '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
                   '<cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
                   '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment vertical="center"/></xf>'
                   '<xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>'
                   '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
    return sti
