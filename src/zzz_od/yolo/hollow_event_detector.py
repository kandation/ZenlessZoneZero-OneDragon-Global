from one_dragon.utils import yolo_config_utils
from one_dragon.yolo.yolo_utils import get_github_model_download_url
from one_dragon.yolo.yolov8_onnx_det import Yolov8Detector
from zzz_od.config.model_config import YOLO_RELEASE_TAG


class HollowEventDetector(Yolov8Detector):

    def __init__(self,
                 model_name: str = 'yolov8s-736-hollow-zero-event-0126',
                 backup_model_name: str = 'yolov8s-736-hollow-zero-event-0126',
                 gh_proxy: bool = True,
                 gh_proxy_url: str | None = None,
                 personal_proxy: str | None = None,
                 gpu: bool = False,
                 keep_result_seconds: float = 2
                 ):
        """
        YOLO  https://github.com/ibaiGorordo/ONNX-YOLOv8-Object-Detection
        :param model_name:  
        :param model_parent_dir_path: 
        :param gpu: GPU
        :param keep_result_seconds:
        """
        Yolov8Detector.__init__(
            self,
            model_name=model_name,
            backup_model_name=backup_model_name,
            model_parent_dir_path=yolo_config_utils.get_model_category_dir('hollow_zero_event'),
            model_download_url=get_github_model_download_url(YOLO_RELEASE_TAG),
            gh_proxy=gh_proxy,
            gh_proxy_url=gh_proxy_url,
            personal_proxy=personal_proxy,
            gpu=gpu,
            keep_result_seconds=keep_result_seconds
        )
