"""Leitor mínimo de shapefile (polígonos e pontos) e DBF, só com a biblioteca padrão."""
import struct


def ler_dbf(caminho, encoding="utf-8"):
    with open(caminho, "rb") as f:
        cab = f.read(32)
        n, hlen, rlen = struct.unpack("<IHH", cab[4:12])
        campos = []
        while True:
            d = f.read(32)
            if d[0] == 0x0D:
                break
            nome = d[:11].split(b"\0")[0].decode("latin-1")
            campos.append((nome, chr(d[11]), d[16]))
        f.seek(hlen)
        regs = []
        for _ in range(n):
            r = f.read(rlen)
            if not r:
                break
            pos, reg = 1, {}
            for nome, tipo, tam in campos:
                v = r[pos:pos + tam]; pos += tam
                try:
                    s = v.decode(encoding).strip()
                except UnicodeDecodeError:
                    s = v.decode("latin-1").strip()
                reg[nome] = s.replace("\x00", "").strip()
            regs.append(reg)
    return [c[0] for c in campos], regs


def ler_shp(caminho):
    """Gera (tipo, partes) por registro; partes = lista de anéis [(x, y), ...]."""
    with open(caminho, "rb") as f:
        f.seek(100)
        while True:
            h = f.read(8)
            if len(h) < 8:
                break
            _, clen = struct.unpack(">ii", h)
            c = f.read(clen * 2)
            t = struct.unpack("<i", c[:4])[0]
            if t == 0:
                yield 0, []
            elif t in (1, 11, 21):
                yield 1, [[struct.unpack("<2d", c[4:20])]]
            elif t in (5, 15, 25, 3, 13, 23):
                np_, npt = struct.unpack("<2i", c[36:44])
                partes = list(struct.unpack(f"<{np_}i", c[44:44 + 4 * np_])) + [npt]
                o = 44 + 4 * np_
                pts = struct.unpack(f"<{2 * npt}d", c[o:o + 16 * npt])
                xy = list(zip(pts[0::2], pts[1::2]))
                yield 5, [xy[partes[k]:partes[k + 1]] for k in range(np_)]
            else:
                raise ValueError(f"tipo de geometria {t} não suportado")
