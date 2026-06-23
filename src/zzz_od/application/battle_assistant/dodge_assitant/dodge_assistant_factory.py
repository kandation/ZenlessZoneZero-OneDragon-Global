from __future__ import annotations

from typing import TYPE_CHECKING

from one_dragon.base.operation.application.application_factory import ApplicationFactory
from one_dragon.base.operation.application_base import Application
from zzz_od.application.battle_assistant.dodge_assitant import dodge_assistant_const
from zzz_od.application.battle_assistant.dodge_assitant.dodge_assistant_app import (
    DodgeAssistantApp,
)

if TYPE_CHECKING:
    from zzz_od.context.zzz_context import ZContext


class DodgeAssistantFactory(ApplicationFactory):
    """
    Dodge assistant factory class.

    Inherits from ApplicationFactory, responsible for creating dodge assistant application instances.
    The dodge assistant is used to automatically detect and perform dodge operations in battle, improving gameplay experience.

    Attributes:
        ctx: Zenless Zone Zero game context, providing game state and operation interface
    """

    def __init__(self, ctx: ZContext):
        """
        Initialize the dodge assistant factory.

        Args:
            ctx: Zenless Zone Zero game context, providing game state and operation interface
        """
        ApplicationFactory.__init__(self, dodge_assistant_const)
        self.ctx: ZContext = ctx

    def create_application(self, instance_idx: int, group_id: str) -> Application:
        """
        Create a dodge assistant application instance.

        Create and return a dodge assistant application instance for automatic dodge functionality.

        Args:
            instance_idx: Account instance index
            group_id: Application group ID, allows grouping applications for running

        Returns:
            Application: Dodge assistant application instance
        """
        return DodgeAssistantApp(self.ctx)
