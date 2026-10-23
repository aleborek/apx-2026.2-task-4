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
    write_dict_values,
    write_dict_yaml,
    trained_model,
    list_tiff,
    list_layers,
    mkdirs,
)


CONF_PATH = "conf.py"


def main():
    conf = load_config_file(CONF_PATH)
    print(conf.get("release"))

    steps_list              = conf.get("steps_list")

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

    dataset_path            = conf.get("dataset_path")
    dataset_annotation_path = conf.get("dataset_annotation_path")
    dataset_yaml_path       = conf.get("dataset_yaml_path")
    dataset_dict            = conf.get("dataset_dict")

    yolo_model              = conf.get("yolo_model")
    yolo_hiperparams        = conf.get("yolo_hiperparams")
    yolo_train_verbose      = conf.get("yolo_train_verbose")
    yolo_val_params         = conf.get("yolo_val_params")
    yolo_predict_params     = conf.get("yolo_predict_params")
    yolo_predict_num_imgs   = conf.get("yolo_predict_num_imgs")

    detect_csv_path         = conf.get("detect_csv_path")
    detect_crop_dir_path    = conf.get("detect_crop_dir_path")

    trained_model_path = trained_model(
        yolo_hiperparams["project"],
        yolo_hiperparams["name"],
    )


    # 1: Preprocessing
    if 1 in steps_list:

        # List input TIFF images
        list_tiff_in = list_tiff(tiff_in_dir_path)
        print("imgs:", list_tiff_in)

        # List lawers to apply mask
        list_layers_path = list_layers(layers_dir_path, layers_list)
        print("layers:", list_layers_path)

        print()

        for dir_path in [
            tiff_in_dir_path,
            tiff_mask_path,
            tiff_tiles_path,
            tiff_tiles_filter_path,
        ]:
            mkdirs(dir_path)

        # 1.1: layer_mask
        for f in list_tiff_in:
            img_in_path = f
            img_in_basename = os.path.basename(img_in_path)
            img_out_path = os.path.join(tiff_mask_path, img_in_basename)
            print("output img:", img_out_path)

            layer_mask(
                img_in_path,
                img_out_path,
                list_layers_path,
                mask_color,
                crs_epsg
            )
            print()

        # 1.2: crop_tiles
        for f in list_tiff_in:
            img_in_basename = os.path.basename(f)
            img_in_path = os.path.join(tiff_mask_path, img_in_basename)

            crop_tiles(
                img_in_path,
                tiff_tiles_path,
                tile_dimension,
                tile_overlap
            )
            print()

        # 1.3: filter_tiles
        for f in list_tiff_in:
            stem = file_stem(f)
            in_dir_path  = os.path.join(tiff_tiles_path, stem)
            out_dir_path = os.path.join(tiff_tiles_filter_path, stem)

            filter_tiles(
                in_dir_path,
                out_dir_path,
                mask_color,
                mask_max_pct
            )
            print()


    # 2: Dataset config

    if 2 in steps_list:
        for dir_path in [
            dataset_annotation_path,
            os.path.join(dataset_path, dataset_dict["train"], "images"),
            os.path.join(dataset_path, dataset_dict["train"], "labels"),
            os.path.join(dataset_path, dataset_dict["val"],   "images"),
            os.path.join(dataset_path, dataset_dict["val"],   "labels"),
        ]:
            mkdirs(dir_path)

        # 2.1: create dataset yaml
        write_dict_yaml(dataset_dict, dataset_yaml_path)

        # 2.2: create classes.txt
        classes_txt_path = os.path.join(dataset_path, "classes.txt")
        write_dict_values(dataset_dict, "names", classes_txt_path)

    # 3: cp imgs to annotations dir
    if 3 in steps_list:
        list_cp_annot = list_files_subdir(tiff_tiles_filter_path)
        for f in list_cp_annot:
            filename = os.path.basename(f)
            output_path = os.path.join(dataset_annotation_path, filename)
            shutil.copy(f, output_path)

    # 4: Train
    if 4 in steps_list:
        yolo_train(
            yolo_model,
            yolo_hiperparams,
            yolo_train_verbose,
        )

    # 5: Validate
    if 5 in steps_list:
        yolo_val(
            trained_model_path,
            yolo_val_params,
        )

    # 6: Predict
    if 6 in steps_list:
        list_tiff_predict = list_tiff(dataset_annotation_path, needs_tfw=False)
        if yolo_predict_num_imgs:
            list_tiff_predict = list_tiff_predict[:yolo_predict_num_imgs]

        yolo_predict(
            trained_model_path,
            yolo_predict_params,
            list_tiff_predict,
            detect_csv_path,
        )

    # 7: Crop predictions
    if 7 in steps_list:
        mkdirs(detect_crop_dir_path)

        crop_detect(
            detect_csv_path,
            detect_crop_dir_path,
        )

    # 8: Validate with VLM
    if 8 in steps_list:
        pass
        # vlm_validate()


if __name__ == "__main__":
    main()
