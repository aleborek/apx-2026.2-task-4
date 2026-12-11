"""Busca de hiperparâmetros com o model.tune() (evolução genética) do Ultralytics.

A iteração 1 do tuner treina com os valores passados, então ela é a configuração
recomendada (YOLO26n-obb, AdamW lr0=0.002) encurtada para --epochs.
O fitness do Ultralytics é o mAP50-95 da validação.

A validação do DAN058 está perto do teto. --preparar tira do treino as folhas de
--folhas-extra (área só do OSM) e as junta à validação como images/val_extra.

Executar:
  python -m scripts.treino.tunar --preparar dataset --nome crosswalk_tune
  python -m scripts.treino.tunar --data data/processed/crosswalk_tune/data.yaml --name tune42 --epochs 8 --iterations 40
  python -m scripts.treino.tunar ... --name tune42 --resume
  python -m scripts.treino.tunar --resumo runs/obb/tune42
"""
import argparse
import json
import shutil
from pathlib import Path

import pandas as pd
import torch
import yaml
from ultralytics import YOLO

from scripts.transformacao.enriquecer_dataset import FOTOMETRICAS, GEOMETRICAS, espelhar, preparar as enriquecer
from scripts.treino.config import HIPERPARAMETROS, PROJETO_RUNS
from scripts.utils.dataset import PROCESSADO, RELATORIOS, caminho_label, listar_imagens

FOLHAS_EXTRA = ["H11-NE", "H11-NO", "H11-SE", "H11-SO"]

RECOMENDADO = {
    **HIPERPARAMETROS,
    "optimizer": "AdamW",
    "lr0": 0.002,
    "momentum": 0.9,
    "warmup_bias_lr": 0.0,
    "batch": 64,
}

# Agendamento (warmup, close_mosaic, patience) fica fora: depende do número de épocas.
# dfl fica fora: o YOLO26 não tem DFL.
ESPACO = {
    "lr0": (1e-4, 1e-2),
    "lrf": (0.01, 1.0),
    "momentum": (0.7, 0.98, 0.3),
    "weight_decay": (0.0, 0.001),
    "box": (1.0, 20.0),
    "cls": (0.1, 4.0),
    "hsv_h": (0.0, 0.1),
    "hsv_s": (0.0, 1.0),
    "hsv_v": (0.0, 0.9),
    "degrees": (0.0, 45.0),
    "translate": (0.0, 0.5),
    "scale": (0.0, 0.9),
    "shear": (0.0, 10.0),
    "flipud": (0.0, 1.0),
    "fliplr": (0.0, 1.0),
    "mosaic": (0.0, 1.0),
    "mixup": (0.0, 1.0),
    "copy_paste": (0.0, 1.0),
}


def preparar(dataset: Path, nome: str, folhas: list[str], seed: int) -> Path:
    manifesto = pd.read_csv(dataset / "manifesto.csv").set_index("nome")
    base = PROCESSADO / f"{nome}_base"
    shutil.rmtree(base, ignore_errors=True)
    for img in listar_imagens(dataset / "images"):
        linha = manifesto.loc[img.stem]
        destino = "val" if linha.split == "val" else "val_extra" if linha.folha in folhas else "train"
        alvo = base / "images" / destino / img.name
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.symlink_to(img.resolve())
        caminho_label(alvo).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(caminho_label(img), caminho_label(alvo))

    data = enriquecer(nome, list(GEOMETRICAS), list(FOTOMETRICAS), seed, (base,))
    espelhar(base / "images" / "val_extra", PROCESSADO / nome / "images" / "val_extra")
    conteudo = yaml.safe_load(data.read_text())
    conteudo["val"] = ["images/val", "images/val_extra"]
    data.write_text(yaml.safe_dump(conteudo, sort_keys=False))
    for parte in ("train", "val", "val_extra"):
        print(parte, len(listar_imagens(PROCESSADO / nome / "images" / parte)))
    return data


def tunar(args):
    escala = args.epochs / args.epocas_ref
    YOLO(args.model).tune(
        data=args.data,
        epochs=args.epochs,
        iterations=args.iterations,
        space=ESPACO,
        device=args.device,
        workers=args.workers,
        cache=args.cache or False,
        fraction=args.fraction,
        seed=args.seed,
        project=str(PROJETO_RUNS),
        name=args.name,
        resume=args.resume,
        plots=False,
        save=False,
        val=False,
        **{
            **RECOMENDADO,
            "imgsz": args.imgsz,
            "batch": args.batch,
            "warmup_epochs": round(3 * escala, 2),
            "close_mosaic": max(1, round(10 * escala)),
            "patience": max(5, round(30 * escala)),
        },
    )


def resumir(pasta: Path, top: int):
    linhas = [json.loads(l) for l in (pasta / "tune_results.ndjson").read_text().splitlines() if l.strip()]
    ordem = sorted(linhas, key=lambda r: -(r.get("fitness") or 0))
    base = linhas[0]
    saida = {
        "pasta": str(pasta),
        "iteracoes": len(linhas),
        "base": base,
        "melhores": ordem[:top],
        "ganho_fitness": (ordem[0]["fitness"] or 0) - (base["fitness"] or 0),
    }
    destino = RELATORIOS / f"{pasta.name}.json"
    destino.write_text(json.dumps(saida, indent=2, ensure_ascii=False))
    print(f"{len(linhas)} iterações | base {base['fitness']:.5f} | melhor {ordem[0]['fitness']:.5f} "
          f"(iteração {ordem[0]['iteration']}) -> {destino}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data")
    parser.add_argument("--name", default="tune")
    parser.add_argument("--model", default="yolo26n-obb.pt")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--epocas-ref", type=float, default=100,
                        help="épocas do treino completo; escala warmup, close_mosaic e patience")
    parser.add_argument("--imgsz", type=int, default=RECOMENDADO["imgsz"])
    parser.add_argument("--batch", type=int, default=RECOMENDADO["batch"])
    parser.add_argument("--iterations", type=int, default=30)
    parser.add_argument("--device", default="0" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--fraction", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--cache", choices=["ram", "disk"], default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--resumo", type=Path, help="pasta do tune; gera o JSON em data/reports")
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--preparar", type=Path, help="dataset padronizado (com manifesto.csv)")
    parser.add_argument("--nome", default="crosswalk_tune")
    parser.add_argument("--folhas-extra", nargs="*", default=FOLHAS_EXTRA)
    args = parser.parse_args()

    if args.preparar:
        preparar(args.preparar, args.nome, args.folhas_extra, args.seed)
    elif args.resumo:
        resumir(args.resumo, args.top)
    else:
        tunar(args)


if __name__ == "__main__":
    main()
