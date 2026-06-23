# coding: utf-8
from typing import Dict, Any
import cv2
from one_dragon.base.cv_process.cv_step import CvStep, CvPipelineContext
from one_dragon.utils import gpu_executor


class CvStepOcr(CvStep):

    def __init__(self):
        super().__init__('OCR识别')

    def get_params(self) -> Dict[str, Any]:
        return {
            'draw_text_box': {'type': 'bool', 'default': True, 'label': '绘制识别结果', 'tooltip': '是否在调试图像上绘制OCR识别出的文本框和内容。'},
            # 'override_settings': {'type': 'bool', 'default': False, 'label': '', 'tooltip': '[] OCR。，。'},

            # OnnxOcrMatcher  ocr_options
            # 'use_gpu': {'type': 'bool', 'default': False, 'label': 'GPU', 'tooltip': 'GPU。，。'},
            # 'use_angle_cls': {'type': 'bool', 'default': False, 'label': '', 'tooltip': '180。，。'},
            # 'det_limit_side_len': {'type': 'float', 'default': 960.0, 'range': (100.0, 2000.0), 'label': '', 'tooltip': 'OCR。，。'},
            # 'det_db_thresh': {'type': 'float', 'default': 0.3, 'range': (0.0, 1.0), 'label': '-', 'tooltip': '。。'},
            # 'det_db_box_thresh': {'type': 'float', 'default': 0.6, 'range': (0.0, 1.0), 'label': '-', 'tooltip': '。，。'},
            # 'det_db_unclip_ratio': {'type': 'float', 'default': 1.5, 'range': (1.0, 4.0), 'label': '-', 'tooltip': '。，。'},
            # 'rec_batch_num': {'type': 'int', 'default': 6, 'range': (1, 32), 'label': '-', 'tooltip': '。GPU，。'},
            # 'max_text_length': {'type': 'int', 'default': 25, 'range': (5, 50), 'label': '-', 'tooltip': '。'},
            # 'drop_score': {'type': 'float', 'default': 0.5, 'range': (0.0, 1.0), 'label': '-', 'tooltip': '。'},
            # 'cls_thresh': {'type': 'float', 'default': 0.9, 'range': (0.0, 1.0), 'label': '-', 'tooltip': '（0180）。'},
        }

    def get_description(self) -> str:
        return "对当前图像进行OCR识别。可临时覆盖全局OCR设置。"

    def _execute(self, context: CvPipelineContext,
                 draw_text_box: bool = True,
                 # override_settings: bool = False,
                 # OCR options
                 # use_gpu: bool = False,
                 # use_angle_cls: bool = False,
                 # det_limit_side_len: float = 960.0,
                 # det_db_thresh: float = 0.3,
                 # det_db_box_thresh: float = 0.6,
                 # det_db_unclip_ratio: float = 1.5,
                 # rec_batch_num: int = 6,
                 # max_text_length: int = 25,
                 # drop_score: float = 0.5,
                 # cls_thresh: float = 0.9,
                 ):
        if context.ocr is None:
            context.analysis_results.append("错误: OCR 功能未初始化")
            return

        # if override_settings:
        # #
        #     new_options = {
        #         'use_gpu': use_gpu,
        #         'use_angle_cls': use_angle_cls,
        #         'det_limit_side_len': det_limit_side_len,
        #         'det_db_thresh': det_db_thresh,
        #         'det_db_box_thresh': det_db_box_thresh,
        #         'det_db_unclip_ratio': det_db_unclip_ratio,
        #         'rec_batch_num': rec_batch_num,
        #         'max_text_length': max_text_length,
        #         'drop_score': drop_score,
        #         'cls_thresh': cls_thresh,
        #     }
        # context.analysis_results.append(f"OCR: {new_options}")
        #     context.ocr.update_options(new_options)

        # OCR
        if context.ocr.is_use_gpu():
            f = gpu_executor.submit(context.ocr.run_ocr, image=context.display_image)
            ocr_results = f.result()
        else:
            ocr_results = context.ocr.run_ocr(context.display_image)
        context.ocr_result = ocr_results
        if not ocr_results:
            context.success = False
        context.analysis_results.append(f"OCR 识别到 {len(ocr_results)} 个文本项:")

        # See code.
        display_with_ocr = context.display_image.copy()
        for text, match_list in ocr_results.items():
            for match in match_list:
                context.analysis_results.append(f"  - '{match.data}' (置信度: {match.confidence:.2f}) at {match.rect}")
                if context.debug_mode and draw_text_box:
                    cv2.rectangle(display_with_ocr, (match.rect.x1, match.rect.y1), (match.rect.x2, match.rect.y2), (255, 0, 255), 2)
        context.display_image = display_with_ocr
