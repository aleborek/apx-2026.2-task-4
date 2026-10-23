# Configuration file for the pipeline

# -- Version -----------------------------------------------------------------

release = '0.1.0'
model_version = 'y26n_v0'

# -- Steps -------------------------------------------------------------------

steps_list = [
    1,  # Preprocessing
  # 2,  # Dataset config (create classes.txt and dataset yaml)
  # 3,  # cp imgs to annotations dir

        # TODO:
        # - remove tiles without EIXO_RUA
        # - use OpenStreetMap to better filter
        # - decide if the annotations will be in og img or tiles
        # - decide wheter to annotate all classes and then filter

        # After the above steps, manually:
        # - create annotations in X-AnyLabeling
        # - export imgs with OBBs in train/ val/ test/

  # 4,  # Train
  # 5,  # Validate
  # 6,  # Predict (test)
  # 7,  # Crop predictions (OBBs)
  # 8,  # Validate with VLM

        # TODO:
        # Calculate and export pixel location based on the crop params and CRS
        # or encode metadata beforehand
]

# -- Input images ------------------------------------------------------------

tiff_in_dir_path       = 'data/imgs/in'
tiff_mask_path         = 'data/imgs/mask'
tiff_tiles_path        = 'data/imgs/tiles'
tiff_tiles_filter_path = 'data/imgs/tiles_filter'

tiff_width  = 10_000
tiff_height = 7_500

# -- Tiles -------------------------------------------------------------------

tile_dimension = 500  # dimension x dimension
tile_overlap   = 128


# -- Layers ------------------------------------------------------------------

layers_dir_path = 'data/layers'
layers_list = [
    'ARRUAMENTO_QUADRAS',
    'CALCADAO',
    'passeio',
    'canteiro_central',
]

# -- Masks -------------------------------------------------------------------

mask_color   = 1   # 8 bit (0-255)
mask_max_pct = 95  # max % of mask in a tile to not discard it

# -- CRS ---------------------------------------------------------------------

crs_epsg = 'EPSG:31982'

# -- Dataset  ----------------------------------------------------------------

dataset_classes = [
    'mcc',    # Marcação de cruzamento rodocicloviário
    'pare',
    'ftp-1',  # Faixa de travessia de pedestres - Tipo Zebrada
    'pem',    # Setas indicativas de posicionamento na pista para a execução
              # de movimentos
]

dataset_name = 'dataset'
dataset_path = f'data/{dataset_name}'
dataset_annotation_path = f'{dataset_path}/annotation'
dataset_yaml_path = f'{dataset_name}.yaml'

dataset_dict = {
    'path':  dataset_path,
    'train': 'train',
    'val':   'val',
    'names': dict(enumerate(dataset_classes)),
}

# -- YOLO --------------------------------------------------------------------

yolo_model = 'yolo26s-obb.pt'

yolo_train_verbose = False

# runs/obb/<project>/<name>/
yolo_hiperparams = {
    'data':       dataset_yaml_path,
    'project':    'train',
    'name':       f'model_{model_version}',

    'device':     'cpu',

    'imgsz':      256,
    'epochs':     10,  # 100

    'hsv_h':      0.03,
    'hsv_s':      1.0,
    'hsv_v':      0.5,
    'degrees':    10,
    'translate':  0.2,
    'scale':      0.2,
    'shear':      5,
    'flipud':     0.1,
    'fliplr':     0.7,
    'mosaic':     1.0,
    'mixup':      0.2,
    'copy_paste': 0.1,
    'dfl':        12,
    'box':        7,
    'patience':   30,

    'optimizer': 'AdamW',
    'lr0':        0.002,
    'momentum':   0.9,
    # 'warmup_bias_lr': 0.0,

    'batch':      32,
    'workers':    4,
    'fraction':   1.0,
    'seed':       0,
    'cache':      None,

    'exist_ok':   True,  # if True, overrides the runs/obb/<project>/<name>/
}

# runs/obb/<project>/<name>/
yolo_val_params = {
    'project': 'val',
    'name':    f'val_{model_version}',

    'plots': True,

    'exist_ok': True,
}

yolo_predict_params = {
    'conf':         0.10,  # min confidence

    'agnostic_nms': True,  # enable removal on overlap
    'iou':          0.55,  # max overlap allowed
}

# Num of imgs to predict (test)
yolo_predict_num_imgs = 3  # int or None (all)


# -- Detections --------------------------------------------------------------

detect_csv_path      = 'data/detections.csv'
detect_crop_dir_path = 'data/imgs/crop_obb'

# -- VLM ---------------------------------------------------------------------

vlm_model = 'OpenGVLab/InternVL3_5-1B'
