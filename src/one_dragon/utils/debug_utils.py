import io
import os
import time
from functools import lru_cache
from typing import Optional

import cv2
import win32clipboard
import win32con
from cv2.typing import MatLike
from PIL import Image

from one_dragon.utils import cv2_utils, os_utils
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log


@lru_cache
def get_debug_dir_path() -> str:
    return os_utils.get_path_under_work_dir('.debug')


@lru_cache()
def get_debug_image_dir_path() -> str:
    return os_utils.get_path_under_work_dir('.debug', 'images')


def get_debug_image_path(filename, suffix: str = '.png') -> str:
    return os.path.join(get_debug_image_dir_path(), filename + suffix)


def get_debug_image(filename, suffix: str = '.png') -> MatLike:
    return cv2_utils.read_image(get_debug_image_path(filename, suffix))


def copy_image_to_clipboard(image) -> bool:
    """Copy image to clipboard"""
    try:
        pil_image = Image.fromarray(image)
        with io.BytesIO() as output:
            pil_image.save(output, "BMP")
            data = output.getvalue()[14:]  # BMP，DIB

        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32con.CF_DIB, data)
            log.debug(*log_nt('Image copied to clipboard'))
            return True
        finally:
            win32clipboard.CloseClipboard()
    except Exception as e:
        log.error(*log_nt('Cannot copy image to clipboard: %(p0)s', p0=e))
        return False


def save_debug_image(image, file_name: Optional[str] = None, prefix: str = '', copy_screenshot: bool = False) -> str:
    """Save debug image to file, optionally copy to clipboard simultaneously"""
    if file_name is None:
        file_name = '%s_%d' % (prefix, round(time.time() * 1000))
    path = get_debug_image_path(file_name)
    log.debug(*log_nt('Temporary image saved %(p0)s', p0=path))

    bgr_image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    cv2.imwrite(path, bgr_image)

    if copy_screenshot:
        copy_image_to_clipboard(image)

    return file_name
