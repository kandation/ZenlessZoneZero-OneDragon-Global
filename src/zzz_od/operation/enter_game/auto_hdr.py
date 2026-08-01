import winreg

from one_dragon.base.operation.operation import Operation
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from zzz_od.context.zzz_context import ZContext
from one_dragon.i18n import Lng


class DisableAutoHDR(Operation):
    def __init__(self, ctx: ZContext):
        self.ctx: ZContext = ctx
        Operation.__init__(self, ctx, op_name=gt(Lng.OP_DISABLE_HDR),
                          need_check_game_win=False)

    @operation_node(Lng.OP_K_0CCFF9BBE8, is_start_node=True, screenshot_before_round=False)
    def disable_auto_hdr(self) -> OperationRoundResult:
        """
        Disable Auto HDR and save the original settings.
        :return: OperationRoundResult
        """
        if self.ctx.game_account_config.game_path == '':
            return self.round_fail('Game path not configured')

        try:
            key_path = "Software\\Microsoft\\DirectX\\UserGpuPreferences"
            game_path = self.ctx.game_account_config.game_path

            # See code.
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ) as key:
                    value, _ = winreg.QueryValueEx(key, game_path)
                    self.ctx.game_config.original_hdr_value = value
                    log.info(*log_nt('Saved original HDR settings: %(p0)s', p0=value))
            except WindowsError:
                self.ctx.game_config.original_hdr_value = None
                log.info(*log_nt('Original HDR settings not found'))

            # HDR
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE) as key:
                winreg.SetValueEx(key, game_path, 0, winreg.REG_SZ, "AutoHDREnable=2096;")
                log.info(*log_nt('Registry key set: %(p0)s -> AutoHDREnable=2096', p0=game_path))

            return self.round_success('HDR disabled', wait=0.5)
        except WindowsError as e:
            log.error(*log_nt('Failed to set registry: %(p0)s', p0=str(e)))
            return self.round_fail('Failed to set registry')

class EnableAutoHDR(Operation):
    def __init__(self, ctx: ZContext):
        self.ctx: ZContext = ctx
        Operation.__init__(self, ctx, op_name=gt(Lng.OP_RESTORE_HDR),
                          need_check_game_win=True)

    @operation_node(Lng.OP_K_70DD28B769, is_start_node=True, screenshot_before_round=False)
    def enable_auto_hdr(self) -> OperationRoundResult:
        """
        Enable Auto HDR and restore the original settings.
        :return: OperationRoundResult
        """
        if self.ctx.game_account_config.game_path == '':
            return self.round_fail('Game path not configured')

        try:
            key_path = "Software\\Microsoft\\DirectX\\UserGpuPreferences"
            game_path = self.ctx.game_account_config.game_path

            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE) as key:
                if self.ctx.game_config.original_hdr_value:
                    # ，
                    winreg.SetValueEx(key, game_path, 0, winreg.REG_SZ, self.ctx.game_config.original_hdr_value)
                    log.info(*log_nt('Restored original HDR settings: %(p0)s', p0=self.ctx.game_config.original_hdr_value))
                else:
                    # ，
                    winreg.DeleteValue(key, game_path)
                    log.info(*log_nt('Deleted HDR setting key value'))

            return self.round_success('HDR enabled', wait=0.5)
        except WindowsError as e:
            log.error(*log_nt('Modify registry failed: %(p0)s', p0=str(e)))
            return self.round_fail('Failed to modify registry')
