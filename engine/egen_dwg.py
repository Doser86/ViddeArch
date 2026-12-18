# ViddeArch sin egen DWG-leser. Ingen fremmed kode – skrevet etter den åpne beskrivelsen av DWG-formatet
# (Open Design Specification for .dwg files). Leser geometrien i tegningen: linjer, buer, sirkler, polylinjer,
# ellipser, spline (kontroll-/tilpasningspunkter), 3D-flater, polyface- og polygonnett, SOLID og blokker (INSERT/MINSERT).
# Versjoner: R2000 (AC1015), R2004 (AC1018), R2010 (AC1024), R2013 (AC1027) og R2018 (AC1032).
# R2007 (AC1021) bruker en egen lagringsform og gir en forklarende melding.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import struct

VERSJONER = {"AC1015": 2000, "AC1018": 2004, "AC1021": 2007, "AC1024": 2010, "AC1027": 2013, "AC1032": 2018}


class DwgFeil(ValueError):
    pass


# ---------------------------------------------------------------- bitstrøm
class Bits:
    __slots__ = ("d", "p", "slutt")

    def __init__(self, data, start_bit=0, slutt_bit=None):
        self.d = data
        self.p = start_bit
        self.slutt = len(data) * 8 if slutt_bit is None else slutt_bit

    def B(self):
        if self.p >= len(self.d) * 8:
            raise DwgFeil("slutt på data")
        v = (self.d[self.p >> 3] >> (7 - (self.p & 7))) & 1
        self.p += 1
        return v

    def bits(self, n):
        v = 0
        for _ in range(n):
            v = (v << 1) | self.B()
        return v

    def RC(self):
        p = self.p
        i, o = p >> 3, p & 7
        if i >= len(self.d):
            raise DwgFeil("slutt på data")
        if o == 0:
            self.p += 8
            return self.d[i]
        nxt = self.d[i + 1] if i + 1 < len(self.d) else 0
        self.p += 8
        return ((self.d[i] << o) | (nxt >> (8 - o))) & 0xFF

    def bytes_(self, n):
        if (self.p & 7) == 0:
            i = self.p >> 3
            self.p += 8 * n
            return bytes(self.d[i:i + n])
        return bytes(self.RC() for _ in range(n))

    def RS(self):
        return struct.unpack("<h", self.bytes_(2))[0]

    def RSu(self):
        return struct.unpack("<H", self.bytes_(2))[0]

    def RL(self):
        return struct.unpack("<i", self.bytes_(4))[0]

    def RD(self):
        return struct.unpack("<d", self.bytes_(8))[0]

    def BB(self):
        return self.bits(2)

    def BS(self):
        k = self.BB()
        if k == 0:
            return self.RS()
        if k == 1:
            return self.RC()
        if k == 2:
            return 0
        return 256

    def BL(self):
        k = self.BB()
        if k == 0:
            return self.RL()
        if k == 1:
            return self.RC()
        return 0

    def BLL(self):
        n = self.bits(3)
        v = 0
        for i in range(n):
            v |= self.RC() << (8 * i)
        return v

    def BD(self):
        k = self.BB()
        if k == 0:
            return self.RD()
        if k == 1:
            return 1.0
        return 0.0

    def DD(self, std):
        k = self.BB()
        if k == 0:
            return std
        b = bytearray(struct.pack("<d", std))
        if k == 1:
            b[0:4] = self.bytes_(4)
        elif k == 2:
            b[4:6] = self.bytes_(2)
            b[0:4] = self.bytes_(4)
        else:
            return self.RD()
        return struct.unpack("<d", bytes(b))[0]

    def BT(self, ver):
        if ver >= 2000 and self.B():
            return 0.0
        return self.BD()

    def BE(self, ver):
        if ver >= 2000:
            if self.B():
                return (0.0, 0.0, 1.0)
        return (self.BD(), self.BD(), self.BD())

    def P2(self):
        return (self.RD(), self.RD())

    def P3(self):
        return (self.BD(), self.BD(), self.BD())

    def MC(self):
        v, sk = 0, 0
        while True:
            b = self.RC()
            if b & 0x80:
                v |= (b & 0x7F) << sk
                sk += 7
                continue
            neg = b & 0x40
            v |= (b & 0x3F) << sk
            return -v if neg else v

    def MS(self):
        v, sk = 0, 0
        while True:
            w = self.RSu()
            if w & 0x8000:
                v |= (w & 0x7FFF) << sk
                sk += 15
                continue
            v |= w << sk
            return v

    def UMC(self):
        v, sk = 0, 0
        while True:
            b = self.RC()
            v |= (b & 0x7F) << sk
            sk += 7
            if not (b & 0x80):
                return v

    def H(self, ref=0):
        kode = self.bits(4)
        n = self.bits(4)
        v = 0
        for _ in range(n):
            v = (v << 8) | self.RC()
        if kode in (2, 3, 4, 5):
            return v
        if kode == 6:
            return ref + 1
        if kode == 8:
            return ref - 1
        if kode == 0xA:
            return ref + v
        if kode == 0xC:
            return ref - v
        return v

    def CMC(self, ver):
        if ver < 2004:
            return self.BS()
        self.BS()
        self.BL()
        f = self.RC()
        if f & 1:
            self.TV8()
        if f & 2:
            self.TV8()
        return 0

    def TV8(self):
        n = self.BS()
        return self.bytes_(n).decode("cp1252", errors="replace").rstrip("\x00")


def _modulchar_bytes(data, i):
    """MC fra byte-justerte data (objektkartet). Returnerer (verdi, ny posisjon)."""
    v, sk = 0, 0
    while True:
        b = data[i]
        i += 1
        if b & 0x80:
            v |= (b & 0x7F) << sk
            sk += 7
            continue
        neg = b & 0x40
        v |= (b & 0x3F) << sk
        return (-v if neg else v), i


def _modulchar_u(data, i):
    v, sk = 0, 0
    while True:
        b = data[i]
        i += 1
        v |= (b & 0x7F) << sk
        sk += 7
        if not (b & 0x80):
            return v, i


# ---------------------------------------------------------------- R2004+: komprimering og sider
def _dekomprimer(src, maal):
    """DWG 2004-komprimeringen (en LZ77-variant)."""
    ut = bytearray()
    i = 0
    n = len(src)

    def byte():
        nonlocal i
        b = src[i]
        i += 1
        return b

    def litlengde(op):
        lav = op & 0x0F
        if lav == 0:
            b = byte()
            while b == 0:
                lav += 0xFF
                b = byte()
            lav += 0x0F + b
        return lav + 3

    def lang():
        v = 0
        b = byte()
        if b == 0:
            v = 0xFF
            b = byte()
            while b == 0:
                v += 0xFF
                b = byte()
        return v + b

    def tobyte():
        b1 = byte()
        b2 = byte()
        return (b1 >> 2) | (b2 << 6), b1 & 0x03

    op = byte()
    if (op & 0xF0) == 0:
        k = litlengde(op)
        ut += src[i:i + k]
        i += k
        op = byte()
    while i <= n:
        if op == 0x11:
            break
        if op == 0x10:
            cb = lang() + 9
            co, lit = tobyte()
            co += 0x3FFF
        elif 0x12 <= op <= 0x1F:
            cb = (op & 0x0F) + 2
            co, lit = tobyte()
            co += 0x3FFF
        elif op == 0x20:
            cb = lang() + 0x21
            co, lit = tobyte()
        elif 0x21 <= op <= 0x3F:
            cb = op - 0x1E
            co, lit = tobyte()
        elif op >= 0x40:
            cb = ((op & 0xF0) >> 4) - 1
            op2 = byte()
            co = (op2 << 2) | ((op & 0x0C) >> 2)
            lit = op & 0x03
        else:
            raise DwgFeil("ugyldig komprimering")
        start = len(ut) - co - 1
        if start < 0:
            raise DwgFeil("ugyldig komprimering")
        for j in range(cb):
            ut.append(ut[start + j])
        if lit == 0:
            if i >= n:
                break
            op = byte()
            if (op & 0xF0) == 0:
                k = litlengde(op)
                ut += src[i:i + k]
                i += k
                if i >= n:
                    break
                op = byte()
        else:
            ut += src[i:i + lit]
            i += lit
            if i >= n:
                break
            op = byte()
        if len(ut) >= maal:
            break
    return bytes(ut)


def _dekrypter_hode(data):
    ut = bytearray(0x6C)
    seed = 1
    for k in range(0x6C):
        seed = (seed * 0x343FD + 0x269EC3) & 0xFFFFFFFF
        ut[k] = data[0x80 + k] ^ ((seed >> 16) & 0xFF)
    return bytes(ut)


def _seksjoner_2004(data):
    """Leser sidekartet og seksjonskartet; gir {seksjonsnavn: dekomprimerte data}."""
    h = _dekrypter_hode(data)
    if not h.startswith(b"AcFssFcAJMB"):
        raise DwgFeil("ukjent filhode")
    sidekart_id = struct.unpack_from("<I", h, 0x50)[0]
    sidekart_adr = struct.unpack_from("<Q", h, 0x54)[0] + 0x100
    seksjonskart_id = struct.unpack_from("<I", h, 0x5C)[0]

    def systemside(adr):
        typ, dsize, csize, ctype, _ = struct.unpack_from("<IIIII", data, adr)
        rå = data[adr + 20:adr + 20 + csize]
        return _dekomprimer(rå, dsize) if ctype == 2 else rå

    sk = systemside(sidekart_adr)
    sider = {}
    adr = 0x100
    i = 0
    while i + 8 <= len(sk):
        nr, st = struct.unpack_from("<ii", sk, i)
        i += 8
        if nr < 0:
            i += 16  # hull: forelder, venstre, høyre, 0
        else:
            sider[nr] = adr
        adr += st
    if seksjonskart_id not in sider:
        raise DwgFeil("fant ikke seksjonskartet")
    sm = systemside(sider[seksjonskart_id])
    antall = struct.unpack_from("<I", sm, 0)[0]
    i = 20
    ut = {}
    for _ in range(antall):
        if i + 96 > len(sm):
            break
        st, sideantall, maks, _u, komp, sid, krypt = struct.unpack_from("<QIIIIII", sm, i)
        navn = sm[i + 32:i + 96].split(b"\x00")[0].decode("ascii", "replace")
        i += 96
        buf = bytearray(st if st < 0x40000000 else 0)
        for _s in range(sideantall):
            snr, dstr, start = struct.unpack_from("<IIQ", sm, i)
            i += 16
            a = sider.get(snr)
            if a is None or not buf:
                continue
            maske = 0x4164536B ^ a
            hode = bytes(b ^ ((maske >> (8 * (k % 4))) & 0xFF) for k, b in enumerate(data[a:a + 32]))
            _typ, _sn, csize, psize = struct.unpack_from("<IIII", hode, 0)
            rå = data[a + 32:a + 32 + csize]
            dek = _dekomprimer(rå, maks) if komp == 2 else rå
            dek = dek[:max(0, min(len(dek), len(buf) - start))]
            buf[start:start + len(dek)] = dek
        ut[navn] = bytes(buf)
    return ut


# ---------------------------------------------------------------- objektkartet
def _objektkart(data, start=0, slutt=None):
    """{håndtak: posisjon} fra AcDb:Handles (R2000: i fila, R2004+: i AcDbObjects)."""
    kart = {}
    i = start
    slutt = len(data) if slutt is None else slutt
    while i + 2 <= slutt:
        st = (data[i] << 8) | data[i + 1]
        if st <= 2:
            break
        j = i + 2
        sl = i + st
        h, pos = 0, 0
        while j < sl:
            dh, j = _modulchar_u(data, j)
            dp, j = _modulchar_bytes(data, j)
            h += dh
            pos += dp
            kart[h] = pos
        i = sl + 2
    return kart


# ---------------------------------------------------------------- objekter
FASTE = {1: "TEXT", 4: "BLOCK", 5: "ENDBLK", 6: "SEQEND", 7: "INSERT", 8: "MINSERT", 10: "VERTEX_2D", 11: "VERTEX_3D", 12: "VERTEX_MESH",
         13: "VERTEX_PFACE", 14: "VERTEX_PFACE_FACE", 15: "POLYLINE_2D", 16: "POLYLINE_3D", 17: "ARC", 18: "CIRCLE", 19: "LINE",
         27: "POINT", 28: "3DFACE", 29: "POLYLINE_PFACE", 30: "POLYLINE_MESH", 31: "SOLID", 32: "TRACE", 35: "ELLIPSE", 36: "SPLINE",
         37: "REGION", 38: "3DSOLID", 39: "BODY", 44: "MTEXT", 48: "BLOCK_CONTROL", 49: "BLOCK_HEADER", 77: "LWPOLYLINE"}
ENTITETER = {"TEXT", "BLOCK", "ENDBLK", "SEQEND", "INSERT", "MINSERT", "VERTEX_2D", "VERTEX_3D", "VERTEX_MESH", "VERTEX_PFACE",
             "VERTEX_PFACE_FACE", "POLYLINE_2D", "POLYLINE_3D", "ARC", "CIRCLE", "LINE", "POINT", "3DFACE", "POLYLINE_PFACE",
             "POLYLINE_MESH", "SOLID", "TRACE", "ELLIPSE", "SPLINE", "REGION", "3DSOLID", "BODY", "MTEXT", "LWPOLYLINE"}


class _Obj:
    __slots__ = ("type", "handle", "d", "hs", "eier", "ok", "s")


class DwgLeser:
    def __init__(self, sti):
        with open(sti, "rb") as fh:
            self.data = fh.read()
        sig = self.data[:6].decode("ascii", "replace")
        if sig not in VERSJONER:
            if sig.startswith("AC10"):
                raise DwgFeil("DWG-versjonen er for gammel (før AutoCAD 2000). Lagre fila som DWG 2000 eller nyere, eller som DXF.")
            raise DwgFeil("Fila er ikke en DWG-fil")
        self.ver = VERSJONER[sig]
        if self.ver == 2007:
            raise DwgFeil("DWG 2007-formatet (AutoCAD 2007–2009) støttes ikke ennå. Lagre fila som DWG 2010 eller nyere, eller som DXF.")
        self.vedlikehold = self.data[0x0B]
        if self.ver == 2000:
            self._les_2000()
        else:
            self._les_2004()

    # R2000: seksjonslokatorene i filhodet
    def _les_2000(self):
        d = self.data
        n = struct.unpack_from("<i", d, 0x15)[0]
        rec = {}
        for k in range(n):
            nr, pos, st = struct.unpack_from("<Bii", d, 0x19 + 9 * k)
            rec[nr] = (pos, st)
        pos, st = rec[2]
        self.kart = _objektkart(d, pos, pos + st)
        self.objdata = d

    def _les_2004(self):
        s = _seksjoner_2004(self.data)
        self.seksjoner = s
        if "AcDb:AcDbObjects" not in s or "AcDb:Handles" not in s:
            raise DwgFeil("fant ikke objektene i fila")
        self.objdata = s["AcDb:AcDbObjects"]
        self.kart = _objektkart(s["AcDb:Handles"])

    # ------------------------------------------------ ett objekt
    def objekt(self, h):
        pos = self.kart.get(h)
        if pos is None or pos >= len(self.objdata):
            return None
        d = self.objdata
        b = Bits(d, pos * 8)
        st = b.MS()
        start = b.p
        hsize = b.UMC() if self.ver >= 2010 else 0
        dstart = b.p
        bd = Bits(d, dstart)
        if self.ver >= 2010:
            k = bd.BB()
            typ = bd.RC() if k == 0 else (bd.RC() + 0x1F0) if k == 1 else bd.RS()
        else:
            typ = bd.BS()
        if self.ver >= 2010:
            slutt = dstart + st * 8 - hsize
            objslutt = dstart + st * 8
        else:
            slutt = start + bd.RL()
            objslutt = start + st * 8
        o = _Obj()
        o.type = FASTE.get(typ, typ)
        o.handle = bd.H()
        o.ok = True
        # EED
        while True:
            n = bd.BS()
            if n <= 0:
                break
            bd.H()
            bd.p += 8 * n
        o.d = bd
        o.hs = Bits(d, slutt, objslutt)
        o.eier = None
        o.s = None
        if self.ver >= 2007:
            # tekstene ligger i en egen strøm rett før håndtakene
            try:
                sb = Bits(d, slutt - 1)
                if sb.B():
                    p = slutt - 1 - 16
                    sb.p = p
                    n = sb.RSu()
                    if n & 0x8000:
                        p -= 16
                        sb.p = p
                        hi = sb.RSu()
                        n = (n & 0x7FFF) | (hi << 15)
                    o.s = Bits(d, p - n)
            except (DwgFeil, IndexError, struct.error):
                o.s = None
        return o

    def TV(self, o):
        if self.ver < 2007:
            return o.d.TV8()
        if o.s is None:
            return ""
        n = o.s.BS()
        return o.s.bytes_(2 * n).decode("utf-16-le", errors="replace").rstrip("\x00")

    def _felles_entitet(self, o):
        b, v = o.d, self.ver
        if b.B():  # forhåndsvisning
            n = b.BLL() if v >= 2010 else b.RL()
            b.p += 8 * n
        entmode = b.BB()
        nreak = b.BL()
        xdic_mangler = b.B() if v >= 2004 else 0
        if v >= 2013:
            b.B()
        if v <= 2000:
            nolinks = b.B()
        else:
            nolinks = 1
        if v >= 2004:
            c = b.BS()
            if c & 0x8000:
                b.BL()
            if c & 0x2000:
                b.BL()
        else:
            b.BS()
        b.BD()  # linjetypeskala
        ltf = b.BB()
        psf = b.BB()
        mf = 0
        if v >= 2007:
            mf = b.BB()
            b.RC()
        vs = (0, 0, 0)
        if v >= 2010:
            vs = (b.B(), b.B(), b.B())
        b.BS()  # synlighet
        b.RC()  # linjetykkelse
        # håndtak: eier (når entmode 0), reaktorer, xdic, lag, linjetype, forrige/neste, materiale, plottstil, visuell stil
        hs = o.hs
        try:
            if entmode == 0:
                o.eier = hs.H(o.handle)
            for _ in range(nreak):
                hs.H(o.handle)
            if not xdic_mangler:
                hs.H(o.handle)
            hs.H(o.handle)  # lag
            if ltf == 3:
                hs.H(o.handle)
            if v <= 2000 and not nolinks:
                hs.H(o.handle)
                hs.H(o.handle)
            if v >= 2007 and mf == 3:
                hs.H(o.handle)
            if psf == 3:
                hs.H(o.handle)
            for f_ in vs:
                if f_:
                    hs.H(o.handle)
        except DwgFeil:
            pass
        return entmode

    # ------------------------------------------------ geometri
    def entiteter(self):
        """Leser alle entiteter: gir (blokkhåndtak eller None for modellrom, entitet-ordbok)."""
        self.blokker = {}  # håndtak (BLOCK_HEADER) -> {navn, base}
        ut = []
        ventende = []  # polylinjer som venter på verteksene sine
        ukjente = {}
        for h in sorted(self.kart):
            try:
                o = self.objekt(h)
            except (DwgFeil, IndexError, struct.error):
                continue
            if o is None:
                continue
            t = o.type
            if t == "BLOCK_HEADER":
                try:
                    self._blokkhode(o)
                except (DwgFeil, IndexError, struct.error):
                    pass
                continue
            if t not in ENTITETER:
                continue
            try:
                em = self._felles_entitet(o)
                e = self._entitet(o)
            except (DwgFeil, IndexError, struct.error):
                continue
            if e is None:
                continue
            e["h"] = o.handle
            e["eier"] = o.eier if em == 0 else None
            e["ps"] = em == 1
            ut.append(e)
        # R2013+: solidene ligger i AcDs-seksjonen (SAB), i samme rekkefølge som håndtakene
        tomme = sorted((e for e in ut if e["t"] == "acis" and e.get("tom")), key=lambda e: e["h"])
        if tomme:
            blob = self._acds_sab()
            if len(blob) == len(tomme):
                for e, b in zip(tomme, blob):
                    e["sab"] = b
                    e["tom"] = False
        for e in ut:
            if e["t"] == "acis" and e.get("tom"):
                ukjente["3DSOLID"] = ukjente.get("3DSOLID", 0) + 1
        ut = [e for e in ut if not (e["t"] == "acis" and e.get("tom"))]
        self.ukjente = ukjente
        return self._sett_sammen(ut)

    def _acds_sab(self):
        d = getattr(self, "seksjoner", {}).get("AcDb:AcDsPrototype_1b") or b""
        ut = []
        i = 0
        while True:
            j = min([k for k in (d.find(b"ASM BinaryFile", i), d.find(b"ACIS BinaryFile", i)) if k >= 0], default=-1)
            if j < 4:
                break
            n = struct.unpack_from("<I", d, j - 4)[0]
            ut.append(d[j:j + n] if 0 < n <= len(d) - j else d[j:])
            i = j + 10
        return ut

    def _blokkhode(self, o):
        b, v = o.d, self.ver
        nreak = b.BL()
        if v >= 2004:
            b.B()
        if v >= 2013:
            b.B()
        navn = self.TV(o)
        b.B()
        b.BS()
        b.B()
        anonym = b.B()
        b.B()
        xref = b.B()
        b.B()
        if v >= 2000:
            b.B()
        if v >= 2004:
            b.BL()
        base = b.P3()
        self.blokker[o.handle] = {"navn": navn, "base": base, "anonym": bool(anonym), "xref": bool(xref)}

    def _entitet(self, o):
        b, v, t = o.d, self.ver, o.type
        if t == "LINE":
            zf = b.B()
            x0 = b.RD()
            x1 = b.DD(x0)
            y0 = b.RD()
            y1 = b.DD(y0)
            z0 = z1 = 0.0
            if not zf:
                z0 = b.RD()
                z1 = b.DD(z0)
            tk = b.BT(v)
            ex = b.BE(v)
            return {"t": "linje", "p": [(x0, y0, z0), (x1, y1, z1)], "tykk": tk, "ext": ex}
        if t == "CIRCLE":
            c = b.P3()
            r = b.BD()
            tk = b.BT(v)
            ex = b.BE(v)
            return {"t": "bue", "c": c, "r": r, "a0": 0.0, "a1": 2 * math.pi, "tykk": tk, "ext": ex}
        if t == "ARC":
            c = b.P3()
            r = b.BD()
            tk = b.BT(v)
            ex = b.BE(v)
            a0 = b.BD()
            a1 = b.BD()
            return {"t": "bue", "c": c, "r": r, "a0": a0, "a1": a1, "tykk": tk, "ext": ex}
        if t == "LWPOLYLINE":
            fl = b.BS()
            if fl & 4:
                b.BD()
            el = b.BD() if fl & 8 else 0.0
            tk = b.BD() if fl & 2 else 0.0
            ex = b.P3() if fl & 1 else (0.0, 0.0, 1.0)
            n = b.BL()
            nb = b.BL() if fl & 16 else 0
            nid = b.BL() if (v >= 2010 and fl & 1024) else 0
            nw = b.BL() if fl & 32 else 0
            pts = []
            if n > 200000:
                return None
            for k in range(n):
                if k == 0:
                    pts.append(b.P2())
                else:
                    px, py = pts[-1]
                    x = b.DD(px)
                    y = b.DD(py)
                    pts.append((x, y))
            bul = [b.BD() for _ in range(nb)]
            for _ in range(nid):
                b.BL()
            for _ in range(nw):
                b.BD()
                b.BD()
            return {"t": "pl2", "p": pts, "bulge": bul, "lukket": bool(fl & 512), "z": el, "tykk": tk, "ext": ex}
        if t == "POLYLINE_2D":
            fl = b.BS()
            b.BS()
            b.BD()
            b.BD()
            tk = b.BT(v)
            el = b.BD()
            ex = b.BE(v)
            return {"t": "poly", "art": "2d", "lukket": bool(fl & 1), "z": el, "tykk": tk, "ext": ex, "v": []}
        if t == "POLYLINE_3D":
            b.RC()
            fl = b.RC()
            return {"t": "poly", "art": "3d", "lukket": bool(fl & 1), "v": []}
        if t == "POLYLINE_PFACE":
            nv = b.BS()
            nf = b.BS()
            return {"t": "poly", "art": "pface", "nv": nv, "nf": nf, "v": [], "f": []}
        if t == "POLYLINE_MESH":
            fl = b.BS()
            b.BS()
            m = b.BS()
            n = b.BS()
            b.BS()
            b.BS()
            return {"t": "poly", "art": "mesh", "m": m, "n": n, "lukketM": bool(fl & 1), "lukketN": bool(fl & 32), "v": []}
        if t == "VERTEX_2D":
            fl = b.RC()
            p = b.P3()
            sw = b.BD()
            if sw >= 0:
                b.BD()
            bul = b.BD()
            return {"t": "vertex", "p": p, "bulge": bul, "fl": fl}
        if t in ("VERTEX_3D", "VERTEX_MESH", "VERTEX_PFACE"):
            fl = b.RC()
            return {"t": "vertex", "p": b.P3(), "fl": fl}
        if t == "VERTEX_PFACE_FACE":
            return {"t": "pfflate", "i": [b.BS(), b.BS(), b.BS(), b.BS()]}
        if t == "SEQEND":
            return {"t": "seqend"}
        if t == "3DFACE":
            ingen_fl = b.B()
            z0 = b.B()
            x = b.RD()
            y = b.RD()
            z = 0.0 if z0 else b.RD()
            p1 = (x, y, z)
            p2 = (b.DD(p1[0]), b.DD(p1[1]), b.DD(p1[2]))
            p3 = (b.DD(p2[0]), b.DD(p2[1]), b.DD(p2[2]))
            p4 = (b.DD(p3[0]), b.DD(p3[1]), b.DD(p3[2]))
            if not ingen_fl:
                b.BS()
            return {"t": "flate", "p": [p1, p2, p3, p4]}
        if t in ("SOLID", "TRACE"):
            tk = b.BT(v)
            el = b.BD()
            pts = [b.P2() for _ in range(4)]
            ex = b.BE(v)
            # SOLID-hjørnene er i rekkefølgen 1-2-4-3
            pts = [pts[0], pts[1], pts[3], pts[2]]
            return {"t": "solid", "p": [(x, y, el) for x, y in pts], "tykk": tk, "ext": ex}
        if t == "ELLIPSE":
            c = b.P3()
            maj = b.P3()
            ex = b.P3()
            rat = b.BD()
            a0 = b.BD()
            a1 = b.BD()
            return {"t": "ellipse", "c": c, "maj": maj, "ext": ex, "k": rat, "a0": a0, "a1": a1}
        if t == "SPLINE":
            sc = b.BL()
            if v >= 2013:
                fl = b.BL()
                b.BL()
                if fl & 1:
                    sc = 2
                elif fl & 4:
                    sc = 1
            b.BL()  # grad
            pts = []
            if sc == 2:
                b.BD()
                b.P3()
                b.P3()
                n = b.BL()
                if n > 100000:
                    return None
                pts = [b.P3() for _ in range(n)]
            elif sc == 1:
                b.B()
                b.B()
                b.B()
                b.BD()
                b.BD()
                nk = b.BL()
                nc = b.BL()
                vekt = b.B()
                if nk > 100000 or nc > 100000:
                    return None
                for _ in range(nk):
                    b.BD()
                for _ in range(nc):
                    pts.append(b.P3())
                    if vekt:
                        b.BD()
            return {"t": "linje", "p": pts, "tykk": 0.0, "ext": (0.0, 0.0, 1.0)} if len(pts) >= 2 else None
        if t in ("3DSOLID", "REGION", "BODY"):
            tom = b.B()
            if tom:
                return {"t": "acis", "tom": True}
            b.B()
            fv = b.BS()
            if fv == 1:
                blokker = []
                while True:
                    n = b.BL()
                    if n <= 0 or n > 50_000_000:
                        break
                    blokker.append(b.bytes_(n))
                return {"t": "acis", "sat": blokker}
            n = max(0, (o.hs.p - b.p) // 8)
            return {"t": "acis", "sab": b.bytes_(n)}
        if t in ("INSERT", "MINSERT"):
            p = b.P3()
            if v >= 2000:
                k = b.BB()
                if k == 3:
                    s = (1.0, 1.0, 1.0)
                elif k == 1:
                    s = (1.0, b.DD(1.0), b.DD(1.0))
                elif k == 2:
                    x = b.RD()
                    s = (x, x, x)
                else:
                    x = b.RD()
                    s = (x, b.DD(x), b.DD(x))
            else:
                s = b.P3()
            rot = b.BD()
            ex = b.P3()
            harattr = b.B()
            if v >= 2004 and harattr:
                b.BL()
            kol = rad = 1
            dk = dr = 0.0
            if t == "MINSERT":
                kol, rad = b.BS(), b.BS()
                dk, dr = b.BD(), b.BD()
            try:
                bh = o.hs.H(o.handle)
            except DwgFeil:
                return None
            return {"t": "insert", "blokk": bh, "p": p, "s": s, "rot": rot, "ext": ex, "kol": max(1, kol), "rad": max(1, rad), "dk": dk, "dr": dr}
        return None

    def _sett_sammen(self, ents):
        """Samler polylinjer med verteksene sine (verteksene eies av polylinjen)."""
        polys = {e["h"]: e for e in ents if e["t"] == "poly"}
        ut = []
        for e in ents:
            t = e["t"]
            if t in ("vertex", "pfflate"):
                pl = polys.get(e["eier"])
                if pl is None:
                    continue
                if t == "vertex":
                    pl["v"].append(e)
                else:
                    pl.setdefault("f", []).append(e["i"])
                continue
            if t == "seqend":
                continue
            ut.append(e)
        return ut


def les_dwg(sti):
    """Gir (versjon, blokker {håndtak: {navn, base}}, entiteter [...], ukjente {type: antall})."""
    r = DwgLeser(sti)
    ents = r.entiteter()
    return r.ver, r.blokker, ents, r.ukjente
