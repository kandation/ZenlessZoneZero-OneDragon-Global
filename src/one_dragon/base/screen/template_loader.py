import os
from cv2.typing import MatLike
from typing import List, Optional

from one_dragon.base.screen.template_info import TemplateInfo, is_template_existed
from one_dragon.utils import os_utils


class TemplateLoader:

    def __init__(self):
        self.template: dict[str, TemplateInfo] = {}

    def get_all_template_info_from_disk(self, need_raw: bool = True, need_config: bool = False) -> List[TemplateInfo]:
        """
        Load template information from disk
        Templates are stored in assets/template, further divided by second-level directories, e.g., assets/template/x/y/
        x = page or category
        y = specific template folder
        :param need_raw: At least the cropped original image is required. Used in development tools = False.
        :param need_config: Whether the template configuration file is required. Used in development tools = True.
        :return:
        """
        info_list: List[TemplateInfo] = []

        template_dir = os_utils.get_path_under_work_dir('assets', 'template')
        sub_name_list_1 = os.listdir(template_dir)
        for sub_name_1 in sub_name_list_1:
            sub_dir_1 = os.path.join(template_dir, sub_name_1)
            if not os.path.isdir(sub_dir_1):
                continue
            sub_name_list_2 = os.listdir(sub_dir_1)
            for sub_name_2 in sub_name_list_2:
                sub_dir_2 = os.path.join(sub_dir_1, sub_name_2)
                if not os.path.isdir(sub_dir_2):
                    continue

                if not is_template_existed(sub_name_1, sub_name_2, need_raw=need_raw, need_config=need_config):
                    continue

                info_list.append(TemplateInfo(sub_name_1, sub_name_2))

        return info_list

    def load_template(self, sub_dir: str, template_id: str, only_mask: bool = False) -> Optional[TemplateInfo]:
        """
        :param sub_dir: 
        :param template_id: id
        :param only_mask:
        :return:
        """
        if not is_template_existed(sub_dir, template_id, need_raw=not only_mask):
            return None
        template: TemplateInfo = TemplateInfo(sub_dir, template_id)

        key = '%s:%s' % (sub_dir, template_id)
        self.template[key] = template
        return template

    def get_template(self, sub_dir: str, template_id: str) -> TemplateInfo:
        """
        :param sub_dir: 
        :param template_id: id
        :return:
        """
        key = '%s:%s' % (sub_dir, template_id)
        if key in self.template:
            return self.template[key]
        else:
            return self.load_template(sub_dir, template_id)

    def get_template_mask(self, sub_dir: str, template_id: str) -> MatLike:
        """
        :param sub_dir: 
        :param template_id: id
        :return:
        """
        key = '%s:%s' % (sub_dir, template_id)
        if key in self.template:
            return self.template[key].mask
        else:
            return self.load_template(sub_dir, template_id, only_mask=True).mask
