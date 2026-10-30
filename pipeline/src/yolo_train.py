import os

from ultralytics import YOLO
from ultralytics.utils import set_logging


def yolo_train(yolo_base_model, hiperparams, train_verbose):
    set_logging('ultralytics', verbose=train_verbose)

    # Load a pretrained model
    model = YOLO(yolo_base_model)

    # Train the model
    train_results = model.train(**hiperparams)

    # Export the model to ONNX format for deployment
    path = model.export(format="onnx")


if __name__ == "__main__":
    # Test
    yolo_train(
        yolo_base_model="yolo26s-obb.pt",
        hiperparams={
            'data':    "dataset.yaml",
            'project': 'train',
            'name':    'my_model_v0',
            'device':  'cpu',
            'imgsz':   256,
            'epochs':  10,
        },
        train_verbose=False
    )
