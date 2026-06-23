import re

from one_dragon.base.geometry.point import Point
from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.matcher.ocr.ocr_match_result import OcrMatchResult
from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils import str_utils, cal_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from zzz_od.application.suibian_temple.suibian_temple_config import SuibianTempleConfig
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class SuibianTempleCraftDispatch(ZOperation):

    def __init__(
        self,
        ctx: ZContext,
        from_craft: bool,
        chosen_item_list: list[str],
    ):
        """
        Suibian Temple - Craft - Dispatch

Must be called from Suibian Temple crafting workshop product and Boo selection page. Exits this page after completion.
Return data=done_craft in result.

Steps:
1. Handle Boo insufficient energy or no Boo selected, select a Boo. If unable to select, exit.
2. Select a product with materials available to craft. If unable to select, exit.
3. Click 'Start Crafting', handle subsequent popup confirmations.
        """
        ZOperation.__init__(
            self, ctx, op_name=f"{gt(Lng.GAME_K_4FF67D888A, 'game')} {gt(Lng.OP_K_C102373506, 'game')}"
        )
        self.config: SuibianTempleConfig = self.ctx.run_context.get_config(
            app_id="suibian_temple",
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

        self.from_craft: bool = from_craft  # ，

        self.current_bangboo_idx: int = 1  # See code.
        self.bangboo_dispatch_clicked: bool = False  # See code.
        self.last_item_list: list[str] = []  # See code.
        self.chosen_item_list: list[str] = chosen_item_list  # See code.
        self.scroll_after_choose: bool = False  # See code.
        self.drag_times: int = 0  # See code.

        self.done_craft: bool = False  # See code.

    @operation_node(Lng.OP_K_8F5E3E8AB3, node_max_retry_times=1, is_start_node=True)
    def check_bangboo(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '邦布电量不足',
            '未选择邦布',
            '请先选择邦布',
        ]
        return self.round_by_ocr_and_click_by_priority(
            target_cn_list,
            success_wait=1,
            retry_wait=0.5,
        )

    @node_from(from_name=Lng.OP_K_8F5E3E8AB3)
    @operation_node(Lng.OP_K_61670CB82D)
    def open_choose_bangboo(self) -> OperationRoundResult:
        self.current_bangboo_idx = 2
        return self.round_by_click_area('随便观-制造坊', '区域-选择邦布',
                                        success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_61670CB82D)
    @node_from(from_name=Lng.OP_K_5F49AE8A89, status=Lng.STATUS_K_7D7BA1DD8E)
    @operation_node(Lng.OP_K_050BCDE168)
    def choose_bangboo(self) -> OperationRoundResult:
        while True:
            if self.current_bangboo_idx > 8:
                return self.round_success(status=Lng.STATUS_K_F99AAE7FCC)
            area = self.ctx.screen_loader.get_area('随便观-制造坊', f'区域-邦布-{self.current_bangboo_idx}')

            is_working: bool = False
            ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(self.last_screenshot)
            for ocr_result in ocr_result_list:
                if not (
                    ocr_result.data == gt(Lng.OP_K_F59D2BFD35)
                    or ocr_result.data == gt(Lng.OP_K_B300285148)
                    or ocr_result.data == gt(Lng.OP_K_B793D3F0F3)
                ):
                    continue
                if cal_utils.cal_overlap_percent(ocr_result.rect, area.rect, base=ocr_result.rect) > 0.7:
                    is_working = True
                    break

            if is_working:
                self.current_bangboo_idx += 1
            else:
                break

        self.ctx.controller.click(area.center)
        return self.round_success(status=Lng.STATUS_K_2129E5C52E)

    @node_from(from_name=Lng.OP_K_050BCDE168, status=Lng.STATUS_K_2129E5C52E)
    @operation_node(Lng.OP_K_5F49AE8A89)
    def click_bangboo_dispatch(self) -> OperationRoundResult:
        if self.bangboo_dispatch_clicked:
            result = self.round_by_find_area(
                screen=self.last_screenshot,
                screen_name='随便观-制造坊',
                area_name='按钮-街区'
            )
            if result.is_success:
                self.current_bangboo_idx += 1
                return self.round_success(status=Lng.STATUS_K_7D7BA1DD8E)
            else:
                return self.round_success(status=Lng.STATUS_K_CB9718E12B)

        target_cn_list: list[str] = [
            '确认派驻',
        ]
        result = self.round_by_ocr_and_click_by_priority(target_cn_list)
        if result.is_success:
            self.bangboo_dispatch_clicked = True
            return self.round_wait(status=result.status, wait=1)
        else:
            return self.round_retry(status=result.status, wait=1)

    @node_from(from_name=Lng.OP_K_8F5E3E8AB3, success=False)
    @node_from(from_name=Lng.OP_K_050BCDE168, status=Lng.STATUS_K_F99AAE7FCC)
    @node_from(from_name=Lng.OP_K_5F49AE8A89, status=Lng.STATUS_K_CB9718E12B)
    @operation_node(Lng.OP_K_43D1E28AE3)
    def choose_item(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '所需材料不足',
            '邦布电量不足',
            '未选择邦布',
            '请先选择邦布',  # See code.
        ]
        result = self.round_by_ocr_and_click_by_priority(target_cn_list)
        if not result.is_success:
            return self.round_success(status=Lng.STATUS_K_EE0CBF81C7)
        if result.status in ['邦布电量不足', '未选择邦布']:
            return self.round_success(status=result.status)

        if not self.from_craft:  # See code.
            return self.round_success(status=result.status)

        # See code.
        area = self.ctx.screen_loader.get_area('随便观-制造坊', '区域-商品列表')
        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
            self.last_screenshot,
            rect=area.rect,
            color_range=[[230, 230, 230], [255, 255, 255]],
        )
        goods_ocr_result_list: list[OcrMatchResult] = []  # See code.

        for ocr_result in ocr_result_list:
            # See code.
            ocr_word: str = re.sub(r'\d+', '', ocr_result.data)
            if len(ocr_word) == 0:  # See code.
                continue

            goods_ocr_result_list.append(ocr_result)

        ocr_result_list = self.ctx.ocr_service.get_ocr_result_list(
            self.last_screenshot,
            rect=area.rect,
        )
        can_make_pos_list: list[Rect] = []  # See code.

        for ocr_result in ocr_result_list:
            # See code.
            ocr_word: str = re.sub(r'\d+', '', ocr_result.data)
            if len(ocr_word) == 0:  # See code.
                continue

            can_make_idx = str_utils.find_best_match_by_difflib(ocr_word, ['可制造'])
            if can_make_idx is not None and can_make_idx >= 0:
                can_make_pos_list.append(ocr_result.rect)

        # See code.
        can_make_goods_list: list[OcrMatchResult] = []
        for ocr_result in goods_ocr_result_list:
            can_make: bool = False
            for can_make_pos in can_make_pos_list:
                # See code.
                if not can_make_pos.center.x > ocr_result.rect.center.x:
                    continue
                # See code.
                if not abs(can_make_pos.center.y - ocr_result.rect.center.y) < 20:
                    continue
                can_make = True
                break
            if can_make:
                can_make_goods_list.append(ocr_result)

        # See code.
        for ocr_result in can_make_goods_list:
            if ocr_result.data in self.chosen_item_list:
                continue
            self.scroll_after_choose = False
            self.chosen_item_list.append(ocr_result.data)
            self.ctx.controller.click(ocr_result.right_bottom + Point(50, 0))  # See code.
            return self.round_wait(status='选择下一个商品', wait=1)

        # See code.
        new_item_list: list[str] = [i.data for i in goods_ocr_result_list]
        with_new_item: bool = False  # See code.
        for new_item in new_item_list:
            old_idx = str_utils.find_best_match_by_difflib(new_item, self.last_item_list)
            if old_idx is not None and old_idx >= 0:
                continue
            with_new_item = True
            break
        self.last_item_list = new_item_list
        log.info(*log_nt('Current item %(p0)s', p0=new_item_list))

        if self.drag_times >= self.config.craft_drag_times:
            return self.round_success(status=Lng.STATUS_K_52E3944627, wait=1)
        if not with_new_item and self.scroll_after_choose:
            return self.round_success(status=Lng.STATUS_K_694086CFE8, wait=1)
        else:
            self.drag_times += 1
            self.scroll_after_choose = True
            start = area.center
            end = start + Point(0, -300)
            self.ctx.controller.drag_to(start=start, end=end)
            return self.round_wait(status='滑动找未选择过的商品', wait=1)

    @node_from(from_name=Lng.OP_K_43D1E28AE3, status=Lng.STATUS_K_EE0CBF81C7)
    @operation_node(Lng.OP_K_741D3A99F0)
    def click_start_crafting(self) -> OperationRoundResult:
        target_cn_list: list[str] = [
            '开始制造',
            '调整计划',
        ]
        result = self.round_by_ocr_and_click_by_priority(target_cn_list, success_wait=1, retry_wait=1)
        self.done_craft = result.is_success
        return result

    @node_from(from_name=Lng.OP_K_43D1E28AE3, success=False)
    @node_from(from_name=Lng.OP_K_43D1E28AE3, status=Lng.STATUS_K_694086CFE8)
    @node_from(from_name=Lng.OP_K_43D1E28AE3, status=Lng.STATUS_K_52E3944627)
    @node_from(from_name=Lng.OP_K_43D1E28AE3, status=Lng.STATUS_K_6A1214234D)
    @node_from(from_name=Lng.OP_K_43D1E28AE3, status=Lng.STATUS_K_D142962CD9)
    @node_from(from_name=Lng.OP_K_43D1E28AE3, status=Lng.STATUS_K_4958D544BB)
    @node_from(from_name=Lng.OP_K_741D3A99F0)
    @node_from(from_name=Lng.OP_K_741D3A99F0, success=False)
    @operation_node(Lng.OP_K_728FF4FC2F)
    def back_at_last(self) -> OperationRoundResult:
        if self.from_craft:
            current_screen_name = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['随便观-制造坊'])
            if current_screen_name is not None:
                return self.round_success(status=current_screen_name, data=self.done_craft)
        else:
            result = self.round_by_find_area(self.last_screenshot, screen_name='随便观-饮茶仙', area_name='按钮-制造')
            if result.is_success:
                return self.round_success(status=result.status, data=self.done_craft)

        # (、)
        target_cn_list: list[str] = [
            '确认',
        ]
        result = self.round_by_ocr_and_click_by_priority(target_cn_list)
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)

        result = self.round_by_find_and_click_area(self.last_screenshot, '菜单', '返回')
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)
        else:
            return self.round_retry(status=result.status, wait=1, data=False)


def __debug():
    ctx = ZContext()
    ctx.init_by_config()
    ctx.init_ocr()
    ctx.run_context.start_running()
    ctx.run_context.current_instance_idx = ctx.current_instance_idx
    ctx.run_context.current_app_id = 'suibian_temple'
    ctx.run_context.current_group_id = 'one_dragon'
    op = SuibianTempleCraftDispatch(ctx, from_craft=False, chosen_item_list=[],)
    op.execute()


if __name__ == '__main__':
    __debug()
