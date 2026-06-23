from functools import cached_property

import cv2
import numpy as np
from cv2.typing import MatLike

from one_dragon.utils import mini_map_angle_utils

TOTAL_VIEW_ANGLE: int = 105  # -
RADIUS_RANGE: tuple[float, float] = (0.2, 0.4)  # See code.


class MiniMapWrapper:

    def __init__(self, rgb: MatLike):
        self.rgb: MatLike = rgb
        self.kernel = np.ones((3, 3), np.uint8)

    @cached_property
    def _yuv_and_channels(self) -> tuple[MatLike, list[MatLike]]:
        yuv = cv2.cvtColor(self.rgb, cv2.COLOR_RGB2YUV)
        channels = cv2.split(yuv)
        return yuv, list(channels)

    @cached_property
    def yuv(self) -> MatLike:
        return self._yuv_and_channels[0]

    @cached_property
    def yuv_y(self) -> MatLike:
        return self._yuv_and_channels[1][0]

    @cached_property
    def yuv_u(self) -> MatLike:
        return self._yuv_and_channels[1][1]

    @cached_property
    def yuv_v(self) -> MatLike:
        return self._yuv_and_channels[1][2]

    @cached_property
    def _hsv_and_channels(self) -> tuple[MatLike, list[MatLike]]:
        hsv = cv2.cvtColor(self.rgb, cv2.COLOR_RGB2HSV)
        channels = cv2.split(hsv)
        return hsv, list(channels)

    @cached_property
    def hsv(self) -> MatLike:
        return self._hsv_and_channels[0]

    @cached_property
    def hsv_h(self) -> MatLike:
        return self._hsv_and_channels[1][0]

    @cached_property
    def hsv_s(self) -> MatLike:
        return self._hsv_and_channels[1][1]

    @cached_property
    def hsv_v(self) -> MatLike:
        return self._hsv_and_channels[1][2]

    @cached_property
    def view_mask(self) -> MatLike:
        """Fan-shaped view area"""
        u = self.yuv_u
        v = self.yuv_v
        u_mask = cv2.inRange(u, np.array([100]), np.array([110]))
        v_mask = cv2.inRange(v, np.array([140]), np.array([150]))
        view_mask = cv2.bitwise_or(u_mask, v_mask)
        # ，。“”。
        view_mask = cv2.morphologyEx(view_mask, cv2.MORPH_CLOSE, self.kernel)
        # （），。“”，。
        view_mask = cv2.morphologyEx(view_mask, cv2.MORPH_OPEN, self.kernel)
        # ，。
        return cv2.GaussianBlur(view_mask, (3, 3), 0)

    @cached_property
    def view_angle(self) -> float:
        """View direction: right = 0, counterclockwise = increase."""
        return mini_map_angle_utils.calculate(view_mask = self.view_mask, view_angle=TOTAL_VIEW_ANGLE, radius_range=RADIUS_RANGE)[0]

    @cached_property
    def road_mask(self) -> MatLike:
        """Road part: central square area"""
        road_mask = cv2.inRange(self.rgb, np.array([0, 0, 0]), np.array([40, 40, 40]))

        rgb_max = np.max(self.rgb, axis=2)
        rgb_min = np.min(self.rgb, axis=2)
        diff_mask = (rgb_max - rgb_min) > 5
        road_mask[diff_mask] = 0

        # See code.
        road_mask = cv2.bitwise_and(road_mask, self.circle_mask)

        # CLAHE
        # clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(3, 3))
        # road_mask = clahe.apply(self.yuv_y)
        # road_mask = cv2.inRange(road_mask, np.array([0]), np.array([30]))

        road_mask = cv2.bitwise_or(road_mask, self.player_mask)
        # ，。“”。
        road_mask = cv2.morphologyEx(road_mask, cv2.MORPH_CLOSE, self.kernel)
        # （），。“”，。
        road_mask = cv2.morphologyEx(road_mask, cv2.MORPH_OPEN, self.kernel)
        return road_mask

    @cached_property
    def player_mask(self) -> MatLike:
        # 1: HSV
        # docstring hsv_color  hsv_diff
        # H: 24 ± 10 => [14, 34]
        # S: 180 ± 90 => [90, 270] -> OpenCV [90, 255]
        # V: 255 ± 80 => [175, 335] -> OpenCV [175, 255]
        lower_bound = np.array([14, 90, 175])
        upper_bound = np.array([34, 255, 255])
        hsv_mask = cv2.inRange(self.hsv, lower_bound, upper_bound)

        # 2:
        # RETR_EXTERNAL:
        # CHAIN_APPROX_SIMPLE: 、，
        contours, _ = cv2.findContours(hsv_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # 3-5:
        filtered_contours = []
        for contour in contours:
            # See code.
            perimeter = cv2.arcLength(contour, True)
            if not (60 <= perimeter <= 70):
                continue

            # See code.
            area = cv2.contourArea(contour)
            if not (240 <= area <= 300):
                continue

            # ，
            filtered_contours.append(contour)

        # 6:
        # See code.
        h, w = self.rgb.shape[:2]
        final_mask = np.zeros((h, w), dtype=np.uint8)

        # ，
        if filtered_contours:
            # （）
            cv2.drawContours(final_mask, filtered_contours, -1, 255, thickness=cv2.FILLED)

        return final_mask

    @cached_property
    def play_mask_found(self) -> bool:
        """
        Returns:
            bool:
        """
        return np.sum(np.where(self.player_mask > 0)) > 50

    @cached_property
    def circle_mask(self) -> MatLike:
        """
        Returns:
            MatLike:
        """
        r = self.rgb.shape[0] // 2
        circle_mask: MatLike = np.zeros((self.rgb.shape[0], self.rgb.shape[1]), dtype=np.uint8)
        cv2.circle(circle_mask, [r, r], r - 7, [255], -1)
        cv2.circle(circle_mask, [207, 189], 50, [0], -1)
        return circle_mask
