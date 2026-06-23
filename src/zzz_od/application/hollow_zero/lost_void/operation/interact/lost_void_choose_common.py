import time
import re

from cv2.typing import MatLike
from typing import Optional

from one_dragon.base.geometry.point import Point
from one_dragon.base.matcher.match_result import MatchResult
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.base.screen import screen_utils
from one_dragon.utils import cv2_utils, str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from zzz_od.application.hollow_zero.lost_void.operation.interact.lost_void_artifact_pos import LostVoidArtifactPos
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class LostVoidChooseCommon(ZOperation):

    def __init__(self, ctx: ZContext):
        """
        :param ctx:
        """
        ZOperation.__init__(self, ctx, op_name='迷失之地-通用选择')

        self.to_choose_artifact: bool = False  # See code.
        self.to_choose_gear: bool = False  # See code.
        self.to_choose_gear_branch: bool = False  # See code.
        self.to_choose_num: int = 1  # （）
        self.chosen_idx_list: list[int] = []  # See code.
        self.fallback_click_count: int = 0  # ，
        self.last_choose_target_num: int = 0  # ，

    @operation_node(Lng.UI_SELECT, is_start_node=True)
    def choose_artifact(self) -> OperationRoundResult:
        area = self.ctx.screen_loader.get_area('迷失之地-通用选择', '文本-详情')
        self.ctx.controller.mouse_move(area.center + Point(0, 100))
        time.sleep(0.1)

        art_list, chosen_list = self.get_artifact_pos(self.last_screenshot)
        if self.to_choose_num <= 0:
            self.fallback_click_count = 0
            self.last_choose_target_num = 0
        if self.to_choose_num > 0:
            if self.last_choose_target_num != self.to_choose_num:
                self.fallback_click_count = 0
                self.last_choose_target_num = self.to_choose_num
            chosen_cnt = self.get_effective_chosen_count(self.last_screenshot, chosen_list, self.to_choose_num)
            log.info(*log_pt('Selection overview: required selected count=%(p0)s, selected count=%(p1)s, available count=%(p2)s', self.to_choose_num, chosen_cnt, len(art_list)))
            if chosen_cnt >= self.to_choose_num:
                return self.click_confirm()

            # ：NEW ->  ->  ->
            # “”，。
            if len(art_list) > 0 and self.select_by_layers(self.to_choose_num):
                return self.click_confirm()

            # ：，。
            self.try_choose_by_click_name_text(target_num=self.to_choose_num)

            # ：，“1/2”/。
            _, latest_screen = self.ctx.controller.screenshot()
            _, final_chosen_list = self.get_artifact_pos(latest_screen)
            final_chosen_cnt = self.get_effective_chosen_count(latest_screen, final_chosen_list, self.to_choose_num)
            if final_chosen_cnt < self.to_choose_num:
                return self.round_retry(
                    status=f'未选满 目标={self.to_choose_num} 当前={final_chosen_cnt}',
                    wait=0.5
                )

        return self.click_confirm()

    def select_by_layers(self, target_num: int) -> bool:
        # ：
        # 1) NEW（）
        # 2)
        # 3) ，
        for _ in range(12):
            _, current_screen = self.ctx.controller.screenshot()
            can_choose_list, chosen_list = self.get_artifact_pos(current_screen)
            chosen_cnt = self.get_effective_chosen_count(current_screen, chosen_list, target_num)
            if chosen_cnt >= target_num:
                return True

            remain_cnt = target_num - chosen_cnt
            available_list = [i for i in can_choose_list if i.can_choose]
            if len(available_list) == 0:
                continue

            new_list: list[LostVoidArtifactPos] = []
            if self.ctx.lost_void.challenge_config.artifact_priority_new:
                new_list = self.sort_candidates([i for i in available_list if i.is_new])

            priority_list: list[LostVoidArtifactPos] = []
            if self.has_priority_rule():
                # See code.
                priority_list = self.ctx.lost_void.get_artifact_by_priority(
                    available_list, len(available_list),
                    consider_priority_1=True,
                    consider_priority_2=True,
                    consider_not_in_priority=False,
                    consider_priority_new=False,
                )

            merged_list: list[LostVoidArtifactPos] = []
            used_center_set: set[tuple[int, int]] = set()
            for item in new_list + priority_list:
                key = (item.rect.center.x, item.rect.center.y)
                if key in used_center_set:
                    continue
                used_center_set.add(key)
                merged_list.append(item)

            if len(merged_list) == 0:
                log.info(*log_pt('Combination select: no clickable candidate in priority layer, need=%(p0)s selected=%(p1)s available=%(p2)s, will fallback', target_num, chosen_cnt, len(available_list)))
                return False

            new_text = ', '.join([i.artifact.display_name for i in new_list]) if len(new_list) > 0 else '无'
            priority_text = ', '.join([i.artifact.display_name for i in priority_list]) if len(priority_list) > 0 else '无'
            merged_text = ', '.join([i.artifact.display_name for i in merged_list]) if len(merged_list) > 0 else '无'
            log.info(*log_pt('Combination select: need=%(p0)s selected=%(p1)s still need=%(p2)s available=%(p3)s new=%(p4)s priority=%(p5)s merged=%(p6)s', target_num, chosen_cnt, remain_cnt, len(available_list), new_text, priority_text, merged_text))

            target = merged_list[0]
            log.info(*log_pt('Combination select: this round click %(p0)s @(%(p1)s,%(p2)s)', target.artifact.display_name, target.rect.center.x, target.rect.center.y))
            self.ctx.controller.click(target.rect.center)
            self.fallback_click_count += 1
            time.sleep(0.3)
            if self._reached_target_choose_num(target_num):
                return True

        _, final_screen = self.ctx.controller.screenshot()
        _, final_chosen_list = self.get_artifact_pos(final_screen)
        final_chosen_cnt = self.get_effective_chosen_count(final_screen, final_chosen_list, target_num)
        return final_chosen_cnt >= target_num

    def _reached_target_choose_num(self, target_num: int) -> bool:
        for _ in range(3):
            _, latest_screen = self.ctx.controller.screenshot()
            _, chosen_list = self.get_artifact_pos(latest_screen)
            chosen_cnt = self.get_effective_chosen_count(latest_screen, chosen_list, target_num)
            if chosen_cnt >= target_num:
                return True
            time.sleep(0.2)
        return False

    def has_priority_rule(self) -> bool:
        cfg = self.ctx.lost_void.challenge_config
        if cfg is None:
            return False
        if len(self.ctx.lost_void.dynamic_priority_list) > 0:
            return True
        if len(cfg.artifact_priority) > 0:
            return True
        if len(cfg.artifact_priority_2) > 0:
            return True
        return False

    def sort_candidates(self, candidate_list: list[LostVoidArtifactPos]) -> list[LostVoidArtifactPos]:
        if len(candidate_list) <= 1:
            return candidate_list

        level_rank = {'S': 0, 'A': 1, 'B': 2}
        return sorted(
            candidate_list,
            key=lambda i: (
                0 if i.is_primary_name else 1,
                level_rank.get(i.artifact.level, 9),
                i.rect.center.x,
                i.rect.center.y,
            )
        )

    def click_confirm(self) -> OperationRoundResult:
        _, latest_screen = self.ctx.controller.screenshot()
        result = self.round_by_find_and_click_area(
            screen=latest_screen,
            screen_name='迷失之地-通用选择',
            area_name='按钮-确定',
            success_wait=1,
            retry_wait=1
        )
        if result.is_success:
            self.ctx.lost_void.priority_updated = False
            log.info(*log_nt('Collection selected, priority update flag set'))
            return self.round_success(result.status)
        else:
            return self.round_retry(result.status, wait=1)

    def try_choose_by_click_name_text(self, target_num: int | None = None) -> bool:
        """
        Fallback selection:
1. Get the OCR text block of "area-collection name"
2. First round: click each one, after each click check "has same faction gear"
3. If first round misses, second round: click each one, after each click check "selected"
        """
        if target_num is not None:
            return self.try_fill_by_can_choose(target_num)

        _, current_screen = self.ctx.controller.screenshot()
        click_target_list = self.get_name_text_click_target_list(current_screen)
        if len(click_target_list) == 0:
            log.info(*log_nt('Cannot identify collection item, fallback click did not recognize collection name text block'))
            return False

        clicked_any = False

        log.info(*log_pt('Cannot identify collection item, fallback first round, text blocks count=%(p0)s', len(click_target_list)))
        for target_idx, target in enumerate(click_target_list):
            self.ctx.controller.click(target.center)
            clicked_any = True
            time.sleep(0.3)

            _, clicked_screen = self.ctx.controller.screenshot()
            if self.has_same_style_selected(clicked_screen):
                log.info(*log_pt('Fallback click collection success, first round hit same school weapon, %(p0)s/%(p1)s', target_idx + 1, len(click_target_list)))
                return True

        log.info(*log_pt('Cannot identify collection item, fallback second round, text blocks count=%(p0)s', len(click_target_list)))
        for target_idx, target in enumerate(click_target_list):
            self.ctx.controller.click(target.center)
            clicked_any = True
            time.sleep(0.3)

            _, clicked_screen = self.ctx.controller.screenshot()
            if self.has_selected(clicked_screen):
                log.info(*log_pt('Fallback click collection success, second round hit selected, %(p0)s/%(p1)s', target_idx + 1, len(click_target_list)))
                return True

        _, final_screen = self.ctx.controller.screenshot()
        if self.has_selected(final_screen):
            log.info(*log_nt('Fallback click collection success, detected selected after second round ends'))
            return True

        log.info(*log_nt('Cannot identify collection item, two rounds of fallback ended without detecting target marker'))
        return False

    def try_fill_by_can_choose(self, target_num: int) -> bool:
        """
        Fallback in selection quantity scenario:
Only click currently selectable (can_choose) candidates to avoid overwriting already selected ones.
After each click, re-screenshot and recalculate until reaching required selection count or candidates exhausted.
        """
        tried_center_list: list[Point] = []

        for _ in range(12):
            _, current_screen = self.ctx.controller.screenshot()
            can_choose_list, chosen_list = self.get_artifact_pos(current_screen)
            chosen_cnt = self.get_effective_chosen_count(current_screen, chosen_list, target_num)
            if chosen_cnt >= target_num:
                log.info(*log_nt('Fallback click collection success, reached target count via can_choose'))
                return True

            candidate_list = self.sort_candidates([i for i in can_choose_list if i.can_choose])
            target = None
            for candidate in candidate_list:
                duplicated = False
                for tried_center in tried_center_list:
                    if abs(candidate.rect.center.x - tried_center.x) < 40 and abs(candidate.rect.center.y - tried_center.y) < 40:
                        duplicated = True
                        break
                if not duplicated:
                    target = candidate
                    break

            if target is None:
                break

            self.ctx.controller.click(target.rect.center)
            tried_center_list.append(target.rect.center)
            self.fallback_click_count += 1
            time.sleep(0.3)

        _, final_screen = self.ctx.controller.screenshot()
        _, chosen_after = self.get_artifact_pos(final_screen)
        chosen_after_cnt = self.get_effective_chosen_count(final_screen, chosen_after, target_num)
        if chosen_after_cnt >= target_num:
            log.info(*log_nt('Fallback click collection success, reached target count after can_choose ends'))
            return True

        log.info(*log_nt('Fallback click collection end, can_choose candidates exhausted without reaching target count'))
        return False

    def get_effective_chosen_count(
        self,
        screen: MatLike,
        chosen_list: list[LostVoidArtifactPos],
        target_num: int | None = None,
    ) -> int:
        """
        Get selected count:
1. Prefer using x count from button "Confirm (x/y)"
2. When button count unrecognizable, fallback to click count of this round.
        """
        confirm_cnt = self._get_chosen_count_from_confirm_button(screen, target_num)
        if confirm_cnt is not None:
            # ，，。
            self.fallback_click_count = confirm_cnt
            return confirm_cnt
        log.debug(*log_pt('Button count miss, fallback click count=%(p0)s', self.fallback_click_count))
        return self.fallback_click_count

    def _get_chosen_count_from_confirm_button(self, screen: MatLike, target_num: int | None = None) -> int | None:
        area = self.ctx.screen_loader.get_area('迷失之地-通用选择', '按钮-确定')
        ocr_result_map = self.ctx.ocr_service.get_ocr_result_map(
            image=screen,
            rect=area.rect,
            crop_first=True
        )

        chosen_cnt: int | None = None
        for text in ocr_result_map.keys():
            normalized = text.strip().replace('（', '(').replace('）', ')')
            match = re.search(r'(\d+)\s*/\s*(\d+)', normalized)
            if match is None:
                continue
            current_cnt = int(match.group(1))
            total_cnt = int(match.group(2))
            if target_num is not None and total_cnt != target_num:
                log.debug(*log_pt('Button count ignore: text=%(p0)s, parsed=%(p1)s/%(p2)s, target=%(p3)s', text, current_cnt, total_cnt, target_num))
                continue
            if chosen_cnt is None or current_cnt > chosen_cnt:
                chosen_cnt = current_cnt

        if chosen_cnt is not None:
            log.debug(*log_pt('Button count hit: selected=%(p0)s, target=%(p1)s', chosen_cnt, target_num))
        return chosen_cnt

    def get_name_text_click_target_list(self, screen: MatLike) -> list[MatchResult]:
        area = self.ctx.screen_loader.get_area('迷失之地-通用选择', '区域-藏品名称')
        ocr_result_map = self.ctx.ocr_service.get_ocr_result_map(
            image=screen,
            rect=area.rect,
            crop_first=True
        )

        all_result_list: list[MatchResult] = []
        for text, mrl in ocr_result_map.items():
            if len(text.strip()) == 0:
                continue
            for mr in mrl:
                all_result_list.append(mr)

        all_result_list.sort(key=lambda i: (i.center.x, i.center.y))

        # OCR，X，
        result_list: list[MatchResult] = []
        for mr in all_result_list:
            duplicated = False
            for existed in result_list:
                if abs(existed.center.x - mr.center.x) < 90:
                    duplicated = True
                    break
            if not duplicated:
                result_list.append(mr)

        return result_list

    def has_same_style_selected(self, screen: MatLike) -> bool:
        selected_area = self.ctx.screen_loader.get_area('迷失之地-通用选择', '区域-藏品已选择')
        return screen_utils.find_by_ocr(
            self.ctx,
            screen,
            target_cn='有同流派武备',
            area=selected_area
        )

    def has_selected(self, screen: MatLike) -> bool:
        selected_area = self.ctx.screen_loader.get_area('迷失之地-通用选择', '区域-藏品已选择')
        return screen_utils.find_by_ocr(
            self.ctx,
            screen,
            target_cn='已选择',
            area=selected_area
        )

    def get_artifact_pos(self, screen: MatLike) -> tuple[list[LostVoidArtifactPos], list[LostVoidArtifactPos]]:
        """
        @param screen: 
        @return: tuple[, ]
        """
        self.check_choose_title(screen)
        if self.to_choose_num == 0:  # See code.
            return [], []

        artifact_pos_list: list[LostVoidArtifactPos] = self.ctx.lost_void.get_artifact_pos(
            screen,
            to_choose_gear_branch=self.to_choose_gear_branch,
            screen_name='迷失之地-通用选择'
        )

        can_choose_list = [i for i in artifact_pos_list if i.can_choose]
        can_choose_text = ', '.join([i.artifact.display_name for i in can_choose_list]) if len(can_choose_list) > 0 else '无'
        log.info(*log_pt('Currently selectable collections count=%(p0)s %(p1)s', len(can_choose_list), can_choose_text))

        chosen_list = [i for i in artifact_pos_list if i.chosen]
        chosen_text = ', '.join([i.artifact.display_name for i in chosen_list]) if len(chosen_list) > 0 else '无'
        log.info(*log_pt('Currently selected collections count=%(p0)s %(p1)s', len(chosen_list), chosen_text))

        return can_choose_list, chosen_list

    def check_choose_title(self, screen: MatLike) -> None:
        """
        :param screen:
        """
        self.to_choose_artifact = False
        self.to_choose_gear = False
        self.to_choose_gear_branch = False
        self.to_choose_num = 0
        area = self.ctx.screen_loader.get_area('迷失之地-通用选择', '区域-标题')
        ocr_result = self.ctx.ocr.crop_and_run_ocr(screen, area.rect)

        title_words = [w.strip() for w in ocr_result.keys() if len(w.strip()) > 0]
        title_text = ''.join(title_words)
        normalized_text = (
            title_text.replace('（', '(').replace('）', ')')
            .replace(' ', '').replace('　', '')
        )

        def apply_rule(rule_id: str) -> None:
            if rule_id == 'GEAR_GAIN':
                self.to_choose_gear = True
                self.to_choose_num = 0
            elif rule_id == 'GEAR_UPGRADE':
                self.to_choose_gear = True
                self.to_choose_num = 0
            elif rule_id == 'ARTIFACT_GAIN':
                self.to_choose_artifact = True
                self.to_choose_num = 0
            elif rule_id == 'GEAR_BRANCH':
                self.to_choose_gear = True
                self.to_choose_gear_branch = True
                self.to_choose_num = 1
            elif rule_id == 'CHOOSE_2':
                self.to_choose_artifact = True
                self.to_choose_num = 2
            elif rule_id == 'CHOOSE_1_GEAR':
                self.to_choose_gear = True
                self.to_choose_num = 1
            elif rule_id == 'CHOOSE_1_CARD':
                self.to_choose_artifact = True
                self.to_choose_num = 1
            elif rule_id == 'CHOOSE_1':
                # 1.5
                self.to_choose_num = 1

        # ：（“1”“2”）
        exact_rule_list: list[tuple[str, list[str]]] = [
            ('GEAR_GAIN', ['获得武备']),
            ('GEAR_UPGRADE', ['武备已升级']),
            ('ARTIFACT_GAIN', ['获得战利品']),
            ('GEAR_BRANCH', ['请选择战术棱镜方案强化的方向']),
            # 2/
            ('CHOOSE_2', ['请选择2项', '请选择2枚鸣徽', '请选择两枚鸣徽']),
            ('CHOOSE_1_GEAR', ['请选择1个武备']),
            ('CHOOSE_1_CARD', ['请选择1张卡牌']),
            # ：1
            ('CHOOSE_1', ['请选择1项', '请选择1枚鸣徽', '请选择一枚鸣徽']),
        ]

        matched_rule = None
        for rule_id, phrase_list in exact_rule_list:
            if any(phrase in normalized_text for phrase in phrase_list):
                apply_rule(rule_id)
                matched_rule = f'exact:{rule_id}'
                break

        # ：（）
        if matched_rule is None and len(title_words) > 0:
            fuzzy_target_list = [
                '获得武备',
                '武备已升级',
                '获得战利品',
                '请选择战术棱镜方案强化的方向',
                '请选择2项',
                '请选择2枚鸣徽',
                '请选择两枚鸣徽',
                '请选择1个武备',
                '请选择1张卡牌',
                '请选择1项',
                '请选择1枚鸣徽',
                '请选择一枚鸣徽',
            ]
            target_2_rule = {
                '获得武备': 'GEAR_GAIN',
                '武备已升级': 'GEAR_UPGRADE',
                '获得战利品': 'ARTIFACT_GAIN',
                '请选择战术棱镜方案强化的方向': 'GEAR_BRANCH',
                '请选择2项': 'CHOOSE_2',
                '请选择2枚鸣徽': 'CHOOSE_2',
                '请选择两枚鸣徽': 'CHOOSE_2',
                '请选择1个武备': 'CHOOSE_1_GEAR',
                '请选择1张卡牌': 'CHOOSE_1_CARD',
                '请选择1项': 'CHOOSE_1',
                '请选择1枚鸣徽': 'CHOOSE_1',
                '请选择一枚鸣徽': 'CHOOSE_1',
            }
            for ocr_word in title_words:
                idx = str_utils.find_best_match_by_difflib(
                    ocr_word,
                    fuzzy_target_list,
                    cutoff=0.9,
                )
                if idx is None:
                    continue
                target_phrase = fuzzy_target_list[idx]
                apply_rule(target_2_rule[target_phrase])
                matched_rule = f'fuzzy:{target_2_rule[target_phrase]}:{ocr_word}->{target_phrase}'
                break

        # ：，GEAR
        if matched_rule is None:
            result = self.round_by_find_area(screen, '迷失之地-通用选择', '区域-武备标识')
            if result.is_success:
                self.to_choose_gear = True
                self.to_choose_num = 1
                matched_rule = 'fallback:gear_marker'
            else:
                matched_rule = 'fallback:none'

        log.info(*log_pt('Title judgment OCR=%(p0)s rule=%(p1)s need select count=%(p2)s select collection=%(p3)s select equipment=%(p4)s equipment branch=%(p5)s', title_words if len(title_words) > 0 else ["无"], matched_rule, self.to_choose_num, self.to_choose_artifact, self.to_choose_gear, self.to_choose_gear_branch))

def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.init_ocr()
    ctx.lost_void.init_before_run()
    ctx.run_context.start_running()

    op = LostVoidChooseCommon(ctx)
    op.execute()


def __get_get_artifact_pos():
    ctx = ZContext()
    ctx.init()
    ctx.init_ocr()
    ctx.lost_void.init_before_run()

    op = LostVoidChooseCommon(ctx)
    from one_dragon.utils import debug_utils
    screen = debug_utils.get_debug_image('20251112133547')
    art_list, chosen_list = op.get_artifact_pos(screen)
    print(len(art_list), len(chosen_list))
    cv2_utils.show_image(screen, chosen_list[0] if len(chosen_list) > 0 else None, wait=0)
    import cv2
    cv2.destroyAllWindows()


if __name__ == '__main__':
    __debug()
