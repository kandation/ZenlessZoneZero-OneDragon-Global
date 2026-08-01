import cv2
import numpy as np
import os
import shutil
from cv2.typing import MatLike
from enum import Enum
from functools import lru_cache
from typing import List, Optional, Tuple

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.config.yaml_operator import YamlOperator
from one_dragon.base.geometry.point import Point
from one_dragon.base.geometry.rectangle import Rect
from one_dragon.utils import os_utils, cal_utils, cv2_utils
from one_dragon.utils.i18_utils import gt

TEMPLATE_RAW_FILE_NAME = 'raw.png'
TEMPLATE_MASK_FILE_NAME = 'mask.png'
TEMPLATE_CONFIG_FILE_NAME = 'config.yml'
TEMPLATE_FEATURES_FILE_NAME = 'features.xml'


class TemplateShapeEnum(Enum):

    RECTANGLE = ConfigItem(label=gt('Rectangle'), value='rectangle')
    CIRCLE = ConfigItem(label=gt('Circle'), value='circle')
    QUADRILATERAL = ConfigItem(label=gt('Quadrilateral'), value='quadrilateral')
    POLYGON = ConfigItem(label=gt('Polygon'), value='polygon')
    MULTI_RECT = ConfigItem(label=gt('Multiple rectangles'), value='multi_rect')


class TemplateInfo(YamlOperator):

    def __init__(self, sub_dir: str, template_id: str):
        # ID
        self.old_sub_dir: str = sub_dir
        self.old_template_id: str = template_id

        self.sub_dir: str = sub_dir
        self.template_id: str = template_id

        self.screen_image: Optional[MatLike] = None

        YamlOperator.__init__(self, file_path=self.get_yml_file_path())

        self.template_name: str = self.get('template_name', '')
        self.template_shape: str = self.get('template_shape', TemplateShapeEnum.RECTANGLE.value.value)
        self.point_list: List[Point] = []
        point_data: List[str] = self.get('point_list', [])
        for point_str in point_data:
            point_arr = point_str.split(',')
            self.point_list.append(Point(int(point_arr[0]), int(point_arr[1])))
        self.auto_mask: bool = self.get('auto_mask', True)
        self.point_updated: bool = False  # See code.

        self.raw: MatLike = cv2_utils.read_image(get_template_raw_path(self.sub_dir, self.template_id))  # See code.
        self.mask: MatLike = cv2_utils.read_image(get_template_mask_path(self.sub_dir, self.template_id))  # See code.

        # See code.
        self._gray: MatLike = None  # See code.
        self._kps: List[cv2.KeyPoint] = None  # See code.
        self._desc: MatLike = None  # See code.

    def get_yml_file_path(self) -> str:
        return get_template_config_path(self.sub_dir, self.template_id)

    def remove_point_by_idx(self, idx: int) -> None:
        """
        :param idx:
        :return:
        """
        if idx < 0 or idx >= len(self.point_list):
            return
        self.point_list.pop(idx)

    def add_point(self, point: Point) -> None:
        """
        :param point:
        :return:
        """
        self.point_updated = True
        if self.template_shape == TemplateShapeEnum.RECTANGLE.value.value:
            if len(self.point_list) < 2:
                self.point_list.append(point)
            elif len(self.point_list) == 2:
                if (cal_utils.distance_between(point, self.point_list[0]) <
                        cal_utils.distance_between(point, self.point_list[1])):
                    self.point_list[0] = point
                else:
                    self.point_list[1] = point

            if len(self.point_list) == 2:
                min_x = min(self.point_list[0].x, self.point_list[1].x)
                min_y = min(self.point_list[0].y, self.point_list[1].y)
                max_x = max(self.point_list[0].x, self.point_list[1].x)
                max_y = max(self.point_list[0].y, self.point_list[1].y)

                self.point_list[0] = Point(min_x, min_y)
                self.point_list[1] = Point(max_x, max_y)
        elif self.template_shape == TemplateShapeEnum.QUADRILATERAL.value.value:
            if len(self.point_list) < 4:
                self.point_list.append(point)
        elif self.template_shape == TemplateShapeEnum.CIRCLE.value.value:
            if len(self.point_list) < 2:
                self.point_list.append(point)
        elif self.template_shape == TemplateShapeEnum.POLYGON.value.value:
            self.point_list.append(point)
        elif self.template_shape == TemplateShapeEnum.MULTI_RECT.value.value:
            self.point_list.append(point)

    def get_image(self, t: Optional[str]) -> MatLike:
        if t is None or t == 'raw':
            return self.raw
        if t == 'gray':
            return self.gray
        if t == 'mask':
            return self.mask

    @property
    def gray(self) -> MatLike:
        if self._gray is not None:
            return self._gray
        if self.raw is None:
            return None
        self._gray = cv2.cvtColor(self.raw, cv2.COLOR_RGB2GRAY)
        return self._gray

    @property
    def features(self) -> Tuple[List[cv2.KeyPoint], MatLike]:
        if self._kps is not None:
            return self._kps, self._desc
        if self.raw is not None:
            self._kps, self._desc = cv2_utils.feature_detect_and_compute(self.raw, self.mask)
        return self._kps, self._desc

    def make_template_dir(self) -> None:
        """
        id 
        :return:
        """
        move_old: bool = True
        if self.old_sub_dir is None or len(self.old_sub_dir) == 0:
            move_old = False
        elif self.old_template_id is None or len(self.old_template_id) == 0:
            move_old = False
        elif self.sub_dir == self.old_sub_dir and self.template_id == self.old_template_id:
            move_old = False

        new_dir_path = get_template_dir_path(self.sub_dir, self.template_id, make_dir=True)

        if move_old:
            old_dir_path = get_template_dir_path(self.old_sub_dir, self.old_template_id)
            if os.path.exists(old_dir_path):
                for file_name in os.listdir(old_dir_path):
                    old_file_path = os.path.join(old_dir_path, file_name)
                    if os.path.isdir(old_file_path):
                        continue
                    new_file_path = os.path.join(new_dir_path, file_name)
                    shutil.move(old_file_path, new_file_path)
                shutil.rmtree(old_dir_path)

        self.old_sub_dir = self.sub_dir
        self.old_template_id = self.template_id

    def save_config(self) -> None:
        """
        Save template config
        :return:
        """
        self.make_template_dir()

        data = {}
        data['sub_dir'] = self.sub_dir
        data['template_id'] = self.template_id
        data['template_name'] = self.template_name
        data['template_shape'] = self.template_shape
        data['auto_mask'] = self.auto_mask
        data['point_list'] = [f'{p.x}, {p.y}' for p in self.point_list]

        self.file_path = self.get_yml_file_path()  # See code.
        self.data = data
        YamlOperator.save(self)

    def save_raw(self) -> None:
        """
        Save template original image
        :return:
        """
        self.make_template_dir()
        raw = self.get_template_raw_by_screen_point()
        if raw is not None:
            cv2_utils.save_image(raw, get_template_raw_path(self.sub_dir, self.template_id))

    def save_mask(self) -> None:
        """
        Save template mask
        :return:
        """
        self.make_template_dir()
        mask = self.get_template_mask_by_screen_point() if self.auto_mask else None
        if mask is not None:
            cv2_utils.save_image(mask, get_template_mask_path(self.sub_dir, self.template_id))

    def delete(self) -> None:
        pass

    def get_template_rect_by_point(self) -> Optional[Rect]:
        """
        Get template position matrix on game screen based on point
        :return:
        """
        point_list: List[Point] = []
        if self.template_shape == TemplateShapeEnum.RECTANGLE.value.value:
            if len(self.point_list) != 2:
                return None
            point_list = self.point_list
        elif self.template_shape == TemplateShapeEnum.CIRCLE.value.value:
            if len(self.point_list) != 2:
                return None
            center = self.point_list[0]
            r = int(cal_utils.distance_between(self.point_list[0], self.point_list[1]))
            point_list.append(center - Point(r, r))
            point_list.append(center + Point(r, r))
        elif self.template_shape == TemplateShapeEnum.QUADRILATERAL.value.value:
            if len(self.point_list) != 4:
                return None
            point_list = self.point_list
        elif self.template_shape == TemplateShapeEnum.POLYGON.value.value:
            if len(self.point_list) < 3:
                return None
            point_list = self.point_list
        elif self.template_shape == TemplateShapeEnum.MULTI_RECT.value.value:
            if len(self.point_list) < 2:
                return None
            point_list = self.point_list

        if len(point_list) == 0:
            return None

        min_x = min([p.x for p in point_list])
        min_y = min([p.y for p in point_list])
        max_x = max([p.x for p in point_list])
        max_y = max([p.y for p in point_list])

        return Rect(min_x, min_y, max_x, max_y)

    def get_template_raw_by_screen_point(self) -> Optional[MatLike]:
        """
        Extract template original image based on config and screen
        :return:
        """
        if self.screen_image is None:
            return None
        rect = self.get_template_rect_by_point()
        return cv2_utils.crop_image_only(self.screen_image, rect, copy=True) if rect is not None else None

    def get_template_raw_to_display(self) -> Optional[MatLike]:
        """
        Get template original image for display in development tools
        :return:
        """
        if self.point_updated or self.raw is None:
            return self.get_template_raw_by_screen_point()
        else:
            return self.raw

    def get_template_mask_by_screen_point(self) -> Optional[MatLike]:
        """
        Extract template mask based on config and screen
        :return:
        """
        if self.screen_image is None:
            return None

        rect = self.get_template_rect_by_point()
        if rect is None:
            return None

        mask = np.zeros(self.screen_image.shape[:2], dtype=np.uint8)

        if (self.template_shape == TemplateShapeEnum.RECTANGLE.value.value
                and len(self.point_list) == 2):
            left_top = self.point_list[0]
            right_bottom = self.point_list[1]

            cv2.rectangle(mask, (left_top.x, left_top.y), (right_bottom.x, right_bottom.y), color=(255, 255, 255), thickness=-1)
        elif (self.template_shape == TemplateShapeEnum.CIRCLE.value.value
              and len(self.point_list) == 2):
            center = self.point_list[0]
            r = cal_utils.distance_between(center, self.point_list[1])
            cv2.circle(mask, (center.x, center.y), int(r), color=(255, 255, 255), thickness=-1)
        elif (self.template_shape == TemplateShapeEnum.QUADRILATERAL.value.value
              and len(self.point_list) == 4):
            points = np.array([[p.x, p.y] for p in self.point_list], dtype=np.int32)
            cv2.fillPoly(mask, [points], color=(255, 255, 255))
        elif (self.template_shape == TemplateShapeEnum.POLYGON.value.value
              and len(self.point_list) > 2):
            points = np.array([[p.x, p.y] for p in self.point_list], dtype=np.int32)
            cv2.fillPoly(mask, [points], color=(255, 255, 255))
        elif self.template_shape == TemplateShapeEnum.MULTI_RECT.value.value:
            for i in range(0, len(self.point_list), 2):
                if i + 1 >= len(self.point_list):
                    break
                left_top = self.point_list[i]
                right_bottom = self.point_list[i + 1]
                cv2.rectangle(mask, (left_top.x, left_top.y), (right_bottom.x, right_bottom.y), color=(255, 255, 255), thickness=-1)
        else:
            return None

        return cv2_utils.crop_image_only(mask, rect)

    def get_template_mask_to_display(self) -> Optional[MatLike]:
        """
        Get template mask for display in development tools
        :return:
        """
        if not self.point_updated and self.mask is not None:
            return self.mask
        else:
            return self.get_template_mask_by_screen_point()

    def get_template_merge_to_display(self) -> Optional[MatLike]:
        """
        Get the template cutout for display in development tools
        :return:
        """
        raw = self.get_template_raw_to_display()
        mask = self.get_template_mask_to_display()
        return cv2.bitwise_and(raw, raw, mask=mask)

    def get_template_reversed_merge_to_display(self) -> Optional[MatLike]:
        """
        Get the reversed cutout for display in development tools
        :return:
        """
        raw = self.get_template_raw_to_display()
        mask = self.get_template_mask_to_display()
        if mask is not None:
            mask = 255 - mask
        return cv2.bitwise_and(raw, raw, mask=mask)

    def get_screen_image_to_display(self) -> Optional[MatLike]:
        """
        Get the screen image for display in development tools
        :return:
        """
        if self.screen_image is None:
            return None

        image_to_show = self.screen_image.copy()
        if (self.template_shape == TemplateShapeEnum.RECTANGLE.value.value
                and len(self.point_list) == 2):
            left_top = self.point_list[0]
            right_bottom = self.point_list[1]

            # ，
            thickness = 2
            half_thickness = thickness // 2
            outer_x1 = left_top.x - half_thickness
            outer_y1 = left_top.y - half_thickness
            outer_x2 = right_bottom.x + half_thickness
            outer_y2 = right_bottom.y + half_thickness

            # See code.
            img_height, img_width = image_to_show.shape[:2]
            outer_x1 = max(0, outer_x1)
            outer_y1 = max(0, outer_y1)
            outer_x2 = min(img_width - 1, outer_x2)
            outer_y2 = min(img_height - 1, outer_y2)

            if outer_x2 > outer_x1 and outer_y2 > outer_y1:
                cv2.rectangle(image_to_show,
                              (outer_x1, outer_y1),
                              (outer_x2, outer_y2),
                              (255, 0, 0), thickness)
        elif (self.template_shape == TemplateShapeEnum.CIRCLE.value.value
                and len(self.point_list) == 2):
            center = self.point_list[0]
            r = cal_utils.distance_between(center, self.point_list[1])
            cv2.circle(image_to_show, (center.x, center.y), int(r), (255, 0, 0), 2)
        elif (self.template_shape == TemplateShapeEnum.QUADRILATERAL.value.value
                and len(self.point_list) == 4):
            points = np.array([[p.x, p.y] for p in self.point_list], dtype=np.int32)
            cv2.polylines(image_to_show, [points], isClosed=True, color=(255, 0, 0), thickness=2)
        elif (self.template_shape == TemplateShapeEnum.POLYGON.value.value
                and len(self.point_list) > 2):
            points = np.array([[p.x, p.y] for p in self.point_list], dtype=np.int32)
            cv2.polylines(image_to_show, [points], isClosed=True, color=(255, 0, 0), thickness=2)
        elif self.template_shape == TemplateShapeEnum.MULTI_RECT.value.value:
            for i in range(0, len(self.point_list), 2):
                if i + 1 >= len(self.point_list):
                    break
                left_top = self.point_list[i]
                right_bottom = self.point_list[i + 1]

                # ，
                thickness = 2
                half_thickness = thickness // 2
                outer_x1 = left_top.x - half_thickness
                outer_y1 = left_top.y - half_thickness
                outer_x2 = right_bottom.x + half_thickness
                outer_y2 = right_bottom.y + half_thickness

                # See code.
                img_height, img_width = image_to_show.shape[:2]
                outer_x1 = max(0, outer_x1)
                outer_y1 = max(0, outer_y1)
                outer_x2 = min(img_width - 1, outer_x2)
                outer_y2 = min(img_height - 1, outer_y2)

                if outer_x2 > outer_x1 and outer_y2 > outer_y1:
                    cv2.rectangle(image_to_show,
                                  (outer_x1, outer_y1),
                                  (outer_x2, outer_y2),
                                  (255, 0, 0), thickness)

        return image_to_show

    def update_template_shape(self, new_value: str) -> None:
        """
        :param new_value:
        :return:
        """
        if new_value == self.template_shape:
            return

        if new_value == TemplateShapeEnum.RECTANGLE.value.value:  # See code.
            if self.template_shape == TemplateShapeEnum.CIRCLE.value.value:  # ->
                self._update_points_circle_2_rect()
            else:  # ->
                self._update_points_polygon_2_rect()
        elif new_value == TemplateShapeEnum.QUADRILATERAL.value.value:  # See code.
            if self.template_shape == TemplateShapeEnum.CIRCLE.value.value:  # ->
                self._update_points_circle_2_rect()  # See code.
                self._update_points_rect_2_polygon()  # See code.
            elif self.template_shape == TemplateShapeEnum.RECTANGLE.value.value:  # ->
                self._update_points_rect_2_polygon()
        elif new_value == TemplateShapeEnum.CIRCLE.value.value:  # See code.
            self._update_points_polygon_2_circle()
        elif new_value == TemplateShapeEnum.POLYGON.value.value:  # See code.
            if self.template_shape == TemplateShapeEnum.CIRCLE.value.value:  # ->
                self._update_points_circle_2_rect()  # See code.
                self._update_points_rect_2_polygon()  # See code.
            elif self.template_shape == TemplateShapeEnum.RECTANGLE.value.value:  # ->
                self._update_points_rect_2_polygon()

        self.template_shape = new_value

    def _update_points_polygon_2_circle(self) -> None:
        """
        Convert polygon to circle
        :return:
        """
        if len(self.point_list) >= 2:
            # See code.
            avg_x = int(sum([p.x for p in self.point_list]) * 1.0 / len(self.point_list))
            avg_y = int(sum([p.y for p in self.point_list]) * 1.0 / len(self.point_list))
            center = Point(avg_x, avg_y)

            # See code.
            farthest = None
            for p in self.point_list:
                if (farthest is None or
                        cal_utils.distance_between(farthest, center) < cal_utils.distance_between(p, center)):
                    farthest = p
            self.point_list = [center, farthest]

            self.point_updated = True

    def _update_points_polygon_2_rect(self) -> None:
        """
        Convert polygon to rectangle
        :return:
        """
        if len(self.point_list) >= 2:
            min_x = min([p.x for p in self.point_list])
            min_y = min([p.y for p in self.point_list])
            max_x = max([p.x for p in self.point_list])
            max_y = max([p.y for p in self.point_list])
            self.point_list = [
                Point(min_x, min_y),
                Point(max_x, max_y)
            ]

            self.point_updated = True

    def _update_points_circle_2_rect(self) -> None:
        """
        Convert circle to rectangle
        :return:
        """
        if len(self.point_list) >= 2:
            r = int(cal_utils.distance_between(self.point_list[0], self.point_list[1]))
            self.point_list = [
                (self.point_list[0] - Point(r, r)),
                (self.point_list[0] + Point(r, r))
            ]
            self.point_updated = True

    def _update_points_rect_2_polygon(self) -> None:
        """
        Convert rectangle to polygon
        :return:
        """
        min_x = min([p.x for p in self.point_list])
        min_y = min([p.y for p in self.point_list])
        max_x = max([p.x for p in self.point_list])
        max_y = max([p.y for p in self.point_list])
        self.point_list = [
            Point(min_x, min_y),
            Point(min_x, max_y),
            Point(max_x, max_y),
            Point(max_x, min_y)
        ]
        self.point_updated = True

    @lru_cache
    def get_template_features(self):
        """
        Get features
        :return:
        """
        return cv2_utils.feature_detect_and_compute(self.raw, self.mask)

    def copy_new(self) -> None:
        """
        Copy to create a new one
        :return:
        """
        self.template_id = self.template_id + '_copy'

        self.old_sub_dir = self.sub_dir  # See code.
        self.old_template_id = self.template_id

        self.file_path = self.get_yml_file_path()

    def update_all_points(self, dx: int, dy: int) -> None:
        """
        Move all coordinates.
        """
        for point in self.point_list:
            point.x = point.x + dx
            point.y = point.y + dy
        self.point_updated = True


@lru_cache
def get_template_root_dir_path() -> str:
    """
    Root directory of template folder
    :return:
    """
    return os_utils.get_path_under_work_dir('assets', 'template')


@lru_cache
def get_template_sub_dir_path(sub_dir: str) -> str:
    """
    Category directory of template folder
    :return:
    """
    return os.path.join(os_utils.get_path_under_work_dir('assets', 'template'), sub_dir)


def get_template_dir_path(sub_dir: str, template_id: str, make_dir: bool = False) -> str:
    """
    :param sub_dir: 
    :param template_id: ID
    :param make_dir: 
    :return:
    """
    if make_dir:
        return os_utils.get_path_under_work_dir('assets', 'template', sub_dir, template_id)
    else:
        return os.path.join(
            os_utils.get_path_under_work_dir('assets', 'template'),
            sub_dir, template_id
        )


def is_template_existed(sub_dir: str, template_id: str, need_raw: bool = True, need_config: bool = False) -> bool:
    """
    :param sub_dir:
    :param template_id:
    :param need_raw: 
    :param need_config: 
    :return:
    """
    template_dir = get_template_dir_path(sub_dir, template_id)
    if not os.path.exists(template_dir) or not os.path.isdir(template_dir):
        return False
    # raw.png / mask.png / config.yml 三者至少有一个
    has_raw = os.path.exists(os.path.join(template_dir, TEMPLATE_RAW_FILE_NAME))
    has_mask = os.path.exists(os.path.join(template_dir, TEMPLATE_MASK_FILE_NAME))
    has_config = os.path.exists(os.path.join(template_dir, TEMPLATE_CONFIG_FILE_NAME))
    if not has_raw and not has_mask and not has_config:
        return False
    if need_raw and not has_raw:
        return False
    if need_config and not has_config:
        return False
    return True


@lru_cache
def get_template_raw_path(sub_dir: str, template_id: str) -> str:
    """
    :param sub_dir: 
    :param template_id: id
    :return:
    """
    return os.path.join(get_template_dir_path(sub_dir, template_id), TEMPLATE_RAW_FILE_NAME)


@lru_cache
def get_template_mask_path(sub_dir: str, template_id: str) -> str:
    """
    :param sub_dir: 
    :param template_id: id
    :return:
    """
    return os.path.join(get_template_dir_path(sub_dir, template_id), TEMPLATE_MASK_FILE_NAME)


@lru_cache
def get_template_config_path(sub_dir: str, template_id: str) -> str:
    """
    :param sub_dir: 
    :param template_id: id
    :return:
    """
    return os.path.join(get_template_dir_path(sub_dir, template_id), TEMPLATE_CONFIG_FILE_NAME)


def is_template_config_existed(sub_dir: str, template_id: str) -> bool:
    """
    :param sub_dir: 
    :param template_id: id
    :return:
    """
    template_dir = get_template_dir_path(sub_dir, template_id)
    return os.path.exists(os.path.join(template_dir, TEMPLATE_CONFIG_FILE_NAME))


@lru_cache
def get_template_features_path(sub_dir: str, template_id: str) -> str:
    """
    :param sub_dir: 
    :param template_id: id
    :return:
    """
    return os.path.join(get_template_dir_path(sub_dir, template_id), TEMPLATE_FEATURES_FILE_NAME)
