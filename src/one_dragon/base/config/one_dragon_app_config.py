from typing import List, Optional

from one_dragon.base.config.yaml_config import YamlConfig


class OneDragonAppConfig(YamlConfig):

    def __init__(self, instance_idx: Optional[int] = None):
        YamlConfig.__init__(self, 'one_dragon_app', instance_idx=instance_idx, sample=False)
        self._temp_app_run_list: Optional[List[str]] = None

    def set_temp_app_run_list(self, app_run_list: Optional[List[str]]):
        """Set temporary app run list"""
        self._temp_app_run_list = app_run_list

    def clear_temp_app_run_list(self):
        """Clear temporary app run list"""
        self._temp_app_run_list = None

    @property
    def app_order(self) -> List[str]:
        """
        Run order
        :return:
        """
        return self.get("app_order", [])

    @app_order.setter
    def app_order(self, new_list: List[str]):
        self.update('app_order', new_list)

    def move_up_app(self, app_id: str) -> None:
        """
        app
        :param app_id:
        :return:
        """
        old_app_orders = self.app_order
        idx = -1

        for i in range(len(old_app_orders)):
            if old_app_orders[i] == app_id:
                idx = i
                break

        if idx <= 0:  # See code.
            return

        temp = old_app_orders[idx - 1]
        old_app_orders[idx - 1] = old_app_orders[idx]
        old_app_orders[idx] = temp

        self.app_order = old_app_orders

    @property
    def app_run_list(self) -> List[str]:
        """
        Application run list
        If a temporary application list is set, use the temporary configuration
        :return:
        """
        if self._temp_app_run_list is not None:
            return self._temp_app_run_list
        return self.get("app_run_list", [])

    @app_run_list.setter
    def app_run_list(self, new_list: List[str]):
        self.update('app_run_list', new_list)

    def set_app_run(self, app_id: str, to_run: bool) -> None:
        app_run_list = self.app_run_list
        if to_run and app_id not in app_run_list:
            app_run_list.append(app_id)
        elif not to_run and app_id in app_run_list:
            app_run_list.remove(app_id)
        self.app_run_list = app_run_list
