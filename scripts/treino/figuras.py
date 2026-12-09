"""Figuras para apresentação de um treino: curvas, evolução do tune, métricas no test, exemplos e mosaico.

Executar:
  python -m scripts.treino.figuras --run runs/obb/treino_3cls --tune runs/obb/tune_3cls \
      --data /content/dataset_3cls/data.yaml --saida apresentacao/treino_3cls
"""
import argparse
import json
import random
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import matplotlib
import numpy as np
import pandas as pd
import torch
import yaml

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ultralytics import YOLO

from scripts.utils.dataset import caminho_label, ler_label, listar_imagens

CORES = ["#2E86DE", "#F39C12", "#E74C3C", "#27AE60", "#8E44AD"]
TILE, PASSO = 500, 372
plt.rcParams.update({"figure.dpi": 150, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})


def bgr(hexa):
    return tuple(int(hexa[i:i + 2], 16) for i in (5, 3, 1))


def legenda(ax_ou_fig, nomes):
    alvos = [plt.Line2D([], [], color=CORES[i], lw=3, label=n) for i, n in enumerate(nomes)]
    ax_ou_fig.legend(handles=alvos, loc="upper center", ncol=len(nomes), frameon=False)


def curvas(run: Path, saida: Path, epocas: int, close_mosaic: int):
    df = pd.read_csv(run / "results.csv")
    df.columns = df.columns.str.strip()
    melhor = df.loc[df["metrics/mAP50-95(B)"].idxmax()]
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.2))
    for col, nome, cor in [("box_loss", "caixa", CORES[0]), ("cls_loss", "classe", CORES[1])]:
        a.plot(df.epoch, df[f"train/{col}"], color=cor, label=f"treino ({nome})")
        a.plot(df.epoch, df[f"val/{col}"], color=cor, ls="--", label=f"validação ({nome})")
    a.set(title="Perdas por época", xlabel="época", ylabel="perda")
    a.legend(frameon=False)
    for col, nome, cor in [("mAP50(B)", "mAP50", CORES[3]), ("mAP50-95(B)", "mAP50-95", CORES[0]),
                           ("precision(B)", "precisão", CORES[1]), ("recall(B)", "revocação", CORES[2])]:
        b.plot(df.epoch, df[f"metrics/{col}"], color=cor, label=nome, lw=1.4)
    b.axvline(melhor.epoch, color="gray", ls=":", lw=1)
    b.annotate(f"melhor época {int(melhor.epoch)}\nmAP50-95 {melhor['metrics/mAP50-95(B)']:.3f}",
               (melhor.epoch, melhor["metrics/mAP50-95(B)"]), xytext=(-110, -55), textcoords="offset points",
               arrowprops=dict(arrowstyle="->", color="gray"))
    if df.epoch.max() > epocas - close_mosaic:
        b.axvspan(epocas - close_mosaic, df.epoch.max(), color="gray", alpha=0.08, label="sem mosaico")
    b.set(title="Métricas na validação", xlabel="época", ylim=(0, 1.02))
    b.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(saida / "01_curvas_treino.png")
    plt.close(fig)
    return {"epocas": int(df.epoch.max()), "melhor_epoca": int(melhor.epoch),
            "val_mAP50-95": float(melhor["metrics/mAP50-95(B)"]), "val_mAP50": float(melhor["metrics/mAP50(B)"])}


def evolucao_tune(tune: Path, saida: Path):
    rs = [json.loads(l) for l in (tune / "tune_results.ndjson").read_text().splitlines() if l.strip()]
    it = np.array([r["iteration"] for r in rs])
    fit = np.array([r["fitness"] or 0 for r in rs])
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.scatter(it, fit, color=CORES[0], s=22, alpha=0.7, label="tentativa")
    ax.plot(it, np.maximum.accumulate(fit), color=CORES[3], lw=1.6, label="melhor até agora")
    ax.scatter([it[0]], [fit[0]], color=CORES[1], s=70, zorder=3, label=f"configuração anterior ({fit[0]:.3f})")
    b = fit.argmax()
    ax.scatter([it[b]], [fit[b]], color=CORES[2], s=90, marker="*", zorder=3, label=f"melhor: tentativa {it[b]} ({fit[b]:.3f})")
    ax.set(title=f"Busca de hiperparâmetros: {len(rs)} tentativas (evolução genética)",
           xlabel="tentativa", ylabel="mAP50-95 (validação)", ylim=(max(0, np.percentile(fit, 5) - 0.03), fit.max() + 0.015))
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(saida / "02_busca_hiperparametros.png")
    plt.close(fig)
    base, top = rs[0]["hyperparameters"], rs[b]["hyperparameters"]
    tabela = pd.DataFrame({"anterior": base, "melhor": top}).round(4)
    tabela.to_csv(saida / "02_hiperparametros.csv")
    return {"tentativas": len(rs), "base": float(fit[0]), "melhor": float(fit[b]), "melhor_tentativa": int(it[b])}


def distribuicao(raiz: Path, nomes, saida: Path):
    cont = {s: Counter() for s in ("train", "val", "test")}
    tiles = {s: Counter() for s in cont}
    for s in cont:
        for img in listar_imagens(raiz / "images" / s):
            cls, _ = ler_label(caminho_label(img))
            cont[s].update(nomes[c] for c in cls)
            tiles[s]["com marca" if cls.size else "sem marca"] += 1
    rotulos = {"train": "treino", "val": "validação", "test": "teste"}
    fig, ax = plt.subplots(figsize=(8, 4))
    x, w = np.arange(len(nomes)), 0.27
    for i, s in enumerate(cont):
        v = [cont[s][n] for n in nomes]
        barras = ax.bar(x + (i - 1) * w, v, w, label=f"{rotulos[s]} ({tiles[s]['com marca']}+{tiles[s]['sem marca']} tiles)",
                        color=["#34495E", "#7F8C8D", "#BDC3C7"][i])
        ax.bar_label(barras, fontsize=8)
    ax.set(xticks=x, xticklabels=nomes, ylabel="instâncias", title="Instâncias por classe e divisão (tiles com + sem marca)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(saida / "00_distribuicao_classes.png")
    plt.close(fig)
    return {s: {"instancias": dict(cont[s]), "tiles": dict(tiles[s])} for s in cont}


def metricas(model, data: str, nomes, saida: Path, imgsz: int, device):
    res = {}
    for split in ("val", "test"):
        r = model.val(data=data, split=split, imgsz=imgsz, device=device, plots=True, verbose=False,
                      project=str(saida / "ultralytics"), name=split, exist_ok=True)
        por_classe = {nomes[c]: {"P": float(r.box.p[i]), "R": float(r.box.r[i]), "mAP50": float(r.box.ap50[i]),
                                 "mAP50-95": float(r.box.ap[i])} for i, c in enumerate(r.box.ap_class_index)}
        res[split] = {"P": float(r.box.mp), "R": float(r.box.mr), "mAP50": float(r.box.map50),
                      "mAP50-95": float(r.box.map), "por_classe": por_classe,
                      "ms_por_imagem": {k: round(v, 2) for k, v in r.speed.items()}}
    t = res["test"]["por_classe"]
    fig, ax = plt.subplots(figsize=(8, 4))
    chaves = ["P", "R", "mAP50", "mAP50-95"]
    x, w = np.arange(len(t)), 0.2
    for i, k in enumerate(chaves):
        barras = ax.bar(x + (i - 1.5) * w, [t[n][k] for n in t], w, label={"P": "precisão", "R": "revocação"}.get(k, k),
                        color=CORES[i])
        ax.bar_label(barras, fmt="%.2f", fontsize=7)
    ax.set(xticks=x, xticklabels=list(t), ylim=(0, 1.1), title=f"Conjunto de teste — mAP50-95 geral {res['test']['mAP50-95']:.3f}")
    ax.legend(frameon=False, ncol=4, loc="upper center")
    fig.tight_layout()
    fig.savefig(saida / "03_metricas_teste_por_classe.png")
    plt.close(fig)
    for nome, dest in [("confusion_matrix_normalized.png", "04_matriz_confusao_teste.png"),
                       ("BoxPR_curve.png", "05_curva_pr_teste.png"), ("BoxF1_curve.png", "06_curva_f1_teste.png")]:
        if (saida / "ultralytics" / "test" / nome).exists():
            shutil.copy(saida / "ultralytics" / "test" / nome, saida / dest)
    return res


def desenhar(img, pts, cls, confs=None, esp=2):
    h, w = img.shape[:2]
    for i, (p, c) in enumerate(zip(pts, cls)):
        px = (p * [w, h]).round().astype(np.int32) if p.max() <= 1.5 else p.round().astype(np.int32)
        cv2.polylines(img, [px], True, bgr(CORES[c]), esp, cv2.LINE_AA)
        if confs is not None:
            x, y = px[:, 0].min(), max(px[:, 1].min() - 4, 10)
            cv2.putText(img, f"{confs[i]:.2f}", (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, bgr(CORES[c]), 1, cv2.LINE_AA)
    return img


def prever(model, img_path, imgsz, conf, device):
    r = model.predict(str(img_path), imgsz=imgsz, conf=conf, device=device, verbose=False)[0]
    return r.obb.xyxyxyxy.cpu().numpy(), r.obb.cls.cpu().numpy().astype(int), r.obb.conf.cpu().numpy()


def exemplos(model, raiz: Path, nomes, saida: Path, imgsz, conf, device, n=12, seed=0):
    rng = random.Random(seed)
    por_classe = defaultdict(list)
    for img in listar_imagens(raiz / "images" / "test" / "positive"):
        for c in set(ler_label(caminho_label(img))[0].tolist()):
            por_classe[c].append(img)
    escolha = []
    for c in sorted(por_classe):
        escolha += rng.sample([p for p in por_classe[c] if p not in escolha], min(n // len(por_classe), len(por_classe[c])))
    escolha += rng.sample(listar_imagens(raiz / "images" / "test" / "negative"), 3)
    cols = 3
    linhas = -(-len(escolha) // cols)
    fig, axs = plt.subplots(linhas, 2 * cols, figsize=(2.4 * 2 * cols, 2.5 * linhas + 0.6))
    for ax in axs.ravel():
        ax.axis("off")
    for k, img_path in enumerate(escolha):
        img = cv2.imread(str(img_path))
        cls, pts = ler_label(caminho_label(img_path))
        pp, pc, pf = prever(model, img_path, imgsz, conf, device)
        a, b = axs[k // cols, 2 * (k % cols)], axs[k // cols, 2 * (k % cols) + 1]
        a.imshow(cv2.cvtColor(desenhar(img.copy(), pts, cls), cv2.COLOR_BGR2RGB))
        b.imshow(cv2.cvtColor(desenhar(img.copy(), pp, pc, pf), cv2.COLOR_BGR2RGB))
        a.set_title("anotação" + (" (sem marca)" if "negative" in img_path.parts else ""), fontsize=8)
        b.set_title(f"previsão ({len(pc)})", fontsize=8)
    legenda(fig, nomes)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(saida / "07_exemplos_teste.png")
    plt.close(fig)


def mosaico(model, raiz: Path, nomes, saida: Path, imgsz, conf, device, max_px=2400):
    split = json.loads((raiz / "split.json").read_text())["tiles"]
    caminhos = {p.stem: p for p in listar_imagens(raiz / "images" / "test")}
    blocos = defaultdict(list)
    for nome in caminhos:
        blocos[(nome.split("_ORTO")[0], *split[nome]["bloco"])].append(nome)
    chave = max(blocos, key=lambda k: sum(ler_label(caminho_label(caminhos[n]))[0].size for n in blocos[k]))
    tiles = {tuple(map(int, n.split("_")[-2:])): n for n in blocos[chave]}
    y0, x0 = min(y for y, _ in tiles), min(x for _, x in tiles)
    y1, x1 = max(y for y, _ in tiles) + TILE, max(x for _, x in tiles) + TILE
    tela = np.full((y1 - y0, x1 - x0, 3), 60, np.uint8)
    for (y, x), n in tiles.items():
        tela[y - y0:y - y0 + TILE, x - x0:x - x0 + TILE] = cv2.imread(str(caminhos[n]))
    gt, pred, meio = tela.copy(), tela.copy(), (TILE - PASSO) // 2
    for (y, x), n in tiles.items():
        lim = [0 if (y - PASSO, x) not in tiles else meio, 0 if (y, x - PASSO) not in tiles else meio,
               TILE if (y + PASSO, x) not in tiles else TILE - meio, TILE if (y, x + PASSO) not in tiles else TILE - meio]
        dentro = lambda q: lim[1] <= q[:, 0].mean() < lim[3] and lim[0] <= q[:, 1].mean() < lim[2]
        cls, pts = ler_label(caminho_label(caminhos[n]))
        pts = pts * TILE
        k = [i for i, q in enumerate(pts) if dentro(q)]
        desenhar(gt, pts[k] + [x - x0, y - y0], cls[k], esp=3)
        pp, pc, pf = prever(model, caminhos[n], imgsz, conf, device)
        k = [i for i, q in enumerate(pp) if dentro(q)]
        desenhar(pred, pp[k] + [x - x0, y - y0], pc[k], esp=3)
    escala = min(1.0, max_px / max(tela.shape[:2]))
    for img, nome in [(gt, "08_mosaico_anotacao.jpg"), (pred, "09_mosaico_previsao.jpg")]:
        cv2.imwrite(str(saida / nome), cv2.resize(img, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA),
                    [cv2.IMWRITE_JPEG_QUALITY, 90])
    lado = np.hstack([cv2.resize(i, None, fx=escala / 2, fy=escala / 2, interpolation=cv2.INTER_AREA) for i in (gt, pred)])
    cv2.imwrite(str(saida / "10_mosaico_lado_a_lado.jpg"), lado, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return {"folha": chave[0], "bloco": list(chave[1:]), "tiles": len(tiles), "px": [y1 - y0, x1 - x0]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--tune", type=Path)
    parser.add_argument("--data", required=True)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--pesos", default="best.pt", help="arquivo em <run>/weights")
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--device", default="0" if torch.cuda.is_available() else "cpu")
    args = parser.parse_args()

    args.saida.mkdir(parents=True, exist_ok=True)
    raiz = Path(args.data).parent
    nomes = list(yaml.safe_load(Path(args.data).read_text())["names"].values())
    cfg = yaml.safe_load((args.run / "args.yaml").read_text())
    model = YOLO(args.run / "weights" / args.pesos)
    resumo = {"treino": curvas(args.run, args.saida, cfg["epochs"], cfg["close_mosaic"])}
    if args.tune:
        resumo["tune"] = evolucao_tune(args.tune, args.saida)
    resumo["dados"] = distribuicao(raiz, nomes, args.saida)
    resumo["metricas"] = metricas(model, args.data, nomes, args.saida, cfg["imgsz"], args.device)
    exemplos(model, raiz, nomes, args.saida, cfg["imgsz"], args.conf, args.device)
    resumo["mosaico"] = mosaico(model, raiz, nomes, args.saida, cfg["imgsz"], args.conf, args.device)
    (args.saida / "resumo.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False))
    print(json.dumps({k: resumo[k] for k in ("treino", "metricas")}, indent=1, ensure_ascii=False)[:3000])


if __name__ == "__main__":
    main()
