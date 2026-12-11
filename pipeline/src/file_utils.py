import os
import csv

import yaml
import cv2
import numpy as np
import geopandas as gpd

import rasterio
from rasterio.features import rasterize


def load_tiff_geo(file_path, crs_epsg=None):
    """
    Reads a TIFF image and extracts the metadata. rasterio can automatically
    read the metadata in the TFW file if they are there.
    The 'crs_epsg' parameter is for when the CRS is not in the metadata.
    """

    with rasterio.open(file_path) as src:
        data = src.read()
        transform = src.transform
        crs = src.crs if crs_epsg is None else crs_epsg

    img = np.transpose(data, (1, 2, 0))

    if img.shape[2] >= 3:
        img = img[:, :, :3]
    else:
        img = cv2.cvtColor(img[:, :, 0], cv2.COLOR_GRAY2RGB)

    if img.dtype != np.uint8:
        img = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

    img_bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

    metadata_img = {"crs": crs, "transform": transform}

    return img_bgr, metadata_img

def load_img_cv2(file_path, flag=None):
    return cv2.imread(file_path, flag)

def save_img_cv2(img, output_path):
    cv2.imwrite(
        output_path,
        img,
        [cv2.IMWRITE_TIFF_COMPRESSION, cv2.IMWRITE_TIFF_COMPRESSION_NONE]
    )

def rasterize_img(geoms, metadata_img, shape):
    mask = rasterize(
        ((g, 1) for g in geoms),
        out_shape=shape,
        transform=metadata_img["transform"],
        fill=0,
        dtype="uint8",
    )

    mask = 1 - mask  # invert to isolate the street, not the blocks

    return mask.astype(np.float32)  # cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 3)

def save_tiff_geo(img_bgr, output_path, metadata_img):
    """Save TIFF image with metadata"""

    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    data_img = np.transpose(img_rgb, (2, 0, 1))

    profile = {
        "driver":    "GTiff",
        "height":    data_img.shape[1],
        "width":     data_img.shape[2],
        "count":     data_img.shape[0],
        "dtype":     data_img.dtype,
        "crs":       metadata_img["crs"],
        "transform": metadata_img["transform"],
    }

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(data_img)

def load_shapefile(file_path):
    try:
        return gpd.read_file(file_path)
    except UnicodeDecodeError:
        print("Warning: shapefile not in UTF-8")
        return gpd.read_file(file_path, encoding="latin1")

def load_config_file(file_path):
    conf = {
        "__file__": os.path.abspath(file_path),
    }

    with open(file_path, "rb") as f:
        code = compile(f.read(), file_path, "exec")
        exec(code, conf)

    return conf

def load_classes_txt(file_path):
    with open(file_path, "r") as f:
        list_classes = f.read().splitlines()
    return list_classes

def write_dict_values(in_dict, dict_key, output_path):
    with open(output_path, "w") as f:
        f.write("\n".join(in_dict[dict_key].values()) + "\n")

def write_dict_yaml(in_dict, output_path):
    with open(output_path, "w") as f:
        yaml.safe_dump(in_dict, f, sort_keys=False)

def write_list_dict_csv(list_dict, fieldnames, output_path):
    with open(output_path, "w") as f:
        w = csv.DictWriter(f, fieldnames)
        w.writeheader()
        w.writerows(list_dict)

def file_stem(file_path):
    """Return the filename without extension"""
    return os.path.basename(file_path).split(".")[0]

def list_files_subdir(dir_path):
    list_files = []
    for parent_path, _, filenames in os.walk(dir_path):
        for f in filenames:
            file_path = os.path.join(parent_path, f)
            list_files.append(file_path)
    return list_files

def get_model_path(project, name):
    return os.path.join("runs", "obb", project, name, "weights", "best.pt")

def list_tiff(dir_path, needs_tfw=True):
    list_tiff_in = []
    for f in os.listdir(dir_path):
        if f.lower().endswith((".tif", ".tiff")):
            rel_path = os.path.join(dir_path, f)
            stem = file_stem(f)

            tfw_path = os.path.join(dir_path, f"{stem}.tfw")

            if not needs_tfw:
                list_tiff_in.append(rel_path)
            elif os.path.isfile(tfw_path):
                list_tiff_in.append(rel_path)

    return list_tiff_in

def list_layers(dir_path, list_layers):
    """
    Returns a list of layers paths (GPKG or SHP files),
    based on the list of layer names.
    """

    list_layers_path = []
    for layer in list_layers:
        layer_dir = os.path.join(dir_path, layer)

        gpkg_path = os.path.join(layer_dir, f"{layer}.gpkg")
        shp_path  = os.path.join(layer_dir, f"{layer}.shp")

        if os.path.isfile(gpkg_path):
            list_layers_path.append(gpkg_path)
        elif os.path.isfile(shp_path):
            list_layers_path.append(shp_path)

    return list_layers_path

def mkdirs(dir_path):
    os.makedirs(dir_path, exist_ok=True)
