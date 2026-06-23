import os

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.utils import os_utils


def get_operation_template_config_list() -> list[ConfigItem]:
    """
    Get the list of commands for configuration page display, supporting subdirectories.
    :return: Option list for configuration page
    """
    auto_battle_dir_path = os_utils.get_path_under_work_dir('config', 'auto_battle_operation')

    template_name_set = set()

    # .yml
    for root, dirs, files in os.walk(auto_battle_dir_path):
        for file_name in files:
            if file_name.endswith('.sample.yml'):
                template_name = os.path.join(root, file_name[:-11])  # '.sample.yml'
            elif file_name.endswith('.yml'):
                template_name = os.path.join(root, file_name[:-4])  # '.yml'
            else:
                continue

            # See code.
            relative_template_name = os.path.relpath(template_name, auto_battle_dir_path).replace("\\", "/")
            template_name_set.add(relative_template_name)

    # template_name_set
    sorted_template_names = sorted(template_name_set, key=lambda x: x.lower())

    return [ConfigItem(label=op, value=op) for op in sorted_template_names]
