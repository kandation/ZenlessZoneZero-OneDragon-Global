import re
import time
from typing import List, Tuple, Any

import cv2
from cv2.typing import MatLike

from one_dragon.base.cv_process.cv_pipeline import CvPipelineContext
from one_dragon.utils import str_utils
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from zzz_od.context.zzz_context import ZContext
from zzz_od.game_data.target_state import DetectionTask, TargetStateDef, TargetCheckWay


class TargetStateChecker:
    """
    A fully data-driven generic target state checker
    """

    def __init__(self, ctx: ZContext):
        """
        :param ctx:
        """
        self.ctx: ZContext = ctx
        self._check_way_handlers = {
            TargetCheckWay.CONTOUR_COUNT_IN_RANGE: self._check_contour_count,
            TargetCheckWay.OCR_RESULT_AS_NUMBER: self._check_ocr_as_number,
            TargetCheckWay.OCR_TEXT_CONTAINS: self._check_ocr_text_contains,
            TargetCheckWay.OCR_TEXT_SIMILARITY: self._check_ocr_text_similarity,
            TargetCheckWay.MAP_CONTOUR_LENGTH_TO_PERCENT: self._check_map_contour_length_to_percent,
        }

    def run_task(self, screen: MatLike, task: DetectionTask, debug_mode: bool = False) -> Tuple[CvPipelineContext, List[Tuple[str, Any]]]:
        """
        Run a detection task group and return all interpreted states.
        :param screen: screenshot
        :param task: definition of the detection task group
        :param debug_mode: whether to enable debug mode of the CV pipeline
        :return: CV result context, list of state tuples (state_name, result)
        """
        # See code.
        start_time = time.time()

        # 1. CV，1
        cv_result = self.ctx.cv_service.run_pipeline(
            task.pipeline_name,
            screen,
            debug_mode=debug_mode,
            start_time=start_time,
            timeout=1.0  # 1
        )

        # 2.
        results = []
        for state_def in task.state_definitions:
            interpreted_value = self._interpret_result(cv_result, state_def)
            results.append((state_def.state_name, interpreted_value))

        return cv_result, results

    def _interpret_result(self, cv_result: CvPipelineContext, state_def: TargetStateDef) -> Any:
        """
        Interpret a CV result according to a single state definition.
        Now returns True, (True, value), False, or None
        """
        if cv_result is None or not cv_result.is_success:
            # CV，
            return None if state_def.clear_on_miss else False

        handler = self._check_way_handlers.get(state_def.check_way)
        if handler:
            # start_time
            return handler(cv_result, state_def, cv_result.start_time)
        else:
            log.debug(*log_pt('Unknown TargetCheckWay: %(p0)s for state %(p1)s', state_def.check_way, state_def.state_name))
            return False # check_way

    def _check_contour_count(self, cv_result: CvPipelineContext, state_def: TargetStateDef, _start_time: float) -> bool | None:
        """
        CONTOUR_COUNT_IN_RANGE
        """
        # :
        if cv_result.check_timeout():
            return None  # None，

        params = state_def.check_params
        count = len(cv_result.contours)
        min_count = params.get('min_count', 0)
        max_count = params.get('max_count', 999)
        if min_count <= count <= max_count:
            return True
        else:
            return None if state_def.clear_on_miss else False

    def _check_ocr_as_number(self, cv_result: CvPipelineContext, state_def: TargetStateDef, _start_time: float) -> tuple | bool | None:
        """
        OCR_RESULT_AS_NUMBER
        """
        # :
        if cv_result.check_timeout():
            return None  # None，

        try:
            # dictOcrResult
            ocr_text = "".join(cv_result.ocr_result.keys()) if isinstance(cv_result.ocr_result,
                                                                          dict) else cv_result.ocr_result.get_text()
            match = re.search(r'\d+', ocr_text)
            if match:
                return True, int(match.group(0))
        except (ValueError, TypeError, AttributeError):
            pass  # See code.

        # OCR_RESULT_AS_NUMBER，，clear_on_miss
        return None if state_def.clear_on_miss else False

    def _check_ocr_text_contains(self, cv_result: CvPipelineContext, state_def: TargetStateDef, _start_time: float) -> bool | None:
        """
        OCR_TEXT_CONTAINS
        """
        # :
        if cv_result.check_timeout():
            return None  # None，

        params = state_def.check_params
        try:
            # dictOcrResult
            ocr_text = "".join(cv_result.ocr_result.keys()) if isinstance(cv_result.ocr_result,
                                                                          dict) else cv_result.ocr_result.get_text()
            if not ocr_text: # See code.
                return None if state_def.clear_on_miss else False

            contains = params.get('contains', [])
            if isinstance(contains, str):
                contains = [contains]

            mode = params.get('mode', 'any')
            case_sensitive = params.get('case_sensitive', False)
            exclude = params.get('exclude', [])
            if isinstance(exclude, str):
                exclude = [exclude]

            # See code.
            processed_ocr_text = ocr_text
            if not case_sensitive:
                processed_ocr_text = ocr_text.lower()
                processed_contains = [c.lower() for c in contains]
                processed_exclude = [e.lower() for e in exclude]
            else:
                processed_contains = contains
                processed_exclude = exclude

            # See code.
            for ex_text in processed_exclude:
                if ex_text in processed_ocr_text:
                    return None if state_def.clear_on_miss else False

            # See code.
            found = False
            if mode == 'any':
                if any(c_text in processed_ocr_text for c_text in processed_contains):
                    found = True
            elif mode == 'all':
                if all(c_text in processed_ocr_text for c_text in processed_contains):
                    found = True

            if found:
                return True

            # ，
            return None if state_def.clear_on_miss else False

        except (ValueError, TypeError, AttributeError):
            # See code.
            return None if state_def.clear_on_miss else False

    def _check_map_contour_length_to_percent(self, cv_result: CvPipelineContext, state_def: TargetStateDef, _start_time: float) -> tuple | bool | None:
        """
        Handle MAP_CONTOUR_LENGTH_TO_PERCENT (final logic)
        Calculate the ratio of the outline's bounding rectangle width to the mask image width
        """
        # :
        if cv_result.check_timeout():
            return None  # None，

        # 1.
        if not cv_result.contours:
            log.debug(*log_pt('Status %(p0)s: Contour not found', state_def.state_name))
            return None if state_def.clear_on_miss else False

        if cv_result.mask_image is None:
            log.warn(f"状态 {state_def.state_name} 需要CV流水线提供 mask_image 输出，但未找到。")
            return None if state_def.clear_on_miss else False

        # 2.
        contour_index = state_def.check_params.get('contour_index', 0)
        if len(cv_result.contours) <= contour_index:
            log.debug(*log_pt('Status %(p0)s: Contour index %(p1)s out of bounds (total %(p2)s contours)', state_def.state_name, contour_index, len(cv_result.contours)))
            return None if state_def.clear_on_miss else False

        # 3.
        try:
            contour = cv_result.contours[contour_index]
            mask_width = cv_result.mask_image.shape[1]

            if mask_width == 0:
                log.debug(*log_pt('Status %(p0)s: Mask width is 0', state_def.state_name))
                return None if state_def.clear_on_miss else False

            # 【】: ，
            _x, _y, w, _h = cv2.boundingRect(contour)
            contour_width = w

            ratio = min(contour_width, mask_width) / mask_width

            result_percent = int(ratio * 100)

            return True, result_percent

        except (ValueError, TypeError, AttributeError) as e:
            log.exception(*log_pt('Error computing contour width to mask width ratio: %(p0)s', e))
            return None if state_def.clear_on_miss else False

    def _check_ocr_text_similarity(self, cv_result: CvPipelineContext, state_def: TargetStateDef, _start_time: float) -> bool | None:
        """
        OCR_TEXT_SIMILARITY
        """
        # :
        if cv_result.check_timeout():
            return None  # None，

        params = state_def.check_params
        try:
            # dictOcrResult
            ocr_text = "".join(cv_result.ocr_result.keys()) if isinstance(cv_result.ocr_result,
                                                                          dict) else cv_result.ocr_result.get_text()
            if not ocr_text:
                return None if state_def.clear_on_miss else False

            expected_texts = params.get('expected_texts', [])
            if isinstance(expected_texts, str):
                expected_texts = [expected_texts]

            threshold = params.get('threshold', 0.5)

            # ，OCR，OCR
            # See code.
            best_match, score = str_utils.find_best_match_by_similarity(ocr_text, expected_texts, threshold)
            log.debug(*log_pt("Status %(p0)s: OCR text='%(p1)s', candidates='%(p2)s', best match='%(p3)s', score=%(p4)s (threshold %(p5)s)", state_def.state_name, ocr_text, expected_texts, best_match, score, threshold))

            if best_match is not None:
                return True
            else:
                return None if state_def.clear_on_miss else False

        except (ValueError, TypeError, AttributeError):
            # See code.
            return None if state_def.clear_on_miss else False
