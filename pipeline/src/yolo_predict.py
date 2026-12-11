import math

from ultralytics import YOLO

from file_utils import write_list_dict_csv


FIELDNAMES = [
    "x1", "y1", "x2", "y2", "x3", "y3", "x4", "y4",
    "conf", "direction", "class_id", "class_name",
    "path",
]


def create_res_list_csv(results):
    list_dict = []
    for r in results:
        points  = r.obb.xyxyxyxy.cpu().numpy().reshape(-1, 8)
        confs   = r.obb.conf.cpu().numpy()
        classes = r.obb.cls.cpu().numpy()

        for p, conf, cl in zip(points, confs, classes):
            class_id = int(cl)
            class_name = r.names[class_id]

            dx = p[2] - p[0]
            dy = p[3] - p[1]
            direction = math.atan2(dy, dx) % (2*math.pi)

            list_dict.append({
                FIELDNAMES[0]:  round(p[0], 1),
                FIELDNAMES[1]:  round(p[1], 1),
                FIELDNAMES[2]:  round(p[2], 1),
                FIELDNAMES[3]:  round(p[3], 1),
                FIELDNAMES[4]:  round(p[4], 1),
                FIELDNAMES[5]:  round(p[5], 1),
                FIELDNAMES[6]:  round(p[6], 1),
                FIELDNAMES[7]:  round(p[7], 1),
                FIELDNAMES[8]:  round(float(conf), 2),
                FIELDNAMES[9]:  round(direction, 4),
                FIELDNAMES[10]: class_id,
                FIELDNAMES[11]: class_name,
                FIELDNAMES[12]: r.path,
            })

    return list_dict

def yolo_predict(yolo_model, detect_params, list_img_path, output_csv_path, show=False):

    # Load model
    model = YOLO(yolo_model)

    # Run inference
    results = model.predict(list_img_path, **detect_params)

    # Display results
    if show:
        for r in results:
            r.show()

    # Save results
    list_dict_res = create_res_list_csv(results)
    write_list_dict_csv(list_dict_res, FIELDNAMES, output_csv_path)


if __name__ == "__main__":
    # Test
    yolo_predict(
        yolo_model="runs/obb/train/model_y26n_v0e100i256/weights/best.pt",
        detect_params={
            'conf':         0.10,
            'agnostic_nms': True,
            'iou':          0.55,
            # 'save_txt':     True,
        },
        list_img_path=['data/dataset/annotation/F14-NE_ORTO_13_18.tif'],
        output_csv_path="obb.csv",
    )
