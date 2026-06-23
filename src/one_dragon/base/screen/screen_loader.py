from pathlib import Path

import yaml

from one_dragon.base.screen.screen_area import ScreenArea
from one_dragon.base.screen.screen_info import ScreenInfo
from one_dragon.utils import os_utils, yaml_utils
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log


class ScreenRouteNode:

    def __init__(self, from_screen: str, from_area: str, to_screen: str):
        """
        :param from_screen: 
        :param from_area: 
        :param to_screen:
        """
        self.from_screen: str = from_screen
        self.from_area: str = from_area
        self.to_screen: str = to_screen


class ScreenRoute:

    def __init__(self, from_screen: str, to_screen: str):
        """
        :param from_screen:
        :param to_screen:
        """
        self.from_screen: str = from_screen
        self.to_screen: str = to_screen
        self.node_list: list[ScreenRouteNode] = []

    @property
    def can_go(self) -> bool:
        """
        :return: reachable
        """
        return self.node_list is not None and len(self.node_list) > 0


class ScreenContext:

    def __init__(self):
        self.screen_info_list: list[ScreenInfo] = []
        self.screen_info_map: dict[str, ScreenInfo] = {}
        self._screen_area_map: dict[str, ScreenArea] = {}
        self._id_2_screen: dict[str, ScreenInfo] = {}
        self._extra_screen_ids: set[str] = set()
        self._extra_screen_file_path_map: dict[str, Path] = {}
        self.screen_route_map: dict[str, dict[str, ScreenRoute]] = {}

        self.last_screen_name: str | None = None  # See code.
        self.current_screen_name: str | None = None  # See code.

        # See code.
        self._global_screen_names: set[str] = set()
        self._local_screen_names: set[str] = set()
        self._scoped: bool = False

    @property
    def yml_file_dir(self) -> Path:
        return Path(os_utils.get_path_under_work_dir('assets', 'game_data', 'screen_info'))

    @property
    def merge_yml_file_path(self) -> Path:
        return self.yml_file_dir / '_od_merged.yml'

    def get_yml_file_path(self, screen_id: str) -> Path:
        return self.yml_file_dir / f'{screen_id}.yml'

    def reload(self, from_memory: bool = False, from_separated_files: bool = False) -> None:
        """
        Args:
            from_memory:   self._id_2_screen 
            from_separated_files:
        """
        self.screen_info_list.clear()
        self.screen_info_map.clear()
        self._screen_area_map.clear()
        if not from_memory:
            self._extra_screen_ids.clear()
            self._extra_screen_file_path_map.clear()

        if from_memory:
            for screen_info in self._id_2_screen.values():
                self.screen_info_list.append(screen_info)
                self.screen_info_map[screen_info.screen_name] = screen_info

                for screen_area in screen_info.area_list:
                    self._screen_area_map[f'{screen_info.screen_name}.{screen_area.area_name}'] = screen_area
        elif from_separated_files:
            self._id_2_screen.clear()
            for file_path in self.yml_file_dir.iterdir():
                if file_path.suffix != '.yml':
                    continue
                if file_path.name == '_od_merged.yml':
                    continue
                with file_path.open(encoding='utf-8') as file:
                    log.debug(*log_pt('Load yaml: %(p0)s', file_path))
                    data = yaml_utils.safe_load(file)
                if not isinstance(data, dict):
                    log.warning(*log_pt('Image config format error, skipped: %(p0)s', file_path))
                    continue

                screen_info = ScreenInfo(data)
                if screen_info.screen_name in self.screen_info_map:
                    log.warning(*log_pt('Image name conflict, skipped: %(p0)s', screen_info.screen_name))
                    continue
                if screen_info.screen_id in self._id_2_screen:
                    log.warning(*log_pt('Image ID conflict, skipped: %(p0)s', screen_info.screen_id))
                    continue

                self.screen_info_list.append(screen_info)
                self.screen_info_map[screen_info.screen_name] = screen_info
                self._id_2_screen[screen_info.screen_id] = screen_info

                for screen_area in screen_info.area_list:
                    self._screen_area_map[f'{screen_info.screen_name}.{screen_area.area_name}'] = screen_area
        else:
            self._id_2_screen.clear()
            file_path = self.merge_yml_file_path
            if file_path.exists():
                with file_path.open(encoding='utf-8') as file:
                    log.debug(*log_pt('Load yaml: %(p0)s', file_path))
                    yaml_data = yaml_utils.safe_load(file)
            else:
                log.info(*log_pt('Merge screen config file not found, loading empty config: %(p0)s', file_path))
                yaml_data = []
            if not isinstance(yaml_data, list):
                if yaml_data is not None:
                    log.warning(*log_pt('Merge screen config format error, ignored: %(p0)s', file_path))
                yaml_data = []
            for data in yaml_data:
                if not isinstance(data, dict):
                    log.warning(*log_pt('Non-dict entry in merged screen config, skipped: %(p0)s', file_path))
                    continue
                screen_info = ScreenInfo(data)
                if screen_info.screen_name in self.screen_info_map:
                    log.warning(*log_pt('Image name conflict, skipped: %(p0)s', screen_info.screen_name))
                    continue
                if screen_info.screen_id in self._id_2_screen:
                    log.warning(*log_pt('Image ID conflict, skipped: %(p0)s', screen_info.screen_id))
                    continue

                self.screen_info_list.append(screen_info)
                self.screen_info_map[screen_info.screen_name] = screen_info
                self._id_2_screen[screen_info.screen_id] = screen_info

                for screen_area in screen_info.area_list:
                    self._screen_area_map[f'{screen_info.screen_name}.{screen_area.area_name}'] = screen_area

        self.init_screen_route()

        # screen： app_id  screen
        self._global_screen_names = {
            s.screen_name for s in self.screen_info_list if not s.app_id
        }

    def load_extra_screen_dir(self, dir_path: str, default_app_id: str = '') -> None:
        """
        Load screen YAML from extra directory and register (for plugin screen injection)

After loading, recalculate routes and global screen set.

Args:
    dir_path: Directory path containing screen YAML files
    default_app_id: If app_id not set in YAML, use this default value
        """
        screen_dir = Path(dir_path)
        if not screen_dir.is_dir():
            return

        added = False
        for file_path in screen_dir.iterdir():
            if file_path.suffix != '.yml':
                continue
            with file_path.open(encoding='utf-8') as file:
                log.debug(*log_pt('Load plugin screen: %(p0)s', file_path))
                data = yaml_utils.safe_load(file)
            if not isinstance(data, dict):
                log.warning(*log_pt('Plugin screen config format error, skipped: %(p0)s', file_path))
                continue

            if default_app_id and not data.get('app_id'):
                data['app_id'] = default_app_id

            screen_info = ScreenInfo(data)
            if screen_info.screen_name in self.screen_info_map:
                log.warning(*log_pt('Plugin screen name conflict, skipped: %(p0)s', screen_info.screen_name))
                continue
            if screen_info.screen_id in self._id_2_screen:
                log.warning(*log_pt('Plugin screen ID conflict, skipped: %(p0)s', screen_info.screen_id))
                continue

            self.screen_info_list.append(screen_info)
            self.screen_info_map[screen_info.screen_name] = screen_info
            self._id_2_screen[screen_info.screen_id] = screen_info
            self._extra_screen_ids.add(screen_info.screen_id)
            self._extra_screen_file_path_map[screen_info.screen_id] = file_path

            for screen_area in screen_info.area_list:
                self._screen_area_map[f'{screen_info.screen_name}.{screen_area.area_name}'] = screen_area
            added = True

        if added:
            self.init_screen_route()
            self._global_screen_names = {
                s.screen_name for s in self.screen_info_list if not s.app_id
            }

    def get_screen(self, screen_name: str, copy: bool = False) -> ScreenInfo:
        """
        Args:
            screen_name: 
            copy:  

        Returns:
            ScreenInfo
        """
        key = screen_name
        screen = self.screen_info_map.get(key, None)
        if screen is None:
            raise Exception(f"未找到画面: {screen_name}")
        if copy:
            return ScreenInfo(screen.to_dict())
        else:
            return screen

    def get_area(self, screen_name: str, area_name: str) -> ScreenArea:
        """
        Get information of a certain area
        :return:
        """
        key = f'{screen_name}.{area_name}'
        return self._screen_area_map.get(key, None)

    def save_screen(self, screen_info: ScreenInfo) -> None:
        """
        Args:
            screen_info:
        """
        if screen_info.old_screen_id in self._extra_screen_file_path_map:
            self._save_extra_screen(screen_info)
            return

        if screen_info.old_screen_id and screen_info.old_screen_id != screen_info.screen_id:
            self.delete_screen(screen_info.old_screen_id, save=False)
        self._id_2_screen[screen_info.screen_id] = screen_info
        self.save(screen_id=screen_info.screen_id)
        screen_info.old_screen_id = screen_info.screen_id

    def delete_screen(self, screen_id: str, save: bool = True) -> None:
        """
        Args:
            screen_id: ID
            save:
        """
        extra_file_path = self._extra_screen_file_path_map.get(screen_id)
        if screen_id in self._id_2_screen:
            del self._id_2_screen[screen_id]
            self._extra_screen_ids.discard(screen_id)
            self._extra_screen_file_path_map.pop(screen_id, None)

            if extra_file_path is not None:
                if extra_file_path.exists():
                    extra_file_path.unlink()
            else:
                file_path = self.get_yml_file_path(screen_id)
                if file_path.exists():
                    file_path.unlink()

        if save and extra_file_path is None:
            self.save(screen_id=screen_id)
        else:
            self.reload(from_memory=True)

    def _save_extra_screen(self, screen_info: ScreenInfo) -> None:
        """Save plugin screen to independent YAML in original plugin directory."""
        old_screen_id = screen_info.old_screen_id
        old_file_path = self._extra_screen_file_path_map[old_screen_id]
        file_path = old_file_path

        if old_screen_id != screen_info.screen_id:
            self._id_2_screen.pop(old_screen_id, None)
            self._extra_screen_ids.discard(old_screen_id)
            self._extra_screen_file_path_map.pop(old_screen_id, None)
            if old_file_path.exists():
                old_file_path.unlink()
            file_path = old_file_path.with_name(f'{screen_info.screen_id}.yml')

        file_path.parent.mkdir(parents=True, exist_ok=True)
        with file_path.open('w', encoding='utf-8') as file:
            yaml.safe_dump(screen_info.to_dict(), file, allow_unicode=True, default_flow_style=False, sort_keys=False)

        screen_info.old_screen_id = screen_info.screen_id
        self._id_2_screen[screen_info.screen_id] = screen_info
        self._extra_screen_ids.add(screen_info.screen_id)
        self._extra_screen_file_path_map[screen_info.screen_id] = file_path
        self.reload(from_memory=True)

    def save(self, screen_id: str | None = None, reload_after_save: bool = True) -> None:
        """
        Args:
            screen_id: ID
            reload_after_save:
        """
        all_data = []

        # See code.
        target_screen_id = screen_id
        for current_screen_id, screen_info in self._id_2_screen.items():
            if current_screen_id in self._extra_screen_ids:
                continue

            data = screen_info.to_dict()
            all_data.append(data)

            if target_screen_id is not None and target_screen_id == screen_info.screen_id:
                with self.get_yml_file_path(target_screen_id).open('w', encoding='utf-8') as file:
                    yaml.safe_dump(data, file, allow_unicode=True, default_flow_style=False, sort_keys=False)

        # See code.
        with self.merge_yml_file_path.open('w', encoding='utf-8') as file:
            yaml.safe_dump(all_data, file, allow_unicode=True, default_flow_style=False, sort_keys=False)

        if reload_after_save:
            self.reload(from_memory=True)

    def init_screen_route(self) -> None:
        """
        Initialize navigation paths between screens
        :return:
        """
        self.screen_route_map.clear()

        # See code.
        for screen_1 in self.screen_info_list:
            self.screen_route_map[screen_1.screen_name] = {}
            for screen_2 in self.screen_info_list:
                self.screen_route_map[screen_1.screen_name][screen_2.screen_name] = ScreenRoute(
                    from_screen=screen_1.screen_name,
                    to_screen=screen_2.screen_name
                )

        # goto_list
        for screen_info in self.screen_info_list:
            for area in screen_info.area_list:
                if area.goto_list is None or len(area.goto_list) == 0:
                    continue
                from_screen_route = self.screen_route_map[screen_info.screen_name]
                if from_screen_route is None:
                    log.error(*log_nt('Image path not initialized %(p0)s', p0=screen_info.screen_name))
                    continue
                for goto_screen_name in area.goto_list:
                    if goto_screen_name not in from_screen_route:
                        log.error(*log_nt('Image path %(p0)s -> %(p1)s cannot find target image', p0=screen_info.screen_name, p1=goto_screen_name))
                        continue
                    from_screen_route[goto_screen_name].node_list.append(
                        ScreenRouteNode(
                            from_screen=screen_info.screen_name,
                            from_area=area.area_name,
                            to_screen=goto_screen_name
                        )
                    )

        # Floyd
        screen_len = len(self.screen_info_list)
        for k in range(screen_len):
            screen_k = self.screen_info_list[k]
            for i in range(screen_len):
                if i == k:
                    continue
                screen_i = self.screen_info_list[i]

                route_ik: ScreenRoute = self.screen_route_map[screen_i.screen_name][screen_k.screen_name]
                if not route_ik.can_go:  # i  k
                    continue

                for j in range(screen_len):
                    if k == j or i == j:
                        continue
                    screen_j = self.screen_info_list[j]

                    route_kj: ScreenRoute = self.screen_route_map[screen_k.screen_name][screen_j.screen_name]
                    if not route_kj.can_go:  # k  j
                        continue

                    route_ij: ScreenRoute = self.screen_route_map[screen_i.screen_name][screen_j.screen_name]

                    if (not route_ij.can_go  # i  j
                        or len(route_ik.node_list) + len(route_kj.node_list) < len(route_ij.node_list)  # See code.
                    ):
                        route_ij.node_list = []
                        for node_ik in route_ik.node_list:
                            route_ij.node_list.append(node_ik)
                        for node_kj in route_kj.node_list:
                            route_ij.node_list.append(node_kj)

    def get_screen_route(self, from_screen: str, to_screen: str) -> ScreenRoute | None:
        """
        :param from_screen:
        :param to_screen:
        :return:
        """
        from_route = self.screen_route_map.get(from_screen, None)
        if from_route is None:
            return None
        return from_route.get(to_screen, None)

    def update_current_screen_name(self, screen_name: str) -> None:
        """
        Update the current screen name.
        """
        self.last_screen_name = self.current_screen_name
        self.current_screen_name = screen_name

    # ---- Screen Scope  ----
    # ScreenInfo.app_id / screen：
    # - app_id  →  screen，
    # - app_id  →  screen， scope
    # reload() ，Application / enter/exit scope

    def enter_scope(self, app_id: str) -> None:
        """
        Enter application scope, active range = global screens + local screens of this app_id

Scope is only actually enabled when there is a screen with matching app_id in YAML, otherwise full matching is maintained.

Args:
    app_id: Unique identifier of the current application (corresponds to ScreenInfo.app_id)
        """
        self.exit_scope()

        if not self._global_screen_names:
            return  # screen  app_id， scope

        local_names = {s.screen_name for s in self.screen_info_list if s.app_id == app_id}
        if not local_names:
            return  # screen， scope

        self._local_screen_names = local_names
        self._scoped = True

    def exit_scope(self) -> None:
        """Exit application scope, restore full screen matching"""
        self._local_screen_names.clear()
        self._scoped = False

    @property
    def active_screen_names(self) -> set[str] | None:
        """Set of currently active screen names. None means all active (scope not enabled)."""
        if not self._scoped:
            return None
        return self._global_screen_names | self._local_screen_names

    @property
    def active_screen_info_list(self) -> list[ScreenInfo]:
        """ScreenInfo"""
        names = self.active_screen_names
        if names is None:
            return self.screen_info_list
        return [s for s in self.screen_info_list if s.screen_name in names]

    def is_screen_active(self, screen_name: str) -> bool:
        """Determine whether a screen is in the current active range"""
        names = self.active_screen_names
        if names is None:
            return True
        return screen_name in names
