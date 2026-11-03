# Configuration file for the pipeline

# -- Steps -------------------------------------------------------------------

list_steps = [
    1,  # Apply layer masks
    2,  # Crop tiles
    3,  # Filter tiles

        # TODO: filter tiles without EIXO_RUA

  # 4,  # Print classes from classes.txt

  # 5,  # Predict (test)
  # 6,  # Crop predictions (OBBs)
  # 7,  # Validate with VLM

        # TODO:
        # Calculate and export pixel location based on the crop params and CRS
        # or encode metadata beforehand
]

# -- Input images ------------------------------------------------------------

tiff_in_dir_path       = 'data/imgs/in'
tiff_mask_path         = 'data/imgs/mask'
tiff_tiles_path        = 'data/imgs/tiles'
tiff_tiles_filter_path = 'data/imgs/tiles_filtered'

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

# -- Dataset -----------------------------------------------------------------

classes_txt_path = 'data/dataset/classes.txt'

# -- YOLO --------------------------------------------------------------------

yolo_model_path = 'runs/obb/train/model_y26n_v0e100i256/weights/best.pt'

yolo_predict_params = {
    'conf':         0.10,  # min confidence

    'agnostic_nms': True,  # enable removal on overlap
    'iou':          0.55,  # max overlap allowed
}

# Num of imgs to predict
yolo_predict_num_imgs = 3  # int (test some) or None (all)

# -- Detections --------------------------------------------------------------

detect_csv_path      = 'data/detections.csv'
detect_crop_dir_path = 'data/imgs/crop_obb'

# -- VLM ---------------------------------------------------------------------

vlm_model = 'OpenGVLab/InternVL3_5-1B'
