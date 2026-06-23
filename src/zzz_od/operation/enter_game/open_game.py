import os
import subprocess

from one_dragon.base.operation.operation import Operation
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import format_log_message, log_nt
from one_dragon.utils.log_utils import log
from zzz_od.context.zzz_context import ZContext
from one_dragon.i18n import Lng


class OpenGame(Operation):

    def __init__(self, ctx: ZContext):
        self.ctx: ZContext = ctx
        Operation.__init__(self, ctx, op_name=gt(Lng.OP_OPEN_GAME),
                           need_check_game_win=False)

    @operation_node(Lng.OP_OPEN_GAME, is_start_node=True, screenshot_before_round=False)
    def open_game(self) -> OperationRoundResult:
        """
        Open the game.
        :return:
        """
        if self.ctx.game_account_config.game_path == '':
            return self.round_fail(format_log_message(
                'Game path not configured. Go to [ Account Management ] -> [ Game Path ] to set manually.',
            ))
        full_path = self.ctx.game_account_config.game_path
        dir_path = os.path.dirname(full_path)
        exe_name = os.path.basename(full_path)
        log.info(*log_nt('Attempting to auto-start game, path: %(p0)s', p0=full_path))
        # See code.
        command = f'cmd /c "start "" /d "{dir_path}" "{exe_name}"'
        if self.ctx.game_config.launch_argument:
            screen_size = self.ctx.game_config.screen_size
            screen_width = screen_size.split('x')[0]
            screen_height = screen_size.split('x')[1]
            full_screen = self.ctx.game_config.full_screen
            popup_window = "-popupwindow" if self.ctx.game_config.popup_window else ""
            monitor = self.ctx.game_config.monitor
            arguement = f'{self.ctx.game_config.launch_argument_advance} -screen-width {screen_width} -screen-height {screen_height} -screen-fullscreen {full_screen} {popup_window} -monitor {monitor}'
            command = f'{command} {arguement}'
        command = f'{command} & exit"'
        log.info(*log_nt('Command line instruction %(p0)s', p0=command))

        # ， CREATE_BREAKAWAY_FROM_JOB jobobject， OneDragon-Launcher.exe，
        subprocess.Popen(
            command,
            creationflags=subprocess.CREATE_BREAKAWAY_FROM_JOB
        )

        return self.round_success(wait=5)
