import cv2
from cv2.typing import MatLike

from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.matcher.match_result import MatchResult, MatchResultList
from one_dragon.base.screen.template_info import TemplateInfo
from one_dragon.base.screen.template_loader import TemplateLoader
from one_dragon.utils import cv2_utils
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log


class TemplateMatcher:

    def __init__(self, template_loader: TemplateLoader):
        self.template_loader: TemplateLoader = template_loader
        self.overlay_debug_bus = None

    def match_template(self, source: MatLike,
                       template_sub_dir: str,
                       template_id: str,
                       template_type: str = 'raw',
                       threshold: float = 0.5,
                       mask: MatLike | None = None,
                       ignore_template_mask: bool = False,
                       only_best: bool = True,
                       ignore_inf: bool = True) -> MatchResultList:
        """
        :param source: 
        :param template_sub_dir: 
        :param template_id: id
        :param template_type: 
        :param threshold: 
        :param mask:  
        :param ignore_template_mask: 
        :param only_best: 
        :param ignore_inf: 
        :return:
        """
        template: TemplateInfo = self.template_loader.get_template(template_sub_dir, template_id)
        if template is None:
            log.error(*log_pt('Template not loaded %(p0)s', template_id))
            return MatchResultList()

        mask_usage: MatLike | None = None
        if not ignore_template_mask:
            mask_usage = cv2.bitwise_or(mask_usage, template.mask) if mask_usage is not None else template.mask
        if mask is not None:
            mask_usage = cv2.bitwise_or(mask_usage, mask) if mask_usage is not None else mask
        result = cv2_utils.match_template(source, template.get_image(template_type), threshold, mask=mask_usage,
                                          only_best=only_best, ignore_inf=ignore_inf)
        self._emit_overlay_vision(template_sub_dir, template_id, result)
        return result

    def match_one_by_feature(self, source: MatLike,
                             template_sub_dir: str,
                             template_id: str,
                             source_mask: MatLike | None = None,
                             knn_distance_percent: float = 0.7
                             ) -> MatchResult | None:
        """
        @param source:
        @param template_sub_dir:
        @param template_id:
        @param source_mask:
        @param knn_distance_percent: 
        @return:
        """
        source_kps, source_desc = cv2_utils.feature_detect_and_compute(source, source_mask)
        template = self.template_loader.get_template(template_sub_dir, template_id)
        if template is None:
            return None
        template_kps, template_desc = template.features

        return cv2_utils.feature_match_for_one(
            source_kps, source_desc,
            template_kps, template_desc,
            template_width=template.raw.shape[1], template_height=template.raw.shape[0],
            source_mask=source_mask,
            knn_distance_percent=knn_distance_percent
        )

    def match_template_binary(self, source: MatLike,
                              template_sub_dir: str,
                              template_id: str,
                              threshold: float = 0.5,
                              binary_threshold: int = 127,
                              mask: MatLike | None = None,
                              ignore_template_mask: bool = False,
                              only_best: bool = True,
                              ignore_inf: bool = True) -> MatchResultList:
        """
        Use binarized image for template matching
        :param source: Source image
        :param template_sub_dir: Subdirectory of the template
        :param template_id: Template ID
        :param threshold: Matching threshold
        :param binary_threshold: Binarization threshold, default 127
        :param mask: Additional mask to superimpose with the template mask
        :param ignore_template_mask: Whether to ignore the template's own mask
        :param only_best: Only return the best result
        :param ignore_inf: Whether to ignore infinite results
        :return: All matching results
        """
        template: TemplateInfo = self.template_loader.get_template(template_sub_dir, template_id)
        if template is None:
            log.error(*log_pt('Template not loaded %(p0)s', template_id))
            return MatchResultList()

        # See code.
        source_binary = cv2_utils.to_binary(source, threshold=binary_threshold)
        template_binary = cv2_utils.to_binary(template.raw, threshold=binary_threshold)

        # See code.
        mask_usage: MatLike | None = None
        if not ignore_template_mask and template.mask is not None:
            mask_usage = template.mask
        if mask is not None:
            mask_usage = cv2.bitwise_or(mask_usage, mask) if mask_usage is not None else mask

        # See code.
        result = cv2_utils.match_template(
            source_binary,
            template_binary,
            threshold,
            mask=mask_usage,
            only_best=only_best,
            ignore_inf=ignore_inf
        )
        self._emit_overlay_vision(template_sub_dir, template_id, result)
        return result

    def crop_and_match_template(
            self,
            source: MatLike,
            rect: Rect,
            template_sub_dir: str,
            template_id: str,
            **kwargs,
    ) -> MatchResultList:
        """
        overlay 
        :param source: 
        :param rect: 
        :param template_sub_dir: 
        :param template_id: id
        :param kwargs:  match_template
        """
        part = cv2_utils.crop_image_only(source, rect)
        bus = getattr(self, 'overlay_debug_bus', None)
        if bus is not None:
            bus.set_crop_offset(rect.x1, rect.y1)
        try:
            result = self.match_template(part, template_sub_dir, template_id, **kwargs)
        finally:
            if bus is not None:
                bus.reset_crop_offset()
        return result

    def crop_and_match_template_binary(
            self,
            source: MatLike,
            rect: Rect,
            template_sub_dir: str,
            template_id: str,
            **kwargs,
    ) -> MatchResultList:
        """
        overlay 
        :param source: 
        :param rect: 
        :param template_sub_dir: 
        :param template_id: id
        :param kwargs:  match_template_binary
        """
        part = cv2_utils.crop_image_only(source, rect)
        bus = getattr(self, 'overlay_debug_bus', None)
        if bus is not None:
            bus.set_crop_offset(rect.x1, rect.y1)
        try:
            result = self.match_template_binary(part, template_sub_dir, template_id, **kwargs)
        finally:
            if bus is not None:
                bus.reset_crop_offset()
        return result

    def _emit_overlay_vision(
        self,
        template_sub_dir: str,
        template_id: str,
        result: MatchResultList,
    ) -> None:
        bus = getattr(self, "overlay_debug_bus", None)
        if bus is None or result is None or len(result.arr) == 0:
            return

        try:
            from one_dragon.base.operation.overlay_debug_bus import VisionDrawItem
        except Exception:
            return

        offset_x, offset_y = bus.crop_offset
        for match in result.arr[:20]:
            bus.add_vision(
                VisionDrawItem(
                    source="template",
                    label=f"{template_sub_dir}/{template_id}",
                    x1=match.x + offset_x,
                    y1=match.y + offset_y,
                    x2=match.x + match.w + offset_x,
                    y2=match.y + match.h + offset_y,
                    score=match.confidence,
                    color="#ffc14f",
                    ttl_seconds=1.8,
                )
            )
