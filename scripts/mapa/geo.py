"""Funções de geometria usadas pelo mapa: simplificação (Douglas-Peucker) e ponto-em-polígono."""
import numpy as np


def simplificar(anel, tol):
    """Douglas-Peucker num anel [(x, y), ...]; tol em graus. Mantém o anel fechado."""
    a = np.asarray(anel, dtype=float)
    n = len(a)
    if n <= 4:
        return a
    manter = np.zeros(n, dtype=bool)
    manter[0] = manter[-1] = True
    pilha = [(0, n - 1)]
    tol2 = tol * tol
    while pilha:
        i, j = pilha.pop()
        if j <= i + 1:
            continue
        p, q = a[i], a[j]
        seg = a[i + 1:j]
        d = q - p
        L2 = d @ d
        if L2 == 0:
            dist2 = ((seg - p) ** 2).sum(1)
        else:
            t = np.clip(((seg - p) @ d) / L2, 0, 1)
            dist2 = ((seg - (p + t[:, None] * d)) ** 2).sum(1)
        k = int(dist2.argmax())
        if dist2[k] > tol2:
            m = i + 1 + k
            manter[m] = True
            pilha += [(i, m), (m, j)]
    return a[manter]


def area_bbox(anel):
    a = np.asarray(anel)
    return float((a[:, 0].max() - a[:, 0].min()) * (a[:, 1].max() - a[:, 1].min()))


def dentro(px, py, aneis, bloco=4_000_000):
    """Regra par-ímpar sobre todos os anéis da feição (furos incluídos). px, py: arrays numpy."""
    res = np.zeros(px.shape, dtype=bool)
    if not len(px):
        return res
    for anel in aneis:
        a = np.asarray(anel, dtype=float)
        x1, y1, x2, y2 = a[:-1, 0], a[:-1, 1], a[1:, 0], a[1:, 1]
        dy = np.where(y2 == y1, 1e-300, y2 - y1)
        passo = max(1, bloco // max(len(x1), 1))
        for s in range(0, len(px), passo):
            X = px[s:s + passo, None]; Y = py[s:s + passo, None]
            cruza = (y1 > Y) != (y2 > Y)
            xi = x1 + (Y - y1) * (x2 - x1) / dy
            res[s:s + passo] ^= (np.count_nonzero(cruza & (X < xi), axis=1) % 2).astype(bool)
    return res
