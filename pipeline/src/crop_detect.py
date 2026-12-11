import os
import csv

from file_utils import (
    load_img_cv2,
    save_img_cv2,
)


def crop_detect(csv_path, out_dir_path):
    with open(csv_path, "r") as f:
        reader = csv.DictReader(f)

        for i, r in enumerate(reader):
            img_path = r["path"]
            img = load_img_cv2(img_path)
            h, w = img.shape[:2]

            xs = [float(r["x1"]), float(r["x2"]), float(r["x3"]), float(r["x4"])]
            ys = [float(r["y1"]), float(r["y2"]), float(r["y3"]), float(r["y4"])]

            # Prevent negative idx or outise the img dimension
            xmin = max(0, int(min(xs)))
            xmax = min(w, int(max(xs)))
            ymin = max(0, int(min(ys)))
            ymax = min(h, int(max(ys)))

            # Prevent size 0
            if xmax <= xmin or ymax <= ymin:
                continue

            img_crop = img[ymin:ymax, xmin:xmax]

            cls_name = r.get("class_name", r.get("cls", "crop"))
            crop_filename = f"crop_{i}_{cls_name}.tif"
            output_path = os.path.join(out_dir_path, crop_filename)
            save_img_cv2(img_crop, output_path)


if __name__ == "__main__":
    # Test
    crop_detect(
        csv_path="data/detections.csv",
        out_dir_path="data/imgs/crop_obb"
    )
