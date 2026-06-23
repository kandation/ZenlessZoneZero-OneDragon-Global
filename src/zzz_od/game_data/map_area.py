import difflib

import os
from typing import List, Optional

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.utils import os_utils, yaml_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log


class TransportPoint(ConfigItem):

    def __init__(self, area_name: str, tp_name: str):
        """
        enum 
        :param area_name: 
        :param tp_name:
        """
        ConfigItem.__init__(self, label=f'{area_name} - {tp_name}')
        self.area_name: str = area_name
        self.tp_name: str = tp_name


class MapArea:

    def __init__(self, area_name: str, tp_list: List[str]):
        """
        :param area_name: 
        :param tp_list:
        """
        self.area_name: str = area_name
        self.tp_list: List[str] = tp_list


class MapAreaService:

    def __init__(self):
        """
        Map area
        """
        self.area_list: List[MapArea] = []
        self.area_name_map: dict[str, MapArea] = {}

    def reload(self) -> None:
        """
        Reload data
        :return:
        """
        file_path = os.path.join(
            os_utils.get_path_under_work_dir('assets', 'game_data'),
            'map_area.yml'
        )
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                area_list: List[dict] = yaml_utils.safe_load(file)
                self.area_list = []
                self.area_name_map = {}
                for area_data in area_list:
                    area = MapArea(area_data.get('area_name', ''), area_data.get('tp_list', []))
                    self.area_list.append(area)
                    self.area_name_map[area.area_name] = area
        except Exception:
            log.error(*log_pt('File read failed %(p0)s', file_path), exc_info=True)

    def get_best_match_area(self, ocr_result: str) -> Optional[MapArea]:
        """
        OCR 
        :param ocr_result: OCR
        :return:
        """
        target_list = [gt(area.area_name, 'game') for area in self.area_list]
        results = difflib.get_close_matches(ocr_result, target_list, n=1)

        if results is not None and len(results) > 0:
            idx = target_list.index(results[0])
            return self.area_list[idx]
        else:
            return None

    def get_direction_to_target_area(self, current_area: MapArea, target_area: MapArea) -> int:
        """
        :param current_area: 
        :param target_area: 
        :return:
        """
        current_idx = self.area_list.index(current_area)
        target_idx = self.area_list.index(target_area)

        result = target_idx - current_idx
        length = len(self.area_list)
        if result > 0 and length - result < result:  # See code.
            result = -(length - result)
        elif result < 0 and length - (-result) < (-result):  # See code.
            result = length - (-result)

        return result

    def get_best_match_tp(self, area_name: str, ocr_result: str) -> Optional[str]:
        """
        OCR 
        :param area_name: 
        :param ocr_result: OCR
        :return:
        """
        area = self.area_name_map[area_name]
        target_list = [gt(tp, 'game') for tp in area.tp_list]
        results = difflib.get_close_matches(ocr_result, target_list, n=1)

        if results is not None and len(results) > 0:
            idx = target_list.index(results[0])
            return area.tp_list[idx]
        else:
            return None
