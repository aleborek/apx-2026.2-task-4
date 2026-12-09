"""Monta o dataset de sinalização (train/val/test) a partir das folhas revisadas de `tiles_mask_filter/`.

Origem: `<origem>/<folha>/x.tif + x.json` (tiles anotados) e `<origem>/no/<folha>/x.tif` (negativos).
Por padrão entram as folhas marcadas na seção "Revisão" do `<origem>/README.md`.

Regras:
  1. Os tiles (500 px, passo 372 px) se sobrepõem em 128 px, então o sorteio é feito por blocos
     espaciais de `--bloco`×`--bloco` tiles: o bloco inteiro vai para um split.
  2. Os blocos são sorteados `--iters` vezes por semente (`--seeds`), e fica a divisão mais perto
     de `--val`/`--test` em cada classe, nos tiles positivos e no total de tiles (ftp-1 e positivos
     pesam mais). Entre as sementes, desempata quem perde menos ftp-1 na regra 3.
  3. Um tile é descartado se a faixa que ele divide com um vizinho de split de maior prioridade
     (test > val > train) tiver alguma caixa, dele ou do vizinho.
  4. Caixas com vértices fora da imagem são encaixadas mantendo o ângulo (fora_dos_limites.py),
     só na cópia do dataset.

Saída: images|labels/{train,val,test}/{positive,negative}, data.yaml, classes.txt e split.json.

Executar: python -m scripts.transformacao.montar_dataset --origem .../tiles_mask_filter --saida dataset_sinalizacao
"""
import argparse
import json
import re
import shutil
from collections import Counter
from pathlib import Path

import numpy as np
from shapely.affinity import translate
from shapely.geometry import Polygon, box

from scripts.utils.dataset import caminho_label, escrever_label
from scripts.utils.fora_dos_limites import verificar

CLASSES = ["ftp-1", "mac", "mae", "mcc", "pare"]
SPLITS = ["train", "val", "test"]
PRIORIDADE = {s: i for i, s in enumerate(SPLITS)}
TILE, PASSO = 500, 372


def folhas_revisadas(origem: Path) -> list[str]:
    texto = (origem / "README.md").read_text()
    secao = re.split(r"^# ", texto, flags=re.M)
    revisao = next(s for s in secao if s.startswith("Revisão"))
    return re.findall(r"- \[x\] (\S+)", revisao)


def pasta_negativos(origem: Path, folha: str) -> Path | None:
    for nome in (folha, folha.replace("-", "_")):
        if (origem / "no" / nome).is_dir():
            return origem / "no" / nome
    return None


def coletar(origem: Path, folhas: list[str]) -> list[dict]:
    tiles = []
    for folha in folhas:
        positivos = set()
        for js in sorted((origem / folha).glob("*.json")):
            formas = [s for s in json.loads(js.read_text())["shapes"] if len(s["points"]) == 4]
            positivos.add(js.stem)
            tiles.append(dict(nome=js.stem, folha=folha, src=js.with_suffix(""), pos=True,
                              lab=Counter(s["label"] for s in formas), polys=[Polygon(s["points"]) for s in formas]))
        neg = pasta_negativos(origem, folha)
        if neg is None:
            print(f"aviso: {folha} sem pasta de negativos")
            continue
        for tif in sorted(neg.glob("*.tif")):
            if tif.stem in positivos:
                print(f"aviso: {tif.stem} está anotado e também em no/; fica a versão anotada")
                continue
            tiles.append(dict(nome=tif.stem, folha=folha, src=tif.with_suffix(""), pos=False, lab=Counter(), polys=[]))
    for t in tiles:
        lin, col = map(int, t["nome"].split("_")[-2:])  # o nome guarda (linha, coluna) em px
        t["lin"], t["col"] = lin // PASSO, col // PASSO
    return tiles


def sortear(tiles, bloco, seed, iters, alvo):
    for t in tiles:
        t["bloco"] = (t["folha"], t["lin"] // bloco, t["col"] // bloco)
    blocos = sorted({t["bloco"] for t in tiles})
    por_bloco = {k: Counter() for k in blocos}
    for t in tiles:
        por_bloco[t["bloco"]].update(t["lab"] | Counter(_tiles=1, _pos=int(t["pos"])))
    total = sum(por_bloco.values(), Counter())
    rng, melhor = np.random.default_rng(seed), None
    for _ in range(iters):
        x = rng.random(len(blocos))
        atr = {k: "val" if v < alvo["val"] else "test" if v < alvo["val"] + alvo["test"] else "train"
               for k, v in zip(blocos, x)}
        soma = {s: Counter() for s in SPLITS}
        for k, s in atr.items():
            soma[s].update(por_bloco[k])
        custo = sum((soma[s][c] / max(total[c], 1) - alvo[s]) ** 2 * (1 if c in ("ftp-1", "_pos") else 0.5)
                    for s in ("val", "test") for c in CLASSES + ["_pos"])
        custo += sum(0.5 * (soma[s]["_tiles"] / total["_tiles"] - alvo[s]) ** 2 for s in ("val", "test"))
        if melhor is None or custo < melhor[0]:
            melhor = (custo, atr)
    return melhor


def conflitos(tiles, atr):
    """Para cada tile, os vizinhos de maior prioridade com caixa na faixa compartilhada."""
    pos = {(t["folha"], t["lin"], t["col"]): t for t in tiles}
    saida = {}
    for t in tiles:
        s, motivos = atr[t["bloco"]], []
        for dl in (-1, 0, 1):
            for dc in (-1, 0, 1):
                v = pos.get((t["folha"], t["lin"] + dl, t["col"] + dc))
                if not (dl or dc) or v is None or PRIORIDADE[atr[v["bloco"]]] <= PRIORIDADE[s]:
                    continue
                faixa = box(0, 0, TILE, TILE).intersection(
                    box(dc * PASSO, dl * PASSO, dc * PASSO + TILE, dl * PASSO + TILE))
                proprias = any(p.intersects(faixa) for p in t["polys"])
                do_vizinho = any(translate(p, dc * PASSO, dl * PASSO).intersects(faixa) for p in v["polys"])
                if proprias or do_vizinho:
                    motivos.append({"vizinho": v["nome"], "split_vizinho": atr[v["bloco"]],
                                    "caixas_na_sobreposicao": "ambos" if proprias and do_vizinho
                                    else "proprias" if proprias else "do_vizinho"})
        saida[t["nome"]] = motivos
    return saida


def gravar(tiles, atr, motivos, saida: Path, meta: dict):
    shutil.rmtree(saida, ignore_errors=True)
    registro, contagem = {}, {s: Counter() for s in SPLITS + ["descartado"]}
    for t in tiles:
        s, m = atr[t["bloco"]], motivos[t["nome"]]
        registro[t["nome"]] = {"split": s, "bloco": list(t["bloco"][1:]), "positivo": t["pos"], "descartado": bool(m)}
        if m:
            registro[t["nome"]]["motivo"] = m
        contagem["descartado" if m else s].update(t["lab"] | Counter(tiles=1, positivos=int(t["pos"])))
        if m:
            continue
        destino = saida / "images" / s / ("positive" if t["pos"] else "negative") / (t["nome"] + ".tif")
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(t["src"].with_suffix(".tif"), destino)
        if t["pos"]:
            d = json.loads(t["src"].with_suffix(".json").read_text())
            d["shapes"] = [f for f in d["shapes"] if len(f["points"]) == 4]
            d["imagePath"] = destino.name
            destino.with_suffix(".json").write_text(json.dumps(d, indent=2, ensure_ascii=False))
    corrigidos = list(verificar(saida / "images", 0.0, True))
    for tif in sorted((saida / "images").rglob("*.tif")):
        js = tif.with_suffix(".json")
        cls, pts = np.zeros(0, int), np.zeros((0, 4, 2))
        if js.exists():
            d = json.loads(js.read_text())
            cls = np.array([CLASSES.index(f["label"]) for f in d["shapes"]], int)
            pts = np.array([f["points"] for f in d["shapes"]], float).reshape(-1, 4, 2) / [d["imageWidth"], d["imageHeight"]]
        escrever_label(caminho_label(tif), cls, pts)
    (saida / "data.yaml").write_text("train: images/train\nval: images/val\ntest: images/test\nnames:\n"
                                     + "".join(f"  {i}: {c}\n" for i, c in enumerate(CLASSES)))
    (saida / "classes.txt").write_text("\n".join(CLASSES) + "\n")
    meta["caixas_encaixadas"] = sum(len(r) for _, r in corrigidos)
    meta["resumo"] = {s: dict(c) for s, c in contagem.items()}
    (saida / "split.json").write_text(json.dumps(meta | {"tiles": registro}, indent=1, ensure_ascii=False))
    return contagem, meta["caixas_encaixadas"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--origem", type=Path, required=True, help="pasta tiles_mask_filter")
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--folhas", nargs="+", help="padrão: as marcadas em Revisão no README.md")
    parser.add_argument("--bloco", type=int, default=8)
    parser.add_argument("--val", type=float, default=0.15)
    parser.add_argument("--test", type=float, default=0.15)
    parser.add_argument("--seeds", type=int, default=6)
    parser.add_argument("--iters", type=int, default=15000)
    args = parser.parse_args()

    folhas = args.folhas or folhas_revisadas(args.origem)
    print("folhas:", folhas)
    tiles = coletar(args.origem, folhas)
    alvo = {"val": args.val, "test": args.test, "train": 1 - args.val - args.test}
    candidatos = []
    for seed in range(args.seeds):
        custo, atr = sortear(tiles, args.bloco, seed, args.iters, alvo)
        motivos = conflitos(tiles, atr)
        perdidas = sum(t["lab"]["ftp-1"] for t in tiles if motivos[t["nome"]])
        print(f"seed {seed}: custo {custo:.4f}, ftp-1 perdidas {perdidas}")
        candidatos.append((custo + 0.002 * perdidas, seed, custo, atr, motivos))
    _, seed, custo, atr, motivos = min(candidatos, key=lambda c: c[0])
    meta = {"folhas": folhas, "classes": CLASSES, "tile_px": TILE, "passo_px": PASSO, "bloco_tiles": args.bloco,
            "alvo": alvo, "seed": seed, "iters": args.iters, "custo": round(custo, 6)}
    contagem, encaixadas = gravar(tiles, atr, motivos, args.saida, meta)
    print(f"seed escolhida {seed}; {encaixadas} caixas encaixadas")
    for s, c in contagem.items():
        print(f"  {s:10s}", dict(c))


if __name__ == "__main__":
    main()
