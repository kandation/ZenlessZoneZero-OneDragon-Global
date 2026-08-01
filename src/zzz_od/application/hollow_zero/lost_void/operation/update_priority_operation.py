import re
from typing import List

from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.zzz_operation import ZOperation
from one_dragon.i18n import Lng


class UpdatePriorityOperation(ZOperation):

    def __init__(self, ctx: ZContext):
        super().__init__(ctx, op_name='更新动态优先级')

    @operation_node(Lng.OP_K_F53062D028)
    def enter_collections(self) -> OperationRoundResult:
        # 1:
        result = self.round_by_find_and_click_area(screen_name='迷失之地-大世界', area_name='迷失之地-TAB')
        if result.is_success:
            return self.round_wait(status=result.status, wait=1)

        # 2:
        result = self.round_by_find_and_click_area(screen_name='迷失之地-藏品面板', area_name='藏品')
        if result.is_success:
            return self.round_success(status=result.status, wait=1)

        # See code.
        return self.round_retry(status=result.status, wait=1)

    @node_from(from_name=Lng.OP_K_F53062D028)
    @operation_node(Lng.OP_K_0EB50A4081)
    def recognize_and_store(self) -> OperationRoundResult:
        """
        Use CV pipeline to identify collections, and through spatial association, identify weapons of level 1 or 2, and extract their category as priority.
        """
        # 1. CV
        log.info(*log_nt('Starting CV pipeline [Lost Land - Collection Type Recognition]...'))
        pipeline_result = self.ctx.cv_service.run_pipeline('迷失之地-藏品类型识别', self.last_screenshot)

        if not pipeline_result.ocr_result:
            log.info(*log_nt('No collectibles detected in pipeline, dynamic priority cleared'))
            self.ctx.lost_void.dynamic_priority_list = []
            return self.round_success("未发现需优先的藏品")

        all_match_results_with_text = []
        for text, mrl in pipeline_result.ocr_result.items():
            for mr in mrl:
                mr.text = text  # Manually attach text to each MatchResult
                all_match_results_with_text.append(mr)

        # Y
        sorted_text_blocks = sorted(all_match_results_with_text, key=lambda mr: mr.rect.y1)

        # 2. “X”
        level_blocks = []
        for block in sorted_text_blocks:
            if "等级1" in block.text or "等级2" in block.text:
                level_blocks.append(block)

        if not level_blocks:
            log.info(*log_nt('No level 1 or level 2 collection items recognized'))
            self.ctx.lost_void.dynamic_priority_list = []
            return self.round_success("未发现需优先的藏品")

        # 3. “X”
        new_priorities = set()
        for level_block in level_blocks:
            best_candidate = None
            min_distance = float('inf')

            for potential_name_block in sorted_text_blocks:
                if potential_name_block is level_block:
                    continue
                # See code.
                if potential_name_block.rect.y2 > level_block.rect.y1:
                    continue

                # X，
                x_overlap = max(0, min(potential_name_block.rect.x2, level_block.rect.x2) - max(
                    potential_name_block.rect.x1, level_block.rect.x1))
                if x_overlap == 0:
                    continue

                distance = level_block.rect.y1 - potential_name_block.rect.y2
                if distance < min_distance:
                    min_distance = distance
                    best_candidate = potential_name_block

            if best_candidate:
                # 4. category
                artifact = self.ctx.lost_void.match_artifact_by_ocr_full(best_candidate.text)
                # 5. “”
                if artifact and artifact.is_gear:
                    log.info(*log_pt('Found low-level weapon: %(p0)s, add priority: %(p1)s', artifact.display_name, artifact.category))
                    new_priorities.add(artifact.category)
                elif artifact:
                    log.debug(*log_pt('Found low-level non-weapon collectible: %(p0)s, ignored', artifact.display_name))

        # 6.
        self.ctx.lost_void.dynamic_priority_list = list(new_priorities)
        log.debug(*log_pt('Dynamic priority list updated: %(p0)s', self.ctx.lost_void.dynamic_priority_list))
        return self.round_success("动态优先级存储成功")

    @node_from(from_name=Lng.OP_K_0EB50A4081)
    @operation_node(Lng.OP_K_6877247590)
    def close_menu(self) -> OperationRoundResult:
        """
        Click the back button to close the menu
        """
        return self.round_by_find_and_click_area(screen_name='迷失之地-藏品面板', area_name='返回按钮',
                                                 success_wait=1, retry_wait=1,
                                                 until_not_find_all=[('迷失之地-藏品面板', '返回按钮')])

def __debug():
    ctx = ZContext()
    ctx.init()
    ctx.lost_void.init_before_run()
    ctx.run_context.start_running()
    op = UpdatePriorityOperation(ctx)
    op.execute()
    ctx.run_context.stop_running()


if __name__ == '__main__':
    __debug()
