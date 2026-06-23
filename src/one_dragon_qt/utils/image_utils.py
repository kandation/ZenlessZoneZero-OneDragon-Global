from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import Qt, QSize
from typing import TypeVar

# ， QPixmap  QImage
ImageType = TypeVar('ImageType', QPixmap, QImage)


def _scale_image_object_for_high_dpi(
    image_obj: ImageType,
    target_size: QSize,
    pixel_ratio: float,
    aspect_ratio_mode: Qt.AspectRatioMode = Qt.AspectRatioMode.KeepAspectRatio
) -> ImageType:
    """
    Generic implementation for high-DPI scaling of QPixmap or QImage.

    :param image_obj: Original image object (QPixmap or QImage)
    :param target_size: Target logical size
    :param pixel_ratio: Device pixel ratio
    :param aspect_ratio_mode: Aspect ratio mode, default keep aspect ratio
    :return: Processed image object
    """
    if image_obj.isNull():
        return type(image_obj)()

    # See code.
    physical_size = target_size * pixel_ratio

    # scaled
    scaled_obj = image_obj.scaled(
        physical_size,
        aspect_ratio_mode,
        Qt.TransformationMode.SmoothTransformation
    )

    # See code.
    scaled_obj.setDevicePixelRatio(pixel_ratio)

    return scaled_obj


def scale_pixmap_for_high_dpi(
    pixmap: QPixmap,
    target_size: QSize,
    pixel_ratio: float,
    aspect_ratio_mode: Qt.AspectRatioMode = Qt.AspectRatioMode.KeepAspectRatio
) -> QPixmap:
    """
    High-DPI scaling for an existing QPixmap.

    :param pixmap: Original QPixmap object
    :param target_size: Target logical size
    :param pixel_ratio: Device pixel ratio
    :param aspect_ratio_mode: Aspect ratio mode, default keep aspect ratio
    :return: Processed QPixmap
    """
    return _scale_image_object_for_high_dpi(pixmap, target_size, pixel_ratio, aspect_ratio_mode)


def scale_image_for_high_dpi(
    image: QImage,
    target_size: QSize,
    pixel_ratio: float,
    aspect_ratio_mode: Qt.AspectRatioMode = Qt.AspectRatioMode.KeepAspectRatio
) -> QImage:
    """
    High-DPI scaling for an existing QImage.

    :param image: Original QImage object
    :param target_size: Target logical size
    :param pixel_ratio: Device pixel ratio
    :param aspect_ratio_mode: Aspect ratio mode, default keep aspect ratio
    :return: Processed QImage
    """
    return _scale_image_object_for_high_dpi(image, target_size, pixel_ratio, aspect_ratio_mode)
