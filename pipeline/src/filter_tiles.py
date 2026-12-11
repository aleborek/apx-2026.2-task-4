import os
import shutil

import cv2
import numpy as np

from file_utils import load_img_cv2


def filter_tiles(in_dir_path, out_dir_path, mask_color, mask_max_pct):
    os.makedirs(out_dir_path, exist_ok=True)

    list_files = os.listdir(in_dir_path)
    num_tiles_filter = 0

    for f in list_files:
        tile_path = os.path.join(in_dir_path, f)
        tile = load_img_cv2(tile_path, cv2.IMREAD_GRAYSCALE)

        match_pixels = np.sum(tile == mask_color)
        match_pct = 100 * match_pixels/tile.size

        if match_pct <= mask_max_pct:
            output_path = os.path.join(out_dir_path, f)
            shutil.copy(tile_path, output_path)
            num_tiles_filter += 1

    return num_tiles_filter

if __name__ == "__main__":
    # Test
    filter_tiles(
        in_dir_path="data/imgs/tiles/F14-NE_ORTO",
        out_dir_path="data/imgs/tiles_filter/F14-NE_ORTO",
        mask_color=1,
        mask_max_pct=95
    )
