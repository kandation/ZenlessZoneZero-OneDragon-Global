# coding: utf-8
from typing import Dict, Any, List, TYPE_CHECKING
import cv2
import numpy as np
import time
from one_dragon.base.matcher.match_result import MatchResult
from one_dragon.utils import cv2_utils

if TYPE_CHECKING:
    from one_dragon.base.cv_process.cv_service import CvService


class CvPipelineContext:
    """
    Context for an image processing pipeline
    """
    def __init__(self, source_image: np.ndarray, service: 'CvService | None' = None, debug_mode: bool = True, start_time: float | None = None, timeout: float | None = None):
        self.source_image: np.ndarray = source_image  # ()
        self.service: 'CvService' = service
        self.debug_mode: bool = debug_mode  # See code.
        self.display_image: np.ndarray = source_image.copy()  # UI，
        self.crop_offset: tuple[int, int] = (0, 0)  # display_image  source_image
        self.mask_image: np.ndarray = None  # See code.
        self.contours: List[np.ndarray] = []  # See code.
        self.analysis_results: List[str] = []  # See code.
        self.match_result: MatchResult = None
        self.ocr_result = None  # OcrResult from ocr step
        self.step_execution_times: list[tuple[str, float]] = []
        self.total_execution_time: float = 0.0
        self.error_str: str = None  # See code.
        self.success: bool = True  # See code.

        # See code.
        self.start_time: float = start_time if start_time is not None else time.time()
        self.timeout: float = timeout  # （），None

    @property
    def is_success(self) -> bool:
        """
        Determine if the pipeline executed successfully.
        :return:
        """
        return self.error_str is None and self.success

    @property
    def od_ctx(self) -> 'OneDragonContext':
        """
        service
        :return:
        """
        return self.service.od_ctx if self.service else None

    @property
    def template_loader(self):
        return self.service.template_loader if self.service else None

    @property
    def ocr(self):
        return self.service.ocr if self.service else None

    def check_timeout(self) -> bool:
        """
        Check if timeout has occurred.
        :return: True if timed out, False if not.
        """
        if self.timeout is None:
            return False
        return time.time() - self.start_time > self.timeout

    def get_absolute_rects(self) -> List[tuple[int, int, int, int]]:
        """
        Get the absolute coordinate rectangles for all contours (x1, y1, x2, y2 format).
        Returns:
            List of absolute coordinates for contours, each element in (x1, y1, x2, y2) format.
        """
        rects = []
        for contour in self.contours:
            x, y, w, h = cv2.boundingRect(contour)
            # See code.
            x1 = x + self.crop_offset[0]
            y1 = y + self.crop_offset[1]
            x2 = x1 + w
            y2 = y1 + h
            rects.append((x1, y1, x2, y2))
        return rects

    def get_absolute_rect_pairs(self) -> List[tuple[np.ndarray, tuple[int, int, int, int]]]:
        """
        Get pairs of contours and their absolute coordinate rectangles (x1, y1, x2, y2 format).
        Returns:
            List of (contour, (x1, y1, x2, y2)) pairs.
        """
        pairs = []
        for contour in self.contours:
            x, y, w, h = cv2.boundingRect(contour)
            # See code.
            x1 = x + self.crop_offset[0]
            y1 = y + self.crop_offset[1]
            x2 = x1 + w
            y2 = y1 + h
            pairs.append((contour, (x1, y1, x2, y2)))
        return pairs

    def format_absolute_rect_xywh(self, x: int, y: int, w: int, h: int) -> str:
        """
        Format relative rectangle coordinates into xywh absolute coordinate string.
        Args:
            x: Relative X coordinate.
            y: Relative Y coordinate.
            w: Width.
            h: Height.

        Returns:
            String representation of absolute rectangle coordinates, e.g., "(100, 200, 50, 30)" representing (x, y, w, h).
        """
        abs_x = x + self.crop_offset[0]
        abs_y = y + self.crop_offset[1]
        return f"({abs_x}, {abs_y}, {w}, {h})"

    def format_absolute_rect_xyxy(self, x: int, y: int, w: int, h: int) -> str:
        """
        Format relative rectangle coordinates into xyxy absolute coordinate string.
        Args:
            x: Relative X coordinate.
            y: Relative Y coordinate.
            w: Width.
            h: Height.

        Returns:
            String representation of absolute rectangle coordinates, e.g., "(100, 200, 150, 230)" representing (x1, y1, x2, y2).
        """
        x1 = x + self.crop_offset[0]
        y1 = y + self.crop_offset[1]
        x2 = x1 + w
        y2 = y1 + h
        return f"({x1}, {y1}, {x2}, {y2})"


class CvStep:
    """
    Base class for all image processing steps
    """

    def __init__(self, name: str):
        self.name = name
        self.params: Dict[str, Any] = {}
        self._init_params()

    def _init_params(self):
        """
        Initialize parameters with default values
        """
        param_defs = self.get_params()
        for param_name, definition in param_defs.items():
            self.params[param_name] = definition.get('default')

    def get_params(self) -> Dict[str, Any]:
        """
        Get all adjustable parameters and their definitions for this step.
        :return:
        """
        return {}

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert step to serializable dictionary
        """
        # params ，
        params_copy = {}
        for key, value in self.params.items():
            if isinstance(value, tuple):
                params_copy[key] = list(value)
            else:
                params_copy[key] = value

        return {
            'step': self.name,
            'params': params_copy
        }

    def update_from_dict(self, data: Dict[str, Any]):
        """
        Update step parameters from dictionary
        """
        param_defs = self.get_params()
        params_data = data.get('params', {})
        for param_name, value in params_data.items():
            if param_name in param_defs:
                # ，，
                if param_defs[param_name].get('type') == 'tuple_int' and isinstance(value, list):
                    self.params[param_name] = tuple(value)
                else:
                    self.params[param_name] = value

    def get_description(self) -> str:
        """
        Get the detailed description of this step.
        :return:
        """
        return ""

    def execute(self, context: CvPipelineContext, **kwargs):
        """
        :param context:
        """
        # ，
        run_params = {**self.params, **kwargs}
        self._execute(context, **run_params)

    def _execute(self, context: CvPipelineContext, **kwargs):
        """
        Execution method to be overridden by subclasses
        """
        pass

    def _crop_image_and_update_context(self, context: CvPipelineContext, rect, operation_name: str):
        """
        A unified cropping method that crops and updates coordinate offsets in the context.
        :param context: Pipeline context.
        :param rect: Cropping region.
        :param operation_name: Operation name for logging.
        """
        if rect is None:
            context.error_str = f"错误: {operation_name} 的裁剪区域为空"
            context.success = False
            return

        context.display_image = cv2_utils.crop_image_only(context.display_image, rect)

        # See code.
        context.crop_offset = (context.crop_offset[0] + rect.x1, context.crop_offset[1] + rect.y1)

        context.analysis_results.append(f"已执行 {operation_name}，区域: {rect}，当前总偏移: {context.crop_offset}")
