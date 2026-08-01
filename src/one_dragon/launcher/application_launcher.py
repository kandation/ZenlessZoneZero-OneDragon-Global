import sys
from typing import List, Optional

from one_dragon.base.operation.application import application_const
from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon.launcher.launcher_base import LauncherBase
from one_dragon.utils import cmd_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log


class ApplicationLauncher(LauncherBase):
    """OneDragon application launcher."""

    def __init__(self):
        LauncherBase.__init__(self, gt('OneDragon application launcher'))
        self.ctx: Optional[OneDragonContext] = None

    @staticmethod
    def parse_comma_separated_values(value: str, convert_func=None) -> List:
        """Parse comma-separated values."""
        if not value:
            return []
        items = [item.strip() for item in value.split(',') if item.strip()]

        if convert_func is None:
            return items

        try:
            return [convert_func(item) for item in items]
        except ValueError:
            log.error(*log_pt('Invalid parameter value: %(p0)s', value))
            return []

    def create_context(self) -> OneDragonContext:
        """Create context, subclass implementation"""
        pass

    def set_temp_instance_config(self, instance_indices: List[int]) -> bool:
        """Set temporary instance configuration."""
        if not instance_indices:
            return False

        self.ctx.one_dragon_config.set_temp_instance_indices(instance_indices)

        # See code.
        valid_instances = [idx for idx in instance_indices
                           if any(instance.idx == idx for instance in self.ctx.one_dragon_config.instance_list)]

        if valid_instances:
            log.info(*log_pt('Specified run instance: %(p0)s', valid_instances))
            return True
        else:
            self.ctx.one_dragon_config.clear_temp_instance_indices()
            return False

    def init_context(self) -> None:
        """Initialize context."""
        self.ctx = self.create_context()
        self.ctx.init_async()

    def process_arguments(self, args) -> None:
        """Process command line arguments."""
        if args.instance:
            instance_indices = self.parse_comma_separated_values(args.instance, int)
            if not self.set_temp_instance_config(instance_indices):
                log.error(*log_nt('No valid instance found'))
                self.ctx.after_app_shutdown()
                sys.exit(1)

    def run_application(self, args) -> None:
        """Run the application"""
        try:
            # See code.
            self.ctx.run_context.run_application(
                app_id=application_const.ONE_DRAGON_APP_ID,
                instance_idx=self.ctx.current_instance_idx,
                group_id=application_const.DEFAULT_GROUP_ID,
            )

            # See code.
            if args.close_game:
                self.ctx.controller.close_game()
            if args.shutdown:
                cmd_utils.shutdown_sys(args.shutdown)
        finally:
            self.ctx.after_app_shutdown()

    def main(self, args) -> None:
        """Execute the main logic"""
        self.init_context()
        self.process_arguments(args)
        self.run_application(args)
