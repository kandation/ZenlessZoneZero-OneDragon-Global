import re

from one_dragon.base.geometry.point import Point
from one_dragon.base.geometry.rectangle import Rect
from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from zzz_od.application.suibian_temple.suibian_temple_config import SuibianTempleConfig
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class SuibianTempleGoodGoods(ZOperation):

    def __init__(self, ctx: ZContext):
        """
        Suibian Temple - Good Goods

Must be called from Suibian Temple main screen. Returns to Suibian Temple main screen after completion.

Steps:
1. Go to Neighborhood Streets
2. Enter Good Goods store
3. Purchase Boo Energy Plug-in
4. Return to Suibian Temple main screen

Args:
    ctx: context
        """
        ZOperation.__init__(self, ctx,
                            op_name=f'{gt(Lng.GAME_K_4FF67D888A, "game")} {gt(Lng.GAME_K_9CE557018E, "game")}')

        self.config: SuibianTempleConfig = self.ctx.run_context.get_config(
            app_id='suibian_temple',
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )

        self.purchased_count: int = 0  # See code.

    @operation_node(Lng.OP_K_75D7903BC5, is_start_node=True, node_max_retry_times=5)
    def goto_linli_jiefang(self) -> OperationRoundResult:
        # ，
        if self.round_by_ocr(self.last_screenshot, '好物铺').is_success:
            return self.round_success(status=Lng.OP_K_12D658166E)

        # See code.
        result = self.round_by_ocr_and_click(self.last_screenshot, '邻里街坊')
        if result.is_success:
            return self.round_wait(status=result.status, wait=1.5)

        return self.round_retry(status=Lng.STATUS_K_79305BDF3C, wait=1)

    @node_from(from_name=Lng.OP_K_75D7903BC5)
    @operation_node(Lng.OP_K_12D658166E, node_max_retry_times=5)
    def goto_good_goods(self) -> OperationRoundResult:
        """Enter Good Goods from Neighbors"""
        # See code.
        if self.round_by_ocr(self.last_screenshot, '经营购置').is_success:
            return self.round_success(status=Lng.OP_K_9D9262EB5C)
        # See code.
        result = self.round_by_ocr_and_click(self.last_screenshot, '好物铺')
        if result.is_success:
            return self.round_wait(status=result.status, wait=2)

        return self.round_retry(status=Lng.STATUS_K_C275D6D724, wait=1)

    @node_from(from_name=Lng.OP_K_12D658166E)
    @node_from(from_name=Lng.OP_K_9D9262EB5C, status=Lng.STATUS_K_C70316D813)
    @operation_node(Lng.OP_K_9D9262EB5C)
    def process_good_goods(self) -> OperationRoundResult:
        """Execute the product purchase logic"""
        # See code.
        if self.round_by_ocr(self.last_screenshot, '获得').is_success:
            confirm_result = self.round_by_ocr_and_click(self.last_screenshot, '确认')
            if not confirm_result.is_success:
                return self.round_retry(status=Lng.STATUS_K_86274C47C4)
            self.purchased_count += 1
            log.info(*log_pt('Successfully purchased item #%(p0)s', self.purchased_count))
            return self.round_success(status=Lng.STATUS_K_68209B8D88)

        # See code.
        if self.round_by_ocr(self.last_screenshot, '兑换确认').is_success:
            # See code.
            start_point = Point(755, 672)
            end_point = Point(1300, 672)
            self.ctx.controller.drag_to(start=start_point, end=end_point, duration=2)

            # See code.
            confirm_result = self.round_by_ocr_and_click(self.last_screenshot, '确认')
            if not confirm_result.is_success:
                return self.round_retry(status=Lng.STATUS_K_1DF6BF657C)

            # ""
            return self.round_wait(status='已确认兑换', wait=2)

        # ，
        ocr_result_map = self.ctx.ocr.run_ocr(self.last_screenshot)

        # See code.
        plugin_mrls = []
        for ocr_result, mrl in ocr_result_map.items():
            if '邦布能源插件' in ocr_result and mrl.max is not None:
                plugin_mrls.append(mrl)

        if not plugin_mrls:
            # ，
            change_tab_result = self.round_by_ocr_and_click(self.last_screenshot, '经营购置')
            if change_tab_result.is_success:
                return self.round_wait(status='切换到经营购置', wait=1)
            else:
                # ，，
                return self.round_success(status=Lng.STATUS_K_1CACAB636B)

        # （，）
        leftmost_bottom_plugin = min(plugin_mrls,
                                     key=lambda x: (x.max.rect.x1, -x.max.rect.y2))

        # 500（）
        plugin_rect = leftmost_bottom_plugin.max.rect

        # ""
        plugin_ocr_map = self.ctx.ocr.crop_and_run_ocr(self.last_screenshot, plugin_rect)
        for ocr_text, mrl in plugin_ocr_map.items():
            if '已售罄' in ocr_text or '售罄' in ocr_text:
                return self.round_success(status=Lng.STATUS_K_86F44DDE46)

        # See code.
        screen_height = self.last_screenshot.shape[0]  # See code.
        price_search_rect = Rect(plugin_rect.x1 - 20, plugin_rect.y2, plugin_rect.x2 + 20, screen_height)

        # OCR
        price_ocr_map = self.ctx.ocr.crop_and_run_ocr(self.last_screenshot, price_search_rect)

        has_price = False
        # See code.
        for ocr_text in price_ocr_map.keys():
            # 500
            price_patterns = ['500', '5OO', '50O', 'S00', 'soo', '5oo']
            for pattern in price_patterns:
                if pattern.lower() in ocr_text.lower():
                    has_price = True
                    break
            if has_price:
                break

            # （）
            if any(char.isdigit() for char in ocr_text):
                # (Lv., )
                if not any(level_word in ocr_text.lower() for level_word in ['lv', '等级', 'level']):
                    # 3，
                    numbers = re.findall(r'\d+', ocr_text)
                    for num in numbers:
                        if len(num) >= 3:  # 3
                            has_price = True
                            break

        if not has_price:
            # ，
            return self.round_success(status=Lng.STATUS_K_86F44DDE46)

        # ，，
        click_result = self.ctx.controller.click(leftmost_bottom_plugin.max.rect.center)
        if not click_result:
            return self.round_retry(status=Lng.STATUS_K_DFE14B4244)

        # ""
        return self.round_wait(status='已点击邦布能源插件', wait=1.5)

    @node_from(from_name=Lng.OP_K_9D9262EB5C, status=Lng.STATUS_K_86F44DDE46)
    @node_from(from_name=Lng.OP_K_9D9262EB5C, status=Lng.STATUS_K_68209B8D88)
    @node_from(from_name=Lng.OP_K_9D9262EB5C, status=Lng.STATUS_K_1CACAB636B)
    @operation_node(Lng.OP_K_57B1FBBE42)
    def exit_goodgoods(self) -> OperationRoundResult:
        if self.round_by_ocr(self.last_screenshot, '邻里街坊').is_success:
            return self.round_success(status=Lng.STATUS_K_089260A1F4)

        # ：
        result = self.round_by_find_and_click_area(self.last_screenshot, '菜单', '返回')
        if result.is_success:
            return self.round_wait(status='点击左上角返回', wait=1)

        return self.round_retry(status=Lng.STATUS_K_F75F47EF35, wait=1)

    @node_from(from_name=Lng.OP_K_57B1FBBE42)
    @operation_node(Lng.OP_K_A4C6E4E021)
    def back_to_entry(self) -> OperationRoundResult:
        current_screen_name = self.check_and_update_current_screen(self.last_screenshot, screen_name_list=['随便观-入口'])
        if current_screen_name is not None:
            return self.round_success()

        result = self.round_by_find_and_click_area(self.last_screenshot, '菜单', '返回')
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)
        else:
            return self.round_retry(status=result.status, wait=1)


def __debug():
    ctx = ZContext()
    ctx.init_by_config()
    ctx.run_context.start_running()
    ctx.run_context.current_instance_idx = ctx.current_instance_idx
    ctx.run_context.current_app_id = 'suibian_temple'
    ctx.run_context.current_group_id = 'one_dragon'
    op = SuibianTempleGoodGoods(ctx)
    op.execute()


if __name__ == '__main__':
    __debug()
