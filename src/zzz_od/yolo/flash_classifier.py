import os
from typing import Optional

from one_dragon.yolo.yolo_utils import ZZZ_MODEL_DOWNLOAD_URL
from one_dragon.yolo.yolov8_onnx_cls import Yolov8Classifier


class FlashClassifier(Yolov8Classifier):

    def __init__(
            self,
            model_name: str = 'yolov8n-640-flash-20250906',
            backup_model_name: str = 'yolov8n-640-flash-20250622',
            model_parent_dir_path: Optional[str] = os.path.abspath(__file__),  # See code.
            gh_proxy: bool = True,
            gh_proxy_url: Optional[str] = None,
            personal_proxy: Optional[str] = None,
            gpu: bool = False,
            keep_result_seconds: float = 2
    ):
        """
        :param model_name:  
        :param model_parent_dir_path: 
        :param gpu: GPU
        :param keep_result_seconds:
        """
        Yolov8Classifier.__init__(
            self,
            model_name=model_name,
            backup_model_name=backup_model_name,
            model_parent_dir_path=model_parent_dir_path,
            model_download_url=ZZZ_MODEL_DOWNLOAD_URL,
            gh_proxy=gh_proxy,
            gh_proxy_url=gh_proxy_url,
            personal_proxy=personal_proxy,
            gpu=gpu,
            keep_result_seconds=keep_result_seconds
        )


def __debug():
    from one_dragon.utils import os_utils
    flash_classifier = FlashClassifier(
        model_parent_dir_path=os_utils.get_path_under_work_dir('assets', 'models', 'flash_classifier')
    )
    from one_dragon.utils import debug_utils
    result = flash_classifier.run(debug_utils.get_debug_image('_1750517690304'))
    print(result.class_idx)


if __name__ == '__main__':
    __debug()
