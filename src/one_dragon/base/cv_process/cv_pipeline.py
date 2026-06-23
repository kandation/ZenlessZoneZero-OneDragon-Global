# coding: utf-8
from typing import List, TYPE_CHECKING
import numpy as np
import time
from one_dragon.base.cv_process.cv_step import CvStep, CvPipelineContext

if TYPE_CHECKING:
    from one_dragon.base.cv_process.cv_service import CvService


class CvPipeline:
    """
    An image processing pipeline
    """

    def __init__(self):
        self.steps: List[CvStep] = []

    def execute(self, source_image: np.ndarray, service: 'CvService | None' = None, debug_mode: bool = True, start_time: float | None = None, timeout: float | None = None) -> CvPipelineContext:
        """
        Execute all steps in the pipeline sequentially and record timing.
        :param source_image: Original input image
        :param service: Reference to CvService
        :param debug_mode: Whether debug mode is enabled
        :param start_time: Time when pipeline execution started
        :param timeout: Allowed execution time in seconds, None for no limit
        :return: Context containing all results
        """
        context = CvPipelineContext(source_image, service=service, debug_mode=debug_mode, start_time=start_time, timeout=timeout)
        pipeline_start_time = context.start_time  # context

        for _, step in enumerate(self.steps):
            # See code.
            if context.check_timeout():
                context.error_str = f"流水线执行超时 (限制 {context.timeout} 秒)"
                context.success = False
                break  # See code.

            step_start_time = time.time()
            step.execute(context)
            step_end_time = time.time()
            execution_time_ms = (step_end_time - step_start_time) * 1000
            context.step_execution_times.append((step.name, execution_time_ms))

        pipeline_end_time = time.time()
        context.total_execution_time = (pipeline_end_time - pipeline_start_time) * 1000
        return context
