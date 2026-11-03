import os

import cv2
import numpy as np
from skimage.util import view_as_windows

from file_utils import (
    load_tiff_geo,
    file_stem,
    save_img_cv2,
)


def crop_tiles(img_in_path, tiles_dir, tile_dimension, tile_overlap):
    img_in_stem = file_stem(img_in_path)

    output_dir = os.path.join(tiles_dir, img_in_stem)
    os.makedirs(output_dir, exist_ok=True)

    img_bgr, _ = load_tiff_geo(img_in_path)

    step = tile_dimension - tile_overlap
    window_shape = (tile_dimension, tile_dimension, img_bgr.shape[2])
    tiles = view_as_windows(img_bgr, window_shape, step=step)

    num_rows = tiles.shape[0]
    num_cols = tiles.shape[1]

    for row in range(num_rows):
        for col in range(num_cols):
            tile = tiles[row, col, 0]

            # Start pixels
            pixel_ln  = row*step
            pixel_col = col*step

            output_path = os.path.join(
                output_dir,
                f"{img_in_stem}_{pixel_ln:05d}_{pixel_col:05d}.tif"
            )
            save_img_cv2(tile, output_path)

    return num_rows*num_cols

if __name__ == "__main__":
    # Test
    crop_tiles(
        img_in_path="data/imgs/mask/F14-NE_ORTO.tif",
        tiles_dir="data/imgs/tiles/test",
        tile_dimension=500,
        tile_overlap=128
    )
