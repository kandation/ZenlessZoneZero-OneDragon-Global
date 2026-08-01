import os
import re
import time

from cv2.typing import MatLike

from one_dragon.base.config.yaml_operator import YamlOperator
from one_dragon.base.operation.application import application_const
from one_dragon.base.screen import screen_utils
from one_dragon.base.screen.screen_utils import FindAreaResultEnum
from one_dragon.utils import cv2_utils, os_utils, str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log
from one_dragon.yolo.detect_utils import DetectFrameResult
from zzz_od.application.hollow_zero.lost_void import lost_void_const
from zzz_od.application.hollow_zero.lost_void.context.lost_void_artifact import LostVoidArtifact
from zzz_od.application.hollow_zero.lost_void.context.lost_void_detector import LostVoidDetector
from zzz_od.application.hollow_zero.lost_void.context.lost_void_investigation_strategy import LostVoidInvestigationStrategy
from zzz_od.application.hollow_zero.lost_void.lost_void_challenge_config import (
    LostVoidChallengeConfig,
    LostVoidRegionType,
)
from zzz_od.application.hollow_zero.lost_void.lost_void_config import LostVoidConfig
from zzz_od.application.hollow_zero.lost_void.operation.interact.lost_void_artifact_pos import LostVoidArtifactPos
from zzz_od.application.hollow_zero.lost_void.operation.lost_void_move_by_det import MoveTargetWrapper
from zzz_od.auto_battle.auto_battle_dodge_context import YoloStateEventEnum
from zzz_od.context.zzz_context import ZContext
from zzz_od.game_data.agent import CommonAgentStateEnum
from one_dragon.i18n import Lng


class LostVoidContext:

    def __init__(self, ctx: ZContext):
        self.ctx: ZContext = ctx

        self.detector: LostVoidDetector | None = None
        self.challenge_config: LostVoidChallengeConfig | None = None

        self.all_artifact_list: list[LostVoidArtifact] = []  # +
        self.gear_by_name: dict[str, LostVoidArtifact] = {}  # key= value=
        self.cate_2_artifact: dict[str, list[LostVoidArtifact]] = {}  # key= value=

        self.investigation_strategy_list: list[LostVoidInvestigationStrategy] = []  # See code.

        self.predefined_team_idx: int = -1  # See code.
        self.priority_updated: bool = False  # See code.
        self.dynamic_priority_list: list[str] = []  # See code.

    def init_before_run(self) -> None:
        self.priority_updated = False
        self.dynamic_priority_list = []
        self.init_lost_void_det_model()
        self.load_artifact_data()
        self.load_challenge_config()
        self.load_investigation_strategy()

    def load_artifact_data(self) -> None:
        """
        Load W-Engine and Bangboo information
        @return:
        """
        self.all_artifact_list = []
        self.gear_by_name = {}
        self.cate_2_artifact = {}
        file_path = os.path.join(
            os_utils.get_path_under_work_dir('assets', 'game_data', 'hollow_zero', 'lost_void'),
            'lost_void_artifact_data.yml'
        )
        yaml_op = YamlOperator(file_path)
        for yaml_item in yaml_op.data:
            artifact = LostVoidArtifact(**yaml_item)
            self.all_artifact_list.append(artifact)
            self.gear_by_name[artifact.name] = artifact
            if artifact.category not in self.cate_2_artifact:
                self.cate_2_artifact[artifact.category] = []
            self.cate_2_artifact[artifact.category].append(artifact)

    def load_investigation_strategy(self) -> None:
        """
        Load investigation strategy
        :return:
        """
        self.investigation_strategy_list = []
        file_path = os.path.join(
            os_utils.get_path_under_work_dir('assets', 'game_data', 'hollow_zero', 'lost_void'),
            'lost_void_investigation_strategy.yml'
        )
        yaml_op = YamlOperator(file_path)
        for yaml_item in yaml_op.data:
            artifact = LostVoidInvestigationStrategy(**yaml_item)
            self.investigation_strategy_list.append(artifact)

    def init_lost_void_det_model(self):
        use_gpu = self.ctx.model_config.lost_void_det_gpu
        if self.detector is None or self.detector.gpu != use_gpu:
            self.detector = LostVoidDetector(
                model_name=self.ctx.model_config.lost_void_det,
                backup_model_name=self.ctx.model_config.lost_void_det_backup,
                gh_proxy=self.ctx.env_config.is_gh_proxy,
                gh_proxy_url=self.ctx.env_config.gh_proxy_url if self.ctx.env_config.is_gh_proxy else None,
                personal_proxy=self.ctx.env_config.personal_proxy if self.ctx.env_config.is_personal_proxy else None,
                gpu=use_gpu
            )
            self.detector.overlay_debug_bus = self.ctx.overlay_debug_bus

    def get_auto_op_name(self) -> str:
        """
        Get the auto-battle configuration file name to use
        :return:
        """
        if self.predefined_team_idx == -1:
            if self.challenge_config is not None:
                return self.challenge_config.auto_battle
        else:
            from zzz_od.config.team_config import PredefinedTeamInfo
            team_info: PredefinedTeamInfo = self.ctx.team_config.get_team_by_idx(self.predefined_team_idx)
            if team_info is not None:
                return team_info.auto_battle

        return '全配队通用'

    def load_challenge_config(self) -> None:
        """
        Load challenge configuration
        :return:
        """
        config: LostVoidConfig = self.ctx.run_context.get_config(
            app_id=lost_void_const.APP_ID,
            instance_idx=self.ctx.current_instance_idx,
            group_id=application_const.DEFAULT_GROUP_ID,
        )
        self.challenge_config = LostVoidChallengeConfig(config.challenge_config)

    def in_normal_world(self, screen: MatLike) -> bool:
        """
        @param screen: 
        @return:
        """
        result = screen_utils.find_area(self.ctx, screen, '战斗画面', '按键-普通攻击')
        if result == FindAreaResultEnum.TRUE:
            return True

        result = screen_utils.find_area(self.ctx, screen, '战斗画面', '按键-交互')
        if result == FindAreaResultEnum.TRUE:
            return True

        result = screen_utils.find_area(self.ctx, screen, '迷失之地-大世界', '按键-交互-不可用')
        if result == FindAreaResultEnum.TRUE:
            return True

        return False

    def is_boss_health_bar_present(self, screen: MatLike) -> bool:
        """Check if the boss health bar is already on the screen."""
        result = screen_utils.find_area(self.ctx, screen, '迷失之地-大世界', '标识-BOSS血条')
        return result == FindAreaResultEnum.TRUE

    def detect_to_go(self, screen: MatLike, screenshot_time: float, ignore_list: list[str] | None = None) -> DetectFrameResult:
        """
        @param screen: 
        @param screenshot_time: 
        @param ignore_list: 
        @return:
        """
        if ignore_list is None or len(ignore_list) == 0:
            to_detect_labels = None
        else:
            to_detect_labels = []
            for det_class in self.detector.idx_2_class.values():
                label = det_class.class_name
                if label[5:] not in ignore_list:
                    to_detect_labels.append(label)

        return self.ctx.lost_void.detector.run(screen, run_time=screenshot_time,
                                               label_list=to_detect_labels)

    def check_battle_encounter(self, screen: MatLike, screenshot_time: float) -> bool:
        """
        1. 
        2. 
        3. 
        @param screen: 
        @param screenshot_time: 
        @return:
        """
        auto_op = self.ctx.auto_battle_context.auto_op
        state_record_service = self.ctx.auto_battle_context.state_record_service
        if auto_op is not None:
            in_battle = self.ctx.auto_battle_context.is_normal_attack_btn_available(screen)
            if in_battle:
                self.ctx.auto_battle_context.agent_context.check_agent_related(screen, screenshot_time)
                state = state_record_service.get_state_recorder(CommonAgentStateEnum.LIFE_DEDUCTION_31.value.state_name)
                if state is not None and state.last_record_time == screenshot_time:
                    return True

                self.ctx.auto_battle_context.dodge_context.check_dodge_flash(screen, screenshot_time)
                state = state_record_service.get_state_recorder(YoloStateEventEnum.DODGE_RED.value)
                if state is not None and state.last_record_time == screenshot_time:
                    return True
                state = state_record_service.get_state_recorder(YoloStateEventEnum.DODGE_YELLOW.value)
                if state is not None and state.last_record_time == screenshot_time:
                    return True

        area = self.ctx.screen_loader.get_area('迷失之地-大世界', '区域-文本提示')
        if screen_utils.find_by_ocr(self.ctx, screen, target_cn='战斗开始', area=area):
            return True
        if screen_utils.find_by_ocr(self.ctx, screen, target_cn='侦测到最后的敌人', area=area):
            return True

        return False

    def check_battle_encounter_in_period(self, total_check_seconds: float) -> bool:
        """
        @param total_check_seconds: 
        @return:
        """
        start = time.time()

        while True:
            screenshot_time = time.time()

            if screenshot_time - start >= total_check_seconds:
                return False

            screenshot_time, screen = self.ctx.controller.screenshot()
            if self.check_battle_encounter(screen, screenshot_time):
                return True

            time.sleep(self.ctx.battle_assistant_config.screenshot_interval)

    def get_artifact_by_full_name(self, name_full_str: str) -> LostVoidArtifact | None:
        """
        :param name_full_str:  []
        :return:
        """
        for artifact in self.all_artifact_list:
            artifact_full_name = artifact.display_name
            if artifact_full_name == name_full_str:
                return artifact

        return None

    def match_artifact_by_ocr_full(self, name_full_str: str) -> LostVoidArtifact | None:
        """
        []  
        :param name_full_str:  []
        :return
        """
        name_full_str = name_full_str.strip()
        name_full_str = name_full_str.replace('[', '')
        name_full_str = name_full_str.replace(']', '')
        name_full_str = name_full_str.replace('【', '')
        name_full_str = name_full_str.replace('】', '')

        to_sort_list = []

        # LCScate
        for cate in self.cate_2_artifact.keys():
            cate_name = gt(cate, 'game')

            if cate not in ['卡牌', '无详情']:
                if len(name_full_str) < len(cate_name):
                    continue

                prefix = name_full_str[:len(cate_name)]
                to_sort_list.append((cate, str_utils.longest_common_subsequence_length(prefix, cate_name)))

        # cateLCS
        to_sort_list.sort(key=lambda x: x[1], reverse=True)
        sorted_cate_list = [x[0] for x in to_sort_list] + ['卡牌', '无详情']

        # cate
        for cate in sorted_cate_list:
            art_list = self.cate_2_artifact[cate]
            # See code.
            for art in art_list:
                art_name = gt(art.name, 'game')
                suffix = name_full_str[-len(art_name):]
                if str_utils.find_by_lcs(art_name, suffix, percent=0.5):
                    return art

    def check_artifact_priority_input(self, input_str: str) -> tuple[list[str], str]:
        """
        Verify the text input for priority
        Currently uses a "text-driven" strategy:
        - Only strip empty lines
        - No longer strictly rely on local artifact list for validity filtering
        :param input_str:
        :return: matched artifacts and error messages
        """
        if input_str is None or len(input_str) == 0:
            return [], ''

        input_arr = [i.strip() for i in input_str.split('\n')]
        filter_result_list: list[str] = []
        for i in input_arr:
            if len(i) == 0:
                continue
            filter_result_list.append(i)

        return filter_result_list, ''

    def check_region_type_priority_input(self, input_str: str) -> tuple[list[str], str]:
        """
        :param input_str:
        :return:
        """
        if input_str is None or len(input_str) == 0:
            return [], ''

        all_valid_region_type = [i.value.value for i in LostVoidRegionType]

        input_arr = [i.strip() for i in input_str.split('\n')]
        filter_result_list = []
        error_msg = ''
        for i in input_arr:
            if i in all_valid_region_type:
                filter_result_list.append(i)
            else:
                error_msg += f'输入非法 {i}'

        return filter_result_list, error_msg

    def get_artifact_pos(
        self,
        screen: MatLike,
        to_choose_gear_branch: bool = False,
        screen_name: str = '迷失之地-通用选择',
    ) -> list[LostVoidArtifactPos]:
        """
        Identify artifacts appearing on the screen
        - General selection
        - Bangboo shop
        :param screen: game screen
        :param to_choose_gear_branch: whether to identify tactical prism
        :param screen_name: current interface name, used to read "area-artifact name"
        :return:
        """
        # See code.
        title_word_list = [
            gt(Lng.GAME_SAME_SCHOOL_WEAPON, 'game'),
            gt(Lng.STATUS_SELECTED, 'game'),
            gt(Lng.STATUS_GEAR_COIN_INSUFFICIENT, 'game'),
            gt('NEW!', 'game')
        ]

        artifact_pos_list = self._build_artifact_candidates_from_name_ocr(screen, screen_name)

        # See code.
        if to_choose_gear_branch:
            for branch in ['a', 'b']:
                template_id = f'gear_branch_{branch}'
                template = self.ctx.template_loader.get_template('lost_void', template_id)
                if template is None:
                    continue
                mrl = cv2_utils.match_template(screen, template.raw, mask=template.mask, threshold=0.9)
                if mrl is None or mrl.max is None:
                    continue

                # See code.
                closest_artifact_pos: LostVoidArtifactPos | None = None
                for artifact_pos in artifact_pos_list:
                    # See code.
                    if not mrl.max.rect.x1 > artifact_pos.rect.center.x:
                        continue

                    if closest_artifact_pos is None:
                        closest_artifact_pos = artifact_pos
                        continue
                    old_dis = abs(mrl.max.center.x - closest_artifact_pos.rect.center.x)
                    new_dis = abs(mrl.max.center.x - artifact_pos.rect.center.x)
                    if new_dis < old_dis:
                        closest_artifact_pos = artifact_pos

                if closest_artifact_pos is not None:
                    original_artifact = closest_artifact_pos.artifact
                    # OCR，
                    closest_artifact_pos.artifact = LostVoidArtifact(
                        category=original_artifact.category,
                        name=f'{original_artifact.name}-{branch}',
                        level=original_artifact.level,
                        is_gear=original_artifact.is_gear,
                        template_id=original_artifact.template_id,
                    )

        # （/NEW/）OCR
        ocr_result_map = self.ctx.ocr.run_ocr(screen)
        for ocr_result, mrl in ocr_result_map.items():
            title_idx: int = str_utils.find_best_match_by_difflib(ocr_result, title_word_list)
            if title_idx is None or title_idx < 0:
                continue
            # See code.
            closest_artifact_pos: LostVoidArtifactPos | None = None
            for artifact_pos in artifact_pos_list:
                # See code.
                if not mrl.max.rect.y2 < artifact_pos.rect.y1:
                    continue

                if closest_artifact_pos is None:
                    closest_artifact_pos = artifact_pos
                    continue
                old_dis = abs(mrl.max.center.x - closest_artifact_pos.rect.center.x)
                new_dis = abs(mrl.max.center.x - artifact_pos.rect.center.x)
                if new_dis < old_dis:
                    closest_artifact_pos = artifact_pos

            if closest_artifact_pos is not None:
                if title_idx == 0:  # See code.
                    closest_artifact_pos.has_same_style = True
                    # “”，。
                    closest_artifact_pos.chosen = True
                    closest_artifact_pos.can_choose = False
                elif title_idx == 1:  # See code.
                    closest_artifact_pos.chosen = True
                    closest_artifact_pos.can_choose = False
                elif title_idx == 2:  # See code.
                    closest_artifact_pos.can_choose = False
                elif title_idx == 3:  # NEW!
                    closest_artifact_pos.is_new = True

        # artifact_pos_list = [i for i in artifact_pos_list if i.can_choose]  # chosen_list

        display_text = ', '.join([i.artifact.display_name for i in artifact_pos_list]) if len(artifact_pos_list) > 0 else '无'
        primary_cnt = len([i for i in artifact_pos_list if i.is_primary_name])
        secondary_cnt = len(artifact_pos_list) - primary_cnt
        log.info(*log_pt('Current collection: primary=%(p0)s secondary=%(p1)s %(p2)s', primary_cnt, secondary_cnt, display_text))

        return artifact_pos_list

    def _build_artifact_candidates_from_name_ocr(
        self,
        screen: MatLike,
        screen_name: str,
    ) -> list[LostVoidArtifactPos]:
        """
        “-”OCR：
        1. []/【】 => 
        2.  => 
        X，。
        """
        try:
            area = self.ctx.screen_loader.get_area(screen_name, '区域-藏品名称')
        except Exception as e:
            log.warning(*log_pt('Failed to get area: screen=%(p0)s area=area-collection err=%(p1)s', screen_name, e))
            return []

        ocr_result_map = self.ctx.ocr_service.get_ocr_result_map(
            image=screen,
            rect=area.rect,
            crop_first=True,
        )

        raw_candidates: list[LostVoidArtifactPos] = []
        for ocr_text, mrl in ocr_result_map.items():
            text = ocr_text.strip()
            if len(text) == 0:
                continue

            artifact, is_primary_name = self._create_artifact_from_ocr_text(text)
            if artifact is None:
                continue

            for mr in mrl:
                raw_candidates.append(
                    LostVoidArtifactPos(
                        art=artifact,
                        rect=mr.rect,
                        ocr_text=text,
                        is_primary_name=is_primary_name,
                    )
                )

        if len(raw_candidates) == 0:
            return []

        raw_candidates.sort(key=lambda i: (i.rect.center.x, i.rect.center.y))

        # x，
        merged_candidates: list[LostVoidArtifactPos] = []
        for candidate in raw_candidates:
            merged = False
            for idx, existed in enumerate(merged_candidates):
                if abs(existed.rect.center.x - candidate.rect.center.x) < 90:
                    merged_candidates[idx] = self._pick_better_candidate(existed, candidate)
                    merged = True
                    break
            if not merged:
                merged_candidates.append(candidate)

        merged_candidates.sort(key=lambda i: (i.rect.center.x, i.rect.center.y))
        return merged_candidates

    def _create_artifact_from_ocr_text(self, ocr_text: str) -> tuple[LostVoidArtifact | None, bool]:
        """
        OCR
        :return: (artifact, is_primary_name)
        """
        if ocr_text is None:
            return None, False

        text = ocr_text.strip()
        if len(text) < 2:
            return None, False

        normalized = text.replace('【', '[').replace('】', ']')
        match = re.match(r'^\[(.+?)\](.+)$', normalized)
        if match is not None:
            raw_category = match.group(1).strip()
            raw_name = match.group(2).strip()
            if len(raw_name) == 0:
                return None, False

            # “: ” -> “”，
            category = raw_category.split('：', 1)[0].split(':', 1)[0].strip()
            if len(category) == 0:
                category = raw_category

            return LostVoidArtifact(category=category, name=raw_name, level='?'), True

        # ：`「xxx」yyy`
        # ，。
        quote_match = re.match(r'^「(.+?)」\s*(.+)$', text)
        if quote_match is not None:
            title = quote_match.group(1).strip()
            suffix = quote_match.group(2).strip()
            if len(title) > 0:
                name = f'{title} {suffix}'.strip() if len(suffix) > 0 else title
                return LostVoidArtifact(category='卡牌', name=name, level='?'), True

        # []，，。
        return LostVoidArtifact(category='无详情', name=text, level='?'), False

    @staticmethod
    def _pick_better_candidate(left: LostVoidArtifactPos, right: LostVoidArtifactPos) -> LostVoidArtifactPos:
        """
        Candidate priority when aggregating by same X:
        1. Primary ([]) first
        2. Known grade (S/A/B) first
        3. Longer OCR text first
        4. Smaller y (higher on screen) first
        """
        left_known = left.artifact.level in ['S', 'A', 'B']
        right_known = right.artifact.level in ['S', 'A', 'B']

        left_score = (
            1 if left.is_primary_name else 0,
            1 if left_known else 0,
            len(left.ocr_text),
            -left.rect.center.y,
        )
        right_score = (
            1 if right.is_primary_name else 0,
            1 if right_known else 0,
            len(right.ocr_text),
            -right.rect.center.y,
        )
        return right if right_score > left_score else left

    @staticmethod
    def _normalize_category_text(category: str) -> str:
        if category is None:
            return ''
        text = category.strip()
        for ch in [' ', '　', '·', ':', '：', '[', ']', '【', '】']:
            text = text.replace(ch, '')

        # See code.
        if text == '击破':
            return '异常击破'
        return text

    @classmethod
    def _is_category_match(cls, artifact_category: str, priority_category: str) -> bool:
        if artifact_category == priority_category:
            return True

        normalized_artifact = cls._normalize_category_text(artifact_category)
        normalized_priority = cls._normalize_category_text(priority_category)
        if len(normalized_artifact) == 0 or len(normalized_priority) == 0:
            return False

        if normalized_artifact == normalized_priority:
            return True

        # “·”“”
        return normalized_artifact in normalized_priority or normalized_priority in normalized_artifact

    def _is_priority_rule_match(self, artifact_pos: LostVoidArtifactPos, priority_rule: str) -> bool:
        """
        Check if a candidate matches a priority rule
        Supports:
        1. Category: `General`
        2. Category + name: `General Water Gun`
        3. Category + grade: `General A`
        4. Plain text (for secondary): `Lalala`
        """
        if priority_rule is None:
            return False

        rule = priority_rule.strip()
        if len(rule) == 0:
            return False

        artifact = artifact_pos.artifact
        split_idx = rule.find(' ')
        if split_idx == -1:
            # ：，/
            if self._is_category_match(artifact.category, rule):
                return True
            if artifact.name == rule:
                return True
            return artifact_pos.ocr_text == rule

        cate_name = rule[:split_idx].strip()
        item_name = rule[split_idx + 1:].strip()

        if not self._is_category_match(artifact.category, cate_name):
            return False

        if len(item_name) == 0:
            return True

        if item_name in ['S', 'A', 'B']:
            return artifact.level == item_name

        if artifact.name == item_name or artifact_pos.ocr_text.endswith(item_name):
            return True
        return str_utils.find_by_lcs(item_name, artifact.name, percent=0.6) or str_utils.find_by_lcs(item_name, artifact_pos.ocr_text, percent=0.6)

    def get_artifact_by_priority(
            self, artifact_list: list[LostVoidArtifactPos], choose_num: int,
            consider_priority_1: bool = True, consider_priority_2: bool = True,
            consider_not_in_priority: bool = True,
            ignore_idx_list: list[int] | None = None,
            consider_priority_new: bool = False,
    ) -> list[LostVoidArtifactPos]:
        """
        :param artifact_list: 
        :param choose_num: 
        :param consider_priority_1: 1
        :param consider_priority_2: 2
        :param consider_not_in_priority: 
        :param ignore_idx_list: 
        :param consider_priority_new: NEW 
        :return:
        """
        def fmt_artifact(pos: LostVoidArtifactPos, idx: int | None = None) -> str:
            prefix = f'#{idx} ' if idx is not None else ''
            return (
                f'{prefix}{pos.artifact.display_name}'
                f' [分类={pos.artifact.category} 等级={pos.artifact.level} 主选={pos.is_primary_name} NEW={pos.is_new}]'
                f' [坐标=({pos.rect.center.x},{pos.rect.center.y})]'
            )

        raw_artifact_list = list(artifact_list)
        raw_text = '; '.join([fmt_artifact(pos, idx) for idx, pos in enumerate(raw_artifact_list)]) if len(raw_artifact_list) > 0 else '无'
        log.debug(*log_pt('Priority input candidates (before dedup) count=%(p0)s: %(p1)s', len(raw_artifact_list), raw_text))

        artifact_list = self.remove_overlapping_artifacts(artifact_list)
        artifact_list = sorted(artifact_list, key=lambda i: (i.rect.center.x, i.rect.center.y))

        log.debug(*log_pt('Currently considering priorities count=%(p0)s NEW!=%(p1)s first priority=%(p2)s second priority=%(p3)s others=%(p4)s', choose_num, consider_priority_new, consider_priority_1, consider_priority_2, consider_not_in_priority))
        dedup_text = '; '.join([fmt_artifact(pos, idx) for idx, pos in enumerate(artifact_list)]) if len(artifact_list) > 0 else '无'
        log.debug(*log_pt('Priority input candidates (after dedup) count=%(p0)s: %(p1)s', len(artifact_list), dedup_text))

        # See code.
        priority_list_to_consider = []

        final_priority_list_1 = self.dynamic_priority_list.copy()
        if consider_priority_1 and self.challenge_config.artifact_priority_in_battle:
            final_priority_list_1.extend(self.challenge_config.artifact_priority_in_battle)
        priority_list_to_consider.append(final_priority_list_1)

        if consider_priority_2 and self.challenge_config.artifact_priority_2:
            priority_list_to_consider.append(self.challenge_config.artifact_priority_2)

        if len(priority_list_to_consider) == 0:  # See code.
            consider_not_in_priority = True

        p1_text = ', '.join(final_priority_list_1) if len(final_priority_list_1) > 0 else '空'
        p2_text = ', '.join(self.challenge_config.artifact_priority_2) if consider_priority_2 and len(self.challenge_config.artifact_priority_2) > 0 else '空'
        log.debug(*log_pt('Priority rule first=%(p0)s', p1_text))
        log.debug(*log_pt('Priority rule second=%(p0)s', p2_text))

        priority_idx_list: list[int] = []  # See code.
        choose_reason_map: dict[int, str] = {}
        ignored_idx_set = set(ignore_idx_list) if ignore_idx_list is not None else set()
        all_idx_list = [i for i in range(len(artifact_list)) if i not in ignored_idx_set]
        primary_idx_list = [i for i in all_idx_list if artifact_list[i].is_primary_name]
        secondary_idx_list = [i for i in all_idx_list if not artifact_list[i].is_primary_name]
        ignored_text = ', '.join([str(i) for i in sorted(list(ignored_idx_set))]) if len(ignored_idx_set) > 0 else '无'
        log.debug(*log_pt('Priority group ignore=%(p0)s primary=%(p1)s secondary=%(p2)s', ignored_text, primary_idx_list, secondary_idx_list))

        def add_idx_if_absent(target_idx: int, reason: str) -> None:
            if target_idx in priority_idx_list:
                return
            priority_idx_list.append(target_idx)
            choose_reason_map[target_idx] = reason
            log.debug(*log_pt('Candidate enqueue %(p0)s reason=%(p1)s', fmt_artifact(artifact_list[target_idx], target_idx), reason))

        # ：，
        for group_name, group_idx_list in [('主选', primary_idx_list), ('次选', secondary_idx_list)]:
            # 1) NEW
            if consider_priority_new:
                for level in ['S', 'A', 'B', '?']:
                    for idx in group_idx_list:
                        if idx in priority_idx_list:
                            continue
                        pos = artifact_list[idx]
                        if not pos.is_new:
                            continue
                        if level != '?' and pos.artifact.level != level:
                            continue
                        if level == '?' and pos.artifact.level in ['S', 'A', 'B']:
                            continue
                        add_idx_if_absent(idx, f'{group_name}-NEW优先 命中等级={level}')

            # 2) （）
            for list_idx, priority_list in enumerate(priority_list_to_consider):
                list_name = '第一优先级' if list_idx == 0 else f'第二优先级{list_idx}'
                for priority_rule in priority_list:
                    matched_idx_list: list[int] = []
                    for idx in group_idx_list:
                        if idx in priority_idx_list:
                            continue
                        if self._is_priority_rule_match(artifact_list[idx], priority_rule):
                            matched_idx_list.append(idx)
                            add_idx_if_absent(idx, f'{group_name}-{list_name} 命中规则="{priority_rule}"')
                    if len(matched_idx_list) > 0:
                        hit_text = ', '.join([fmt_artifact(artifact_list[idx], idx) for idx in matched_idx_list])
                        log.debug(*log_pt('Rule hit %(p0)s-%(p1)s rule="%(p2)s" hit=%(p3)s', group_name, list_name, priority_rule, hit_text))
                    else:
                        log.debug(*log_pt('Rule not hit %(p0)s-%(p1)s rule="%(p2)s"', group_name, list_name, priority_rule))

            # 3)
            if consider_not_in_priority:
                for idx in group_idx_list:
                    if idx in priority_idx_list:
                        continue
                    add_idx_if_absent(idx, f'{group_name}-非优先级补位')

        result_list: list[LostVoidArtifactPos] = []
        for i in range(choose_num):
            if i >= len(priority_idx_list):
                continue
            result_list.append(artifact_list[priority_idx_list[i]])

        display_text = ','.join([i.artifact.display_name for i in result_list]) if len(result_list) > 0 else '无'
        selected_detail = []
        for i, pos in enumerate(result_list):
            idx = priority_idx_list[i]
            reason = choose_reason_map.get(idx, '未知原因')
            selected_detail.append(f'{fmt_artifact(pos, idx)} 原因={reason}')
        selected_text = '; '.join(selected_detail) if len(selected_detail) > 0 else '无'
        queue_text = ', '.join([str(i) for i in priority_idx_list]) if len(priority_idx_list) > 0 else '空'
        log.debug(*log_pt('Priority enqueue order index=%(p0)s', queue_text))
        log.debug(*log_pt('Currently matching priority list %(p0)s', display_text))
        log.debug(*log_pt('Final selection details %(p0)s', selected_text))

        return result_list

    def remove_overlapping_artifacts(self, artifact_list: list[LostVoidArtifactPos]) -> list[LostVoidArtifactPos]:
        """
        Remove artifacts with too close X coordinates, keep those with smaller y (higher position)

        :param artifact_list: list of artifacts to process
        :return: deduplicated list of artifacts
        """
        if len(artifact_list) <= 1:
            return artifact_list

        # x，
        sorted_artifacts = sorted(artifact_list, key=lambda art: art.rect.center.x)
        result = []

        i = 0
        while i < len(sorted_artifacts):
            current_art = sorted_artifacts[i]
            overlapping_arts = [current_art]

            # See code.
            j = i + 1
            while j < len(sorted_artifacts):
                next_art = sorted_artifacts[j]
                x_distance = abs(current_art.rect.center.x - next_art.rect.center.x)

                if x_distance < 100:  # See code.
                    overlapping_arts.append(next_art)
                    log.debug(*log_pt('Found overlapping collectibles: %(p0)s and %(p1)s, distance: %(p2)s', current_art.artifact.display_name, next_art.artifact.display_name, x_distance))
                    j += 1
                else:
                    break  # ，

            # y（）
            best_art = min(overlapping_arts, key=lambda art: art.rect.center.y)
            result.append(best_art)

            if len(overlapping_arts) > 1:
                removed_arts = [art.artifact.display_name for art in overlapping_arts if art != best_art]
                log.debug(*log_pt('Keep %(p0)s, remove %(p1)s', best_art.artifact.display_name, ", ".join(removed_arts)))

            # See code.
            i = j

        return result

    def get_entry_by_priority(self, entry_list: list[MoveTargetWrapper]) -> MoveTargetWrapper | None:
        """
        ()
        :param entry_list:
        :return:
        """
        if entry_list is None or len(entry_list) == 0:
            return None

        for priority in self.challenge_config.region_type_priority:
            target: MoveTargetWrapper | None = None

            for entry in entry_list:
                for target_name in entry.target_name_list:
                    if target_name != priority:
                        continue

                    if target is None or entry.entire_rect.x1 > target.entire_rect.x1:
                        target = entry

            if target is not None:
                return target

        target: MoveTargetWrapper | None = None
        for entry in entry_list:
            if target is None or entry.entire_rect.x1 > target.entire_rect.x1:
                target = entry

        return target
