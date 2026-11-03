import os
import shutil

from layer_mask   import layer_mask
from crop_tiles   import crop_tiles
from filter_tiles import filter_tiles
from yolo_train   import yolo_train
from yolo_val     import yolo_val
from yolo_predict import yolo_predict
from crop_detect  import crop_detect

from file_utils import (
    file_stem,
    list_files_subdir,
    load_config_file,
    load_classes_txt,
    list_tiff,
    list_layers,
    mkdirs,
)


CONF_PATH = "conf.py"


def main():
    conf = load_config_file(CONF_PATH)

    list_steps              = conf.get("list_steps")

    tiff_in_dir_path        = conf.get("tiff_in_dir_path")
    tiff_mask_path          = conf.get("tiff_mask_path")
    tiff_tiles_path         = conf.get("tiff_tiles_path")
    tiff_tiles_filter_path  = conf.get("tiff_tiles_filter_path")

    crs_epsg                = conf.get("crs_epsg")

    mask_color              = conf.get("mask_color")
    mask_max_pct            = conf.get("mask_max_pct")

    layers_list             = conf.get("layers_list")
    layers_dir_path         = conf.get("layers_dir_path")

    tile_dimension          = conf.get("tile_dimension")
    tile_overlap            = conf.get("tile_overlap")

    classes_txt_path        = conf.get("classes_txt_path")

    yolo_model_path         = conf.get("yolo_model_path")
    yolo_predict_params     = conf.get("yolo_predict_params")
    yolo_predict_num_imgs   = conf.get("yolo_predict_num_imgs")

    detect_csv_path         = conf.get("detect_csv_path")
    detect_crop_dir_path    = conf.get("detect_crop_dir_path")


    # List input TIFF images
    list_tiff_in = list_tiff(tiff_in_dir_path)
    print(f"imgs: {list_tiff_in}\n")

    # Apply masks
    if 1 in list_steps:
        # List lawers to apply mask
        list_layers_path = list_layers(layers_dir_path, layers_list)
        print(f"layers: {list_layers_path}\n")

        for dir_path in [
            tiff_in_dir_path,
            tiff_mask_path,
            tiff_tiles_path,
            tiff_tiles_filter_path,
        ]:
            mkdirs(dir_path)

        for f in list_tiff_in:
            stem = file_stem(f)
            img_in_basename = os.path.basename(f)
            img_out_path = os.path.join(tiff_mask_path, img_in_basename)

            metadata_img = layer_mask(
                f,
                img_out_path,
                list_layers_path,
                mask_color,
                crs_epsg
            )
            print(f"{stem} metadata: {metadata_img}\n")

    # Crop tiles
    if 2 in list_steps:
        for f in list_tiff_in:
            stem = file_stem(f)
            img_in_basename = os.path.basename(f)
            img_in_path = os.path.join(tiff_mask_path, img_in_basename)

            num_tiles = crop_tiles(
                img_in_path,
                tiff_tiles_path,
                tile_dimension,
                tile_overlap
            )
            print(f"{stem}: {num_tiles} tiles")
        print()

    # Filter tiles
    if 3 in list_steps:
        for f in list_tiff_in:
            stem = file_stem(f)
            in_dir_path  = os.path.join(tiff_tiles_path, stem)
            out_dir_path = os.path.join(tiff_tiles_filter_path, stem)

            num_tiles_filter = filter_tiles(
                in_dir_path,
                out_dir_path,
                mask_color,
                mask_max_pct
            )
            print(f"{stem}: {num_tiles_filter} filtered tiles")
        print()

    # Print classes
    if 4 in list_steps:
        list_classes = load_classes_txt(classes_txt_path)
        print(list_classes)

    # Predict
    if 5 in list_steps:
        list_tiff_predict = []
        for f in list_tiff_in:
            stem = file_stem(f)
            in_dir_path = os.path.join(tiff_tiles_filter_path, stem)

            list_tiff_predict += list_tiff(in_dir_path, needs_tfw=False)

        # Set the requested size (test)
        list_tiff_predict = list_tiff_predict[:yolo_predict_num_imgs]
        print(list_tiff_predict)

        yolo_predict(
            yolo_model_path,
            yolo_predict_params,
            list_tiff_predict,
            detect_csv_path,
        )

    # Crop predictions
    if 6 in list_steps:
        mkdirs(detect_crop_dir_path)

        crop_detect(
            detect_csv_path,
            detect_crop_dir_path,
        )

    # Validate with VLM
    if 7 in list_steps:
        pass
        # vlm_validate()


if __name__ == "__main__":
    main()
