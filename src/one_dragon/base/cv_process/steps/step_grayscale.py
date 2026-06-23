# coding: utf-8
import cv2
from one_dragon.base.cv_process.cv_step import CvStep, CvPipelineContext


class CvStepGrayscale(CvStep):

    def __init__(self):
        super().__init__('灰度化')

    def get_description(self) -> str:
        return "将彩色图像转换为灰度图像，消除颜色信息，是后续处理步骤（如二值化）的前提。"

    def _execute(self, context: CvPipelineContext, **kwargs):
        if len(context.display_image.shape) == 3:  # See code.
            gray_image = cv2.cvtColor(context.display_image, cv2.COLOR_RGB2GRAY)
            # ，3
            context.display_image = cv2.cvtColor(gray_image, cv2.COLOR_GRAY2RGB)
            context.mask_image = gray_image  # mask，
            context.analysis_results.append("图像已转换为灰度")
        else:
            context.analysis_results.append("图像已经是灰度图，跳过灰度化")
