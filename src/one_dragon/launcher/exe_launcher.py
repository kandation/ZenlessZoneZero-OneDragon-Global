import argparse
import sys

import pyuac

from one_dragon.launcher.launcher_base import LauncherBase
from one_dragon.utils.i18_utils import gt


class ExeLauncher(LauncherBase):
    """EXE"""

    def __init__(self, description: str, version: str):
        LauncherBase.__init__(self, description)
        self.version = version

    def add_custom_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Add custom arguments"""
        parser.add_argument("-v", "--version", action="store_true", help=gt('Show version number'))
        parser.add_argument("-o", "--onedragon", action="store_true", help=gt('One-click task running'))

    def show_version(self) -> None:
        """Show version information"""
        print(f"{self.description} {self.version}")
        sys.exit(0)

    def build_launch_args(self, args) -> list[str]:
        """Build the launch argument list"""
        launch_args = []
        if args.instance:
            launch_args.extend(["--instance", args.instance])
        if args.close_game:
            launch_args.append("--close-game")
        if args.shutdown:
            launch_args.extend(["--shutdown", str(args.shutdown)])

        return launch_args

    def run_onedragon_mode(self, launch_args) -> None:
        """Run OneDragon mode, subclass implementation"""
        pass

    def run_gui_mode(self) -> None:
        """Run GUI mode, subclass implementation"""
        pass

    def main(self, args) -> None:
        """Execute the main logic"""
        if args.version:
            self.show_version()

        if not args.onedragon and (args.close_game or args.shutdown or args.instance):
            print(gt('Error: Parameters --close-game, --shutdown, --instance can only be used when specifying --onedragon'))
            sys.exit(1)

        if not pyuac.isUserAdmin():
            pyuac.runAsAdmin(sys.argv, wait=False)
            sys.exit(0)
        else:
            if args.onedragon:
                launch_args = self.build_launch_args(args)
                self.run_onedragon_mode(launch_args)
            else:
                self.run_gui_mode()
