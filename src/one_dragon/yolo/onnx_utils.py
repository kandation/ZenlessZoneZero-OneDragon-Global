from typing import Tuple

import cv2
import numpy as np
from cv2.typing import MatLike


def scale_input_image_u(image: MatLike, onnx_input_width: int, onnx_input_height: int) -> Tuple[np.ndarray, int, int]:
    """
    Scale the input image to the model's required dimensions using Ultralytics method.
    Reference: https://github.com/orgs/ultralytics/discussions/6994?sort=new#discussioncomment-8382661
    :param image: Input image in RGB channels.
    :param onnx_input_width: Required width for the ONNX model.
    :param onnx_input_height: Required height for the ONNX model.
    :return: Scaled image in RGB channels.
    """
    img_height, img_width = image.shape[:2]

    # See code.
    min_scale = min(onnx_input_height / img_height, onnx_input_width / img_width)

    # padding
    scale_height = int(round(img_height * min_scale))
    scale_width = int(round(img_width * min_scale))

    # See code.
    if onnx_input_height != img_height or onnx_input_width != img_width:  # See code.
        input_img = np.full(shape=(onnx_input_height, onnx_input_width, 3),
                            fill_value=114, dtype=np.uint8)
        scale_img = cv2.resize(image, (scale_width, scale_height), interpolation=cv2.INTER_LINEAR)
        input_img[0:scale_height, 0:scale_width, :] = scale_img
    else:
        input_img = image

    # See code.
    input_img = input_img / 255.0
    input_img = input_img.transpose(2, 0, 1)
    input_tensor = input_img[np.newaxis, :, :, :].astype(np.float32)

    return input_tensor, scale_height, scale_width
