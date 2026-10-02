"""Treina um YOLO-OBB com os hiperparâmetros do relatorio do IPPUC.

Executar:
  python -m scripts.treino.treinar --data data/processed/crosswalk_original/data.yaml --name baseline
  python -m scripts.treino.treinar --data data/processed/crosswalk_enriquecido/data.yaml --name enriquecido
  python -m scripts.treino.treinar ... --set optimizer=AdamW lr0=0.002 dfl=1.5
"""
import argparse

import torch
import yaml
from ultralytics import YOLO

from scripts.treino.config import HIPERPARAMETROS, PROJETO_RUNS


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data")
    parser.add_argument("--name", required=True)
    parser.add_argument("--model", default="yolo11n-obb.pt")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--device", default="0" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--fraction", type=float, default=1.0, help="fração do treino usada (smoke test)")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--cache", choices=["ram", "disk"], default=None)
    parser.add_argument("--resume", action="store_true", help="retoma o run --name a partir do last.pt")
    parser.add_argument("--set", nargs="*", default=[], metavar="CHAVE=VALOR",
                        help="sobrescreve hiperparâmetros do Ultralytics")
    args = parser.parse_args()

    if args.resume:
        YOLO(PROJETO_RUNS / args.name / "weights" / "last.pt").train(resume=True)
        return

    extras = {k: yaml.safe_load(v) for k, v in (item.split("=", 1) for item in args.set)}
    YOLO(args.model).train(
        data=args.data,
        epochs=args.epochs,
        batch=args.batch,
        device=args.device,
        workers=args.workers,
        fraction=args.fraction,
        seed=args.seed,
        cache=args.cache or False,
        project=str(PROJETO_RUNS),
        name=args.name,
        exist_ok=True,
        **{**HIPERPARAMETROS, **extras},
    )


if __name__ == "__main__":
    main()
