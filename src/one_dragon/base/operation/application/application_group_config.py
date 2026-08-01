import os

from one_dragon.base.config.yaml_operator import YamlOperator
from one_dragon.utils import os_utils


class ApplicationGroupConfigItem:

    def __init__(self, app_id: str, enabled: bool):
        """
        Args:
            app_id: ID
            enabled:
        """
        self.app_id: str = app_id
        self.enabled: bool = enabled
        self.app_name: str = ''  # See code.


class ApplicationGroupConfig(YamlOperator):

    def __init__(self, instance_idx: int, group_id: str):
        """
        Application group configuration, saved in the config/{instance_idx}/{group_id}/_group.yml file

        Args:
            instance_idx: Account instance index
            group_id: Application group ID
        """
        file_path = os.path.join(
            os_utils.get_path_under_work_dir(
                "config", ("%02d" % instance_idx), group_id
            ),
            "_group.yml",
        )
        YamlOperator.__init__(self, file_path=file_path)

        self.group_id: str = group_id
        self._all_apps: list[ApplicationGroupConfigItem] = []  # （）
        self.app_list: list[ApplicationGroupConfigItem] = []   # （）

        self._init_app_list()

    def _init_app_list(self) -> None:
        dict_list = self.get("app_list", [])
        for item in dict_list:
            self._all_apps.append(
                ApplicationGroupConfigItem(
                    app_id=item.get("app_id", ""),
                    enabled=item.get("enabled", False),
                )
            )

    def save_app_list(self) -> None:
        """Save the application list, synchronize the app_list sort order to _all_apps and write to file"""
        # app_list  _all_apps，
        active_set = {item.app_id for item in self.app_list}
        active_indices = [i for i, item in enumerate(self._all_apps) if item.app_id in active_set]
        for idx, item in zip(active_indices, self.app_list, strict=True):
            self._all_apps[idx] = item

        self.update("app_list", [
            {
                "app_id": item.app_id,
                "enabled": item.enabled
            }
            for item in self._all_apps
        ])

    def update_full_app_list(self, app_id_list: list[str]) -> None:
        """
        Update the complete application ID list
        Should only be used by the default group to populate the default applications for the OneDragon

        Keep all configuration items (including unregistered ones) in _all_apps, preserving the original order.
        Newly registered applications are appended to the end. app_list only contains registered applications.

        Args:
            app_id_list: List of currently registered application IDs
        """
        registered_set = set(app_id_list)
        seen: set[str] = {item.app_id for item in self._all_apps}

        # See code.
        changed = False
        for app_id in app_id_list:
            if app_id not in seen:
                seen.add(app_id)
                self._all_apps.append(ApplicationGroupConfigItem(app_id=app_id, enabled=False))
                changed = True

        # _all_apps
        self.app_list = [item for item in self._all_apps if item.app_id in registered_set]

        if changed:
            self.save_app_list()

    def set_app_enable(self, app_id: str, enabled: bool) -> None:
        """
        Args:
            app_id: ID
            enabled:
        """
        changed = False
        app_list = self.app_list
        for item in app_list:
            if item.app_id == app_id:
                if item.enabled != enabled:
                    changed = True
                    item.enabled = enabled
                break

        if changed:
            self.save_app_list()

    def set_app_order(self, app_id_list: list[str]) -> None:
        """
        Args:
            app_id_list: ID
        """
        old_list = self.app_list
        app_map: dict[str, ApplicationGroupConfigItem] = {}
        for item in old_list:
            app_map[item.app_id] = item

        new_list: list[ApplicationGroupConfigItem] = [
            app_map[app_id]
            for app_id in app_id_list
            if app_id in app_map
        ]
        for item in old_list:
            if item.app_id not in app_id_list:
                new_list.append(item)

        self.app_list = new_list
        self.save_app_list()

    def move_up_app(self, app_id: str) -> None:
        """
        app
        Args:
            app_id: ID
        """
        idx = -1

        for i in range(len(self.app_list)):
            if self.app_list[i].app_id == app_id:
                idx = i
                break

        if idx <= 0:  # See code.
            return

        temp = self.app_list[idx - 1]
        self.app_list[idx - 1] = self.app_list[idx]
        self.app_list[idx] = temp

        self.save_app_list()

    def move_top_app(self, app_id: str) -> None:
        """
        Move an app's execution order to the top (move to the front)
        Args:
            app_id: Application ID
        """
        idx = -1

        for i in range(len(self.app_list)):
            if self.app_list[i].app_id == app_id:
                idx = i
                break

        if idx <= 0:  # See code.
            return

        # See code.
        app = self.app_list.pop(idx)
        self.app_list.insert(0, app)

        self.save_app_list()
