"""Acha e corrige caixas com vértices fora da imagem (aviso "Out-of-bounds OBBs" do X-AnyLabeling).

A correção mantém o ângulo: os lados que saem da imagem são puxados para dentro, e a caixa
resultante é a de maior área, com a mesma orientação, que cabe na imagem e na caixa original.
Caixa sem parte dentro da imagem é removida.

Executar: python -m scripts.utils.fora_dos_limites data/processed/F15-SO
          python -m scripts.utils.fora_dos_limites data/processed/F15-SO --corrigir
"""
import argparse
import json
from pathlib import Path

import numpy as np


def excesso(pts, w, h) -> float:
    pts = np.asarray(pts, float)
    return max(-pts.min(), pts[:, 0].max() - w, pts[:, 1].max() - h)


def _intervalo(c, u, v, t, w, h):
    """Intervalo de s em que c + s·u + t·v fica dentro de [0, w] × [0, h] (t é vetor)."""
    lo, hi = np.full_like(t, -np.inf), np.full_like(t, np.inf)
    for k, lim in ((0, w), (1, h)):
        base = c[k] + t * v[k]
        if abs(u[k]) < 1e-12:
            fora = (base < 0) | (base > lim)
            lo, hi = np.where(fora, np.inf, lo), np.where(fora, -np.inf, hi)
            continue
        a, b = -base / u[k], (lim - base) / u[k]
        lo, hi = np.maximum(lo, np.minimum(a, b)), np.minimum(hi, np.maximum(a, b))
    return lo, hi


def encaixar(pts, w, h, passos=300):
    """Maior retângulo com a mesma orientação dentro da caixa e da imagem; None se não houver."""
    pts = np.asarray(pts, float)
    c = pts.mean(0)
    u = (pts[1] - pts[0]) / np.linalg.norm(pts[1] - pts[0])
    v = np.array([-u[1], u[0]])
    if np.dot(pts[3] - pts[0], v) < 0:
        v = -v
    s, t = (pts - c) @ u, (pts - c) @ v
    S0, S1, T0, T1 = s.min(), s.max(), t.min(), t.max()

    def melhor(t0s, t1s):
        t0, t1 = np.meshgrid(t0s, t1s, indexing="ij")
        lo0, hi0 = _intervalo(c, u, v, t0.ravel(), w, h)
        lo1, hi1 = _intervalo(c, u, v, t1.ravel(), w, h)
        s0, s1 = np.maximum.reduce([lo0, lo1, np.full_like(lo0, S0)]), np.minimum.reduce([hi0, hi1, np.full_like(hi0, S1)])
        area = np.where((s1 > s0) & (t1.ravel() > t0.ravel()), (s1 - s0) * (t1.ravel() - t0.ravel()), -1)
        i = area.argmax()
        return area[i], s0[i], s1[i], t0.ravel()[i], t1.ravel()[i]

    grade = np.linspace(T0, T1, passos)
    area, s0, s1, t0, t1 = melhor(grade, grade)
    if area <= 0:
        return None
    d = grade[1] - grade[0]
    area, s0, s1, t0, t1 = melhor(np.clip(np.linspace(t0 - d, t0 + d, 41), T0, T1), np.clip(np.linspace(t1 - d, t1 + d, 41), T0, T1))
    novo = np.array([c + a * u + b * v for a, b in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))])
    return np.clip(novo, 0, [w, h])


def verificar(pasta: Path, tol: float, corrigir: bool):
    for js in sorted(pasta.rglob("*.json")):
        d = json.loads(js.read_text())
        if "shapes" not in d:
            continue
        w, h = d["imageWidth"], d["imageHeight"]
        ruins, formas = [], []
        for i, s in enumerate(d["shapes"]):
            e = excesso(s["points"], w, h)
            if e <= tol:
                formas.append(s)
                continue
            novo = encaixar(s["points"], w, h) if len(s["points"]) == 4 else None
            if novo is None:
                ruins.append((i, s["label"], e, "removida"))
                continue
            ruins.append((i, s["label"], e, "encaixada"))
            formas.append(s | {"points": novo.tolist()})
        if ruins:
            if corrigir:
                js.write_text(json.dumps(d | {"shapes": formas}, indent=2, ensure_ascii=False))
            yield js, ruins


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pastas", nargs="+", type=Path)
    parser.add_argument("--tol", type=float, default=0.0, help="px tolerados além da borda")
    parser.add_argument("--corrigir", action="store_true", help="grava a correção nos JSON")
    args = parser.parse_args()
    total = 0
    for pasta in args.pastas:
        achados = list(verificar(pasta, args.tol, args.corrigir))
        print(f"{pasta}: {len(achados)} tiles")
        for js, ruins in achados:
            caixas = ", ".join(f"#{i} {r} ({e:.1f} px, {acao})" for i, r, e, acao in ruins)
            print(f"  {js.relative_to(pasta).with_suffix('')}: {caixas}")
        total += len(achados)
    print(f"total: {total} tiles" + (" corrigidos" if args.corrigir else ""))


if __name__ == "__main__":
    main()
