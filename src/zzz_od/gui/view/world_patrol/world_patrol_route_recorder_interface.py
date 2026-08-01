import cv2
from PySide6.QtCore import Signal, QThread
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QSpinBox
from cv2.typing import MatLike
from qfluentwidgets import FluentIcon, PushButton

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.geometry.point import Point
from one_dragon.base.matcher.match_result import MatchResult
from one_dragon.base.operation.context_event_bus import ContextEventItem
from one_dragon.base.operation.one_dragon_context import ContextKeyboardEventEnum, OneDragonContext
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from one_dragon_qt.widgets.click_image_label import ClickImageLabel
from one_dragon_qt.widgets.editable_combo_box import EditableComboBox
from one_dragon_qt.widgets.image_viewer_widget import ImageViewerWidget
from one_dragon_qt.widgets.log_display_card import LogDisplayCard
from one_dragon_qt.widgets.setting_card.multi_push_setting_card import MultiPushSettingCard
from one_dragon_qt.widgets.setting_card.switch_setting_card import SwitchSettingCard
from one_dragon_qt.widgets.vertical_scroll_interface import VerticalScrollInterface
from zzz_od.application.devtools.large_map_recorder import large_map_recorder_utils
from zzz_od.application.devtools.large_map_recorder.large_map_recorder_wrapper import LargeMapSnapshot, MiniMapSnapshot
from zzz_od.application.world_patrol.operation.world_patrol_run_route import WorldPatrolRunRoute
from zzz_od.application.world_patrol.world_patrol_area import WorldPatrolEntry, WorldPatrolArea, \
    WorldPatrolLargeMapIcon, WorldPatrolLargeMap
from zzz_od.application.world_patrol.world_patrol_route import WorldPatrolRoute
from zzz_od.application.world_patrol.world_patrol_service import WorldPatrolService
from zzz_od.context.zzz_context import ZContext
from zzz_od.gui.view.world_patrol.route_operation_editor_dialog import RouteOperationEditorDialog
from one_dragon.i18n import Lng


class DebugRouteRunner(QThread):

    def __init__(self, ctx: OneDragonContext):
        super().__init__()
        self.ctx: OneDragonContext = ctx
        self.op: WorldPatrolRunRoute | None = None

    def run(self):
        """
        Run and finally send end signal
        :return:
        """
        try:
            self.ctx.run_context.start_running()
            self.op.execute()
        except Exception as e:
            log.error(*log_nt('Debug exception'), exc_info=True)
        finally:
            self.ctx.run_context.stop_running()


class WorldPatrolRouteRecorderInterface(VerticalScrollInterface):

    screenshot_requested = Signal()

    def __init__(self,
                 ctx: ZContext,
                 parent=None):
        self.ctx: ZContext = ctx
        self.world_patrol_service: WorldPatrolService = WorldPatrolService(ctx)

        VerticalScrollInterface.__init__(
            self,
            content_widget=None,
            object_name='world_patrol_route_recorder_interface',
            nav_text_cn=Lng.UI_K_B168831C45,
            parent=parent,
        )
        self.debug_runner = DebugRouteRunner(self.ctx)

        self.screenshot_requested.connect(self.on_screenshot_btn_clicked)

        self.chosen_entry: WorldPatrolEntry | None = None
        self.chosen_area: WorldPatrolArea | None = None
        self.chosen_large_map: WorldPatrolLargeMap | None = None
        self.chosen_tp_icon: WorldPatrolLargeMapIcon | None = None

        # See code.
        self.chosen_route: WorldPatrolRoute | None = None
        self.existing_routes: list[WorldPatrolRoute] = []

        self.large_map: LargeMapSnapshot | None = None

        self.mini_map: MiniMapSnapshot | None = None

        self.current_pos: Point | None = None  # See code.
        self.mini_map_pos_mr: MatchResult | None = None  # See code.
        self.overlap_mode: int = 1  # 0= 1=

    def get_content_widget(self) -> QWidget:
        # A，
        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(12)

        main_layout.addWidget(self._init_control_panel())
        main_layout.addWidget(self._init_mini_map_display_panel())
        main_layout.addWidget(self._init_large_map_display_panel(), stretch=1)

        return main_widget

    def _init_control_panel(self) -> QWidget:
        # B，
        control_widget = QWidget()
        control_layout = QVBoxLayout(control_widget)
        control_layout.setContentsMargins(0, 0, 0, 0)
        control_layout.setSpacing(12)

        self.entry_combo_box = EditableComboBox()
        self.entry_combo_box.currentIndexChanged.connect(self.on_entry_changed)
        self.area_combo_box = EditableComboBox()
        self.area_combo_box.currentIndexChanged.connect(self.on_area_changed)
        self.route_combo_box = EditableComboBox()
        self.route_combo_box.currentIndexChanged.connect(self.on_route_changed)

        self.route_row = MultiPushSettingCard(
            icon=FluentIcon.GLOBE,
            title=gt(Lng.UI_K_A4DBD146CC),
            btn_list=[
                self.entry_combo_box,
                self.area_combo_box,
                self.route_combo_box,
            ]
        )
        control_layout.addWidget(self.route_row)

        self.new_route_btn = PushButton(text=gt(Lng.UI_ADD_NEW))
        self.new_route_btn.clicked.connect(self.on_new_route_btn_clicked)
        self.save_route_btn = PushButton(text=gt(Lng.UI_SAVE))
        self.save_route_btn.clicked.connect(self.on_save_route_btn_clicked)
        self.delete_route_btn = PushButton(text=gt(Lng.UI_DELETE))
        self.delete_route_btn.clicked.connect(self.on_delete_route_btn_clicked)
        self.cancel_route_btn = PushButton(text=gt(Lng.UI_CANCEL))
        self.cancel_route_btn.clicked.connect(self.on_cancel_route_btn_clicked)
        self.edit_operations_btn = PushButton(text=gt(Lng.UI_K_7DCB1E1984))
        self.edit_operations_btn.clicked.connect(self.on_edit_operations_btn_clicked)
        self.rout_opt_row = MultiPushSettingCard(
            icon=FluentIcon.SAVE, title=gt(Lng.UI_K_95B351C862),
            btn_list=[
                self.new_route_btn,
                self.save_route_btn,
                self.delete_route_btn,
                self.cancel_route_btn,
                self.edit_operations_btn,
            ]
        )
        control_layout.addWidget(self.rout_opt_row)

        self.tp_combo_box = EditableComboBox()
        self.tp_combo_box.currentIndexChanged.connect(self.on_tp_changed)
        self.tp_opt = MultiPushSettingCard(
            icon=FluentIcon.PLAY,
            title=gt(Lng.UI_K_E3736F6DE2),
            content=gt(Lng.UI_K_C4B521A6CE),
            btn_list=[self.tp_combo_box]
        )
        control_layout.addWidget(self.tp_opt)

        self.screenshot_btn = PushButton(text=gt(Lng.UI_K_D9D8B66635))
        self.screenshot_btn.clicked.connect(self.on_screenshot_btn_clicked)
        self.add_move_btn = PushButton(text=gt(Lng.UI_K_6116C2049C))
        self.add_move_btn.clicked.connect(self.on_add_move_btn_clicked)
        self.undo_move_btn = PushButton(text=gt(Lng.UI_K_FF7B9E05BB))
        self.undo_move_btn.clicked.connect(self.on_undo_move_btn_clicked)
        self.pos_opt_row = MultiPushSettingCard(
            icon=FluentIcon.ROBOT, title=gt(Lng.UI_K_2B6BC0F293),
            btn_list=[
                self.screenshot_btn,
                self.add_move_btn,
                self.undo_move_btn,
            ]
        )
        control_layout.addWidget(self.pos_opt_row)

        self.debug_start_input = QSpinBox()
        self.debug_start_input.setMinimum(0)
        self.debug_start_input.setValue(0)
        self.debug_start_input.setMinimumWidth(80)
        self.debug_route_btn = PushButton(text=gt(Lng.UI_DEBUG))
        self.debug_route_btn.clicked.connect(self.on_debug_route_btn_clicked)
        self.debug_row = MultiPushSettingCard(
            icon=FluentIcon.ROBOT, title=gt(Lng.UI_DEBUG),
            content=gt(Lng.UI_START_STEP_SELECTION),
            btn_list=[
                self.debug_start_input,
                self.debug_route_btn,
            ]
        )
        control_layout.addWidget(self.debug_row)

        self.auto_add_click_pos_opt = SwitchSettingCard(
            icon=FluentIcon.ROBOT,
            title=gt(Lng.UI_K_A7392C9F64),
        )
        self.auto_add_click_pos_opt.setValue(True)
        control_layout.addWidget(self.auto_add_click_pos_opt)

        self.pos_label = QLabel()

        self.log_card = LogDisplayCard()
        control_layout.addWidget(self.log_card)

        control_layout.addStretch(1)
        return control_widget

    def _init_mini_map_display_panel(self) -> QWidget:
        display_widget = QWidget()
        display_layout = QVBoxLayout(display_widget)
        display_layout.setContentsMargins(0, 0, 0, 0)
        display_layout.setSpacing(12)

        self.mm_road_viewer = ClickImageLabel()
        display_layout.addWidget(self.mm_road_viewer)

        return display_widget

    def _init_large_map_display_panel(self) -> QWidget:
        display_widget = QWidget()
        display_layout = QVBoxLayout(display_widget)
        display_layout.setContentsMargins(0, 0, 0, 0)
        display_layout.setSpacing(12)

        self.lm_viewer = ImageViewerWidget()
        self.lm_viewer.point_clicked.connect(self.on_large_map_clicked)
        display_layout.addWidget(self.lm_viewer)

        return display_widget

    def on_interface_shown(self) -> None:
        VerticalScrollInterface.on_interface_shown(self)
        self.world_patrol_service.load_data()

        self.entry_combo_box.set_items(
            [ConfigItem(entry.entry_name, entry) for entry in self.world_patrol_service.entry_list],
            self.chosen_entry
        )
        self.update_area_opt()

        self._update_btn_display()

        self.ctx.listen_event(ContextKeyboardEventEnum.PRESS.value, self._on_key_press)
        self.log_card.start()

    def update_area_opt(self) -> None:
        if self.chosen_entry is not None:
            area_list = [ConfigItem(area.full_name, area) for area in self.world_patrol_service.get_area_list_by_entry(self.chosen_entry)]
        else:
            area_list = []
        self.area_combo_box.set_items(area_list, self.chosen_area)

    def _update_btn_display(self) -> None:
        has_area = self.chosen_area is not None
        has_large_map = self.large_map is not None
        has_route = self.chosen_route is not None
        has_tp_point = self.chosen_tp_icon is not None

        self.new_route_btn.setDisabled(not (has_area and has_tp_point))
        self.save_route_btn.setDisabled(not has_route)
        self.delete_route_btn.setDisabled(not has_route)
        self.cancel_route_btn.setDisabled(not has_route)
        self.edit_operations_btn.setDisabled(not has_route)
        self.debug_route_btn.setDisabled(not has_route)
        self.screenshot_btn.setDisabled(not has_large_map)
        self.add_move_btn.setDisabled(not has_route)
        self.undo_move_btn.setDisabled(not (has_route and len(self.chosen_route.op_list) > 0 if has_route else True))

    def on_interface_hidden(self) -> None:
        VerticalScrollInterface.on_interface_hidden(self)
        self.ctx.unlisten_all_event(self)
        self.log_card.stop()

    def on_entry_changed(self, idx: int) -> None:
        self.chosen_entry = self.entry_combo_box.itemData(idx)
        self.update_area_opt()

    def on_area_changed(self, idx: int) -> None:
        self.chosen_area = self.area_combo_box.itemData(idx)
        if self.chosen_area is not None:
            self._auto_load_large_map()
        self._update_btn_display()

    def _auto_load_large_map(self) -> None:
        """Automatically load large map for selected area"""
        self._load_chosen_large_map()

        if self.chosen_large_map.road_mask is None:
            self.large_map = None
            log.info(*log_nt('No map data'))
        else:
            # ，
            self.large_map = LargeMapSnapshot(
                world_patrol_large_map=self.chosen_large_map,
                pos_after_merge=Point(self.chosen_large_map.road_mask.shape[1] // 2, self.chosen_large_map.road_mask.shape[0] // 2)
            )
            log.info(*log_pt('Auto-loaded map: %(p0)s', self.chosen_area.full_name))

        # See code.
        self._update_tp_list()
        self._update_route_list()
        self._update_large_map_display()

    def _update_tp_list(self) -> None:
        """Update teleport point list"""
        tp_list = []
        if self.chosen_large_map is not None:
            # (template_id = map_icon_01)
            for icon in self.chosen_large_map.icon_list:
                if icon.template_id == 'map_icon_01':
                    display_name = icon.icon_name if icon.icon_name else f'传送点({icon.lm_pos.x}, {icon.lm_pos.y})'
                    tp_list.append(ConfigItem(display_name, icon))

        self.tp_combo_box.set_items(tp_list, self.chosen_tp_icon)

    def on_tp_changed(self, idx: int) -> None:
        """Teleport point selection changed"""
        self.chosen_tp_icon = self.tp_combo_box.itemData(idx)
        if self.chosen_route is not None:
            self.chosen_route.tp_name = self.chosen_tp_icon.icon_name
        self._update_btn_display()

    def _update_route_list(self) -> None:
        """Update route list"""
        route_list = []
        if self.chosen_area is not None:
            self.existing_routes = self.world_patrol_service.get_world_patrol_routes_by_area(self.chosen_area)
            for route in self.existing_routes:
                display_name = f'{route.idx:02d} - {route.tp_name} ({len(route.op_list)}步)'
                route_list.append(ConfigItem(display_name, route))

        self.route_combo_box.set_items(route_list, None)

    def on_route_changed(self, idx: int) -> None:
        """Route selection changed"""
        selected_route = self.route_combo_box.itemData(idx)
        if selected_route is not None:
            self.chosen_route = selected_route
            # See code.
            for i in range(self.tp_combo_box.count()):
                tp_icon = self.tp_combo_box.itemData(i)
                if tp_icon and tp_icon.icon_name == selected_route.tp_name:
                    self.tp_combo_box.setCurrentIndex(i)
                    self.chosen_tp_icon = tp_icon
                    break
            self.current_pos = self.world_patrol_service.get_route_last_pos(self.chosen_route)
            log.info(*log_pt('Load route: %(p0)s (%(p1)s steps)', selected_route.tp_name, len(selected_route.op_list)))
            self._update_large_map_display()
        self._update_btn_display()

    def on_new_route_btn_clicked(self) -> None:
        """New route button clicked"""
        if self.chosen_area is None:
            log.error(*log_nt('Please select an area first'))
            return

        if self.chosen_tp_icon is None:
            log.error(*log_nt('Please select a teleport point first'))
            return

        # idx
        next_idx = self.world_patrol_service.get_next_route_idx(self.chosen_area)

        # ，
        tp_name = self.chosen_tp_icon.icon_name
        self.chosen_route = WorldPatrolRoute(
            tp_area=self.chosen_area,
            tp_name=tp_name,
            idx=next_idx,
        )
        log.info(*log_pt('New route: %(p0)s - teleport: %(p1)s (idx: %(p2)s)', self.chosen_area.full_name, tp_name, next_idx))

        # See code.
        self.route_combo_box.setCurrentIndex(0)
        self._update_large_map_display()
        self._update_btn_display()

    def on_save_route_btn_clicked(self) -> None:
        """Save route button clicked"""
        if self.chosen_route is None:
            log.error(*log_nt('No route to save'))
            return

        success = self.world_patrol_service.save_world_patrol_route(self.chosen_route)
        if success:
            log.info(*log_pt('Route saved successfully: %(p0)s', self.chosen_route.tp_name))
            # See code.
            self._update_route_list()
        else:
            log.error(*log_nt('Route save failed'))

    def on_delete_route_btn_clicked(self) -> None:
        """Delete route button clicked"""
        if self.chosen_route is None:
            log.error(*log_nt('No route to delete'))
            return

        if self.chosen_route.idx == 0:
            log.error(*log_nt('Cannot delete unsaved route'))
            return

        success = self.world_patrol_service.delete_world_patrol_route(self.chosen_route)
        if success:
            # See code.
            self.chosen_route = None

            # See code.
            self._update_route_list()
            self.route_combo_box.setCurrentIndex(0)

            # See code.
            self._update_large_map_display()
            self._update_btn_display()

    def on_cancel_route_btn_clicked(self) -> None:
        """Cancel route editing button clicked"""
        if self.chosen_route is None:
            log.info(*log_nt('No route being edited'))
            return

        log.info(*log_pt('Cancel edit route: %(p0)s', self.chosen_route.tp_name))

        # See code.
        self.chosen_route = None

        # See code.
        self.route_combo_box.setCurrentIndex(-1)

        # See code.
        self.mini_map_pos_mr = None

        # See code.
        self._update_large_map_display()
        self._update_btn_display()

    def on_undo_move_btn_clicked(self) -> None:
        """Undo move operation button clicked"""
        if self.chosen_route is None:
            log.error(*log_nt('No route being edited'))
            return

        if not self.chosen_route.op_list:
            log.info(*log_nt('No backwardable operation in route'))
            return

        # See code.
        removed_op = self.chosen_route.op_list.pop()

        if removed_op.op_type == 'move' and len(removed_op.data) >= 2:
            log.info(*log_pt('Undo move operation: (%(p0)s, %(p1)s), remaining operations: %(p2)s', removed_op.data[0], removed_op.data[1], len(self.chosen_route.op_list)))
        else:
            log.info(*log_pt('Undo operation: %(p0)s, remaining operations: %(p1)s', removed_op.op_type, len(self.chosen_route.op_list)))

        # See code.
        self._update_large_map_display()
        self._update_btn_display()

    def _get_route_large_map_display(self) -> MatLike | None:
        """Get large map display with route visualization"""
        if self.large_map is None:
            return None

        # See code.
        to_display = cv2.cvtColor(self.large_map.road_mask, cv2.COLOR_GRAY2RGB)

        # See code.
        for icon in self.large_map.icon_list:
            template = self.ctx.template_loader.get_template('map', icon.template_id)
            if template is None:
                continue

            # See code.
            left_top_x = icon.lm_pos.x - template.raw.shape[1] // 2
            left_top_y = icon.lm_pos.y - template.raw.shape[0] // 2

            # (ROI)
            y_start, y_end = left_top_y, left_top_y + template.raw.shape[0]
            x_start, x_end = left_top_x, left_top_x + template.raw.shape[1]

            # See code.
            if (y_start >= 0 and y_end <= to_display.shape[0] and
                x_start >= 0 and x_end <= to_display.shape[1]):
                roi = to_display[y_start:y_end, x_start:x_end]
                mask_condition = template.mask > 0
                roi[mask_condition] = template.raw[mask_condition]

        # See code.
        if self.chosen_route is not None:
            # （）
            if self.chosen_tp_icon is not None:
                tp_pos = (self.chosen_tp_icon.lm_pos.x, self.chosen_tp_icon.lm_pos.y)
                cv2.circle(to_display, tp_pos, 20, [255, 255, 0], 4)  # See code.
                cv2.circle(to_display, tp_pos, 15, [0, 255, 255], 2)  # See code.

            # See code.
            move_points = []

            # See code.
            if self.chosen_tp_icon is not None:
                move_points.append((self.chosen_tp_icon.lm_pos.x, self.chosen_tp_icon.lm_pos.y))

            # See code.
            for op in self.chosen_route.op_list:
                if op.op_type == 'move' and len(op.data) >= 2:
                    try:
                        x = int(op.data[0])
                        y = int(op.data[1])
                        move_points.append((x, y))
                    except (ValueError, IndexError):
                        continue

            # See code.
            for i, point in enumerate(move_points):
                if i == 0:
                    # （）
                    continue
                else:
                    # See code.
                    cv2.circle(to_display, point, 8, [0, 255, 0], 2)
                    # See code.
                    cv2.putText(to_display, str(i), (point[0]-5, point[1]-10),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, [255, 0, 0], 2)

            # See code.
            for i in range(len(move_points) - 1):
                cv2.line(to_display, move_points[i], move_points[i + 1], [0, 255, 0], 2)

        return to_display

    def _on_key_press(self, event: ContextEventItem) -> None:
        key: str = event.data
        if key == '1':
            self.screenshot_requested.emit()
        elif key == '4':
            self.on_add_move_btn_clicked()
        elif key == '5':
            self.on_undo_move_btn_clicked()

    def on_screenshot_btn_clicked(self) -> None:
        if self.chosen_route is None:
            return
        if self.large_map is None:
            log.error(*log_nt('[Screenshot] Please select area to load map first'))
            return

        log.info(*log_nt('[Screenshot] Start'))
        _, screen = self.ctx.controller.screenshot()
        mini_map_wrapper = self.ctx.world_patrol_service.cut_mini_map(screen)
        self.mini_map = large_map_recorder_utils.create_mini_map_snapshot(self.ctx, mini_map_wrapper, 0.7)

        self._update_mini_map_display()
        log.info(*log_nt('[Screenshot] Done'))

        self.mini_map_pos_mr = large_map_recorder_utils.cal_pos(
            self.ctx,
            self.large_map,
            self.mini_map,
            self.current_pos,
            use_icon=True
        )
        if self.mini_map_pos_mr is not None:
            log.info(*log_pt('[Calc Coord] Current coord: %(p0)s', self.mini_map_pos_mr.center))
            self.chosen_route.add_move_operation(self.mini_map_pos_mr.center)
            self._update_large_map_display()
        else:
            log.info(*log_nt('[Calc Coord] Current coord calculation failed'))

        self._update_btn_display()

    def _update_mini_map_display(self) -> None:
        if self.mini_map is not None:
            self.mm_road_viewer.set_image(large_map_recorder_utils.get_mini_map_display(self.ctx, self.mini_map))

    def on_overlap_btn_clicked(self) -> None:
        """Overlap button clicked"""
        if self.chosen_large_map is None:
            return

        log.info(*log_nt('[Overlap] Change overlap display mode'))
        self.overlap_mode = (self.overlap_mode + 1) % 2
        self._update_large_map_display()

    def on_add_move_btn_clicked(self) -> None:
        """Add move operation to route"""
        if self.chosen_route is None:
            log.error(*log_nt('Please create a new route first'))
            return

        if self.mini_map_pos_mr is not None:
            pos = self.mini_map_pos_mr.center
        else:
            pos = self.current_pos
        self.chosen_route.add_move_operation(pos)

        log.info(*log_pt('[Add move] Coordinates: (%(p0)s, %(p1)s), current route operations: %(p2)s', pos.x, pos.y, len(self.chosen_route.op_list)))

        # ，
        self.mini_map_pos_mr = None
        self._update_large_map_display()
        self._update_btn_display()

    def _update_large_map_display(self) -> None:
        # See code.
        to_display = self._get_route_large_map_display()

        if to_display is None:
            return

        self.lm_viewer.set_image(to_display)

    def on_large_map_clicked(self, x: int, y: int) -> None:
        clicked_point = Point(x, y)

        # See code.
        self.current_pos = clicked_point
        self.mini_map_pos_mr = None
        if self.auto_add_click_pos_opt.btn.checked:
            self.on_add_move_btn_clicked()
        log.info(*log_nt('[Position] Updated to click position'))
        self._update_large_map_display()

    def _load_chosen_large_map(self) -> None:
        """
        Returns:
            None
        """
        if self.chosen_area is None:
            return
        chosen_large_map = self.world_patrol_service.get_large_map_by_area_full_id(self.chosen_area.full_id)
        if chosen_large_map is None:
            self.chosen_large_map = WorldPatrolLargeMap(
                self.chosen_area.full_id,
                None,
                [],
            )
        else:
            self.chosen_large_map = WorldPatrolLargeMap(
                chosen_large_map.area_full_id,
                None if chosen_large_map.road_mask is None else chosen_large_map.road_mask.copy(),
                [] + chosen_large_map.icon_list
            )

    def on_debug_route_btn_clicked(self) -> None:
        if self.chosen_route is None:
            return
        self.ctx.world_patrol_service.load_data()
        if self.debug_runner.op is not None:
            self.debug_runner.op

        self.debug_runner.op = WorldPatrolRunRoute(self.ctx, self.chosen_route,
                                                   start_idx=self.debug_start_input.value())
        self.debug_runner.start()

    def on_edit_operations_btn_clicked(self) -> None:
        """Edit operations button clicked"""
        if self.chosen_route is None:
            log.error(*log_nt('Please select a route first'))
            return

        # See code.
        dialog = RouteOperationEditorDialog(self.chosen_route.op_list, self)
        dialog.operations_updated.connect(self._on_operations_updated)
        dialog.exec()

    def _on_operations_updated(self, updated_op_list: list) -> None:
        """Processing after operation list update"""
        if self.chosen_route is None:
            return

        # See code.
        self.chosen_route.op_list = updated_op_list

        # See code.
        self._update_large_map_display()

        # See code.
        self._update_btn_display()

        log.info(*log_pt('Route operations updated, current operation count: %(p0)s', len(self.chosen_route.op_list)))
