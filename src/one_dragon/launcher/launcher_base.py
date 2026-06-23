import argparse

from one_dragon.utils.i18_utils import gt


class LauncherBase:
    """Base launcher for CLI entry points."""

    def __init__(self, description: str | None = None):
        self.description = description or gt('Application launcher')
        self.parser = None
        self.args = None

    def setup_parser(self) -> None:
        """Create argument parser."""
        self.parser = argparse.ArgumentParser(description=self.description, add_help=False)
        self.parser.add_argument(
            '-h', '--help', action='help',
            help=gt('Show help message'),
        )
        self.add_custom_arguments(self.parser)
        self.add_common_arguments(self.parser)
        self.args = self.parser.parse_args()

    def add_custom_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Add custom arguments; override in subclass."""
        pass

    def add_common_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Add shared CLI flags."""
        parser.add_argument(
            '-c', '--close-game', action='store_true',
            help=gt('Close the game after the run completes'),
        )
        parser.add_argument(
            '-s', '--shutdown', type=int, nargs='?', const=60,
            help=gt('Shut down PC after run; optional delay in seconds (default 60)'),
        )
        parser.add_argument(
            '-i', '--instance', type=str,
            help=gt('Account instance indices to run, comma-separated (e.g. 1,2)'),
        )

    def run(self) -> None:
        """Parse args and run."""
        self.setup_parser()
        self.main(self.args)

    def main(self, args) -> None:
        """Main logic; override in subclass."""
        pass
