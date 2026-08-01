from one_dragon.base.operation.operation_edge import node_from
from one_dragon.base.operation.operation_node import operation_node
from one_dragon.base.operation.operation_notify import node_notify, NotifyTiming
from one_dragon.base.operation.operation_round_result import OperationRoundResult
from zzz_od.application.email_app import email_app_const
from zzz_od.application.zzz_application import ZApplication
from zzz_od.context.zzz_context import ZContext
from zzz_od.operation.back_to_normal_world import BackToNormalWorld
from one_dragon.i18n import Lng


class EmailApp(ZApplication):

    """邮件:自动领取游戏内未读邮件奖励(菲林/材料)。无消耗。"""

    def __init__(self, ctx: ZContext):
        """
        Automatically receive mail rewards every day
        """
        ZApplication.__init__(
            self,
            ctx=ctx,
            app_id=email_app_const.APP_ID,
            op_name=email_app_const.APP_NAME,
        )

    def handle_init(self) -> None:
        """
        Initialization before execution, implemented by subclasses
        Note that initialization should be comprehensive for easy reuse of a command
        """
        pass

    @operation_node(Lng.OP_K_E7824959E7, is_start_node=True)
    def goto_email(self) -> OperationRoundResult:
        return self.round_by_goto_screen(screen_name='邮件')

    @node_from(from_name=Lng.OP_K_E7824959E7)
    @node_notify(when=NotifyTiming.CURRENT_SUCCESS)
    @operation_node(Lng.OP_K_3C44AAEC7B)
    def click_get_all(self) -> OperationRoundResult:
        """
        Mail screen: click 'Collect All'
Even if it's gray, it can be recognized
:return:
        """
        return self.round_by_find_and_click_area(self.last_screenshot, '邮件', '全部领取', success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_3C44AAEC7B)
    @operation_node(Lng.OP_CONFIRM)
    def click_confirm(self) -> OperationRoundResult:
        """
        Mail screen: after collecting, click confirm
:return:
        """
        target_word_list = [
            '确认',  # See code.
            '确定',  # See code.
        ]
        return self.round_by_ocr_and_click_by_priority(
            target_cn_list=target_word_list,
            success_wait=1,
            retry_wait=1,
        )

    @node_from(from_name=Lng.OP_CONFIRM)  # See code.
    @node_from(from_name=Lng.OP_CONFIRM, success=False)  # See code.
    @node_from(from_name=Lng.OP_K_3C44AAEC7B, success=False)  # See code.
    @operation_node(Lng.OP_K_FF190AD89E)
    def back_to_menu(self) -> OperationRoundResult:
        """
        Return to menu
The confirm button after collecting may not be pressed; clicking outside the dialog also works
:return:
        """
        return self.round_by_find_and_click_area(self.last_screenshot, '菜单', '返回', success_wait=1, retry_wait=1)

    @node_from(from_name=Lng.OP_K_FF190AD89E)
    @node_from(from_name=Lng.OP_K_FF190AD89E, success=False)
    @operation_node(Lng.OP_RETURN_TO_WORLD)
    def back_to_world(self) -> OperationRoundResult:
        op = BackToNormalWorld(self.ctx)
        return self.round_by_op_result(op.execute())
