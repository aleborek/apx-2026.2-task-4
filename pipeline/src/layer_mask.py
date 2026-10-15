import numpy as np

from file_utils import (
    load_tiff_geo,
    rasterize_img,
    save_tiff_geo,
    load_shapefile,
)


def create_mask(file_path, metadata_img, shape, mask_color):
    shapefile = load_shapefile(file_path).to_crs(metadata_img["crs"])

    geoms = [g for g in shapefile.geometry if g is not None and not g.is_empty]
    if not geoms:
        raise ValueError("No geometry found.")

    mask = rasterize_img(geoms, metadata_img, shape)
    return mask

def apply_mask_img(img_bgr, mask, mask_color):
    m = mask[..., None]
    return (img_bgr.astype(np.float32)*m + mask_color*(1-m)).astype(np.uint8)

def layer_mask(img_in_path, img_out_path, list_layers_path, mask_color, crs_epsg):
    img_bgr, metadata_img = load_tiff_geo(img_in_path, crs_epsg)
    print("metadata:", metadata_img)

    for layer in list_layers_path:
        mask = create_mask(layer, metadata_img, img_bgr.shape[:2], mask_color)
        img_bgr = apply_mask_img(img_bgr, mask, mask_color)
    # print(img_bgr)

    save_tiff_geo(img_bgr, img_out_path, metadata_img)


if __name__ == "__main__":
    # Test
    layer_mask(
        img_in_path="data/imgs/in/F14-NE_ORTO.tif",
        img_out_path="data/imgs/mask/test.tif",
        list_layers_path=["data/layers/ARRUAMENTO_QUADRAS/ARRUAMENTO_QUADRAS.shp"],
        mask_color=1,
        crs_epsg="EPSG:31982"
    )
