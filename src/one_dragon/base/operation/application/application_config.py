import os
import shutil

from one_dragon.base.config.yaml_operator import YamlOperator
from one_dragon.utils import os_utils


class ApplicationConfig(YamlOperator):
    def __init__(self, app_id: str, instance_idx: int, group_id: str):
        """
        Application configuration, saved in config/{instance_idx}/{group_id}/{app_id}.yml file
        If the application requires separate configuration in a special application group, pass the specific group ID (group_id)
        Otherwise, use default group_id='one_dragon'

        Args:
            app_id: Application ID
            instance_idx: Instance index
            group_id: Application group ID
        """
        file_path = os.path.join(
            os_utils.get_path_under_work_dir("config", ('%02d' % instance_idx), group_id),
            f"{app_id}.yml",
        )

        # group_id  2026-09-21
        old_path = os.path.join(
            os_utils.get_path_under_work_dir("config", ('%02d' % instance_idx)),
            f"{app_id}.yml",
        )
        if not os.path.exists(file_path) and os.path.exists(old_path):
            shutil.copy2(old_path, file_path)

        YamlOperator.__init__(self, file_path=file_path)
