import logging
import sys
import time
from contextlib import suppress
from dataclasses import dataclass
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

from one_dragon.utils import os_utils

LOGGER_NAME = 'OneDragon'
_HANDLER_OWNER_ATTR = '_one_dragon_logger_owner'
_ROLLOVER_SKIP_WARNED: set[str] = set()


class SafeTimedRotatingFileHandler(TimedRotatingFileHandler):
    """Skip rollover when another process locks the log file (common on Windows)."""

    def doRollover(self) -> None:
        try:
            super().doRollover()
        except (PermissionError, OSError) as exc:
            winerror = getattr(exc, 'winerror', None)
            if not isinstance(exc, PermissionError) and winerror != 32:
                raise
            if self.stream is None:
                self.stream = self._open()
            current_time = int(time.time())
            self.rolloverAt = self.computeRollover(current_time)
            log_path = self.baseFilename
            if log_path not in _ROLLOVER_SKIP_WARNED:
                _ROLLOVER_SKIP_WARNED.add(log_path)
                with suppress(Exception):
                    sys.stderr.write(
                        f'[OneDragon] log rollover skipped (file in use): {log_path}\n'
                    )


@dataclass(slots=True)
class LoggerConfig:
    level: int = logging.INFO
    log_file_path: str | None = None
    default_name: str = 'log.txt'
    add_console_handler: bool = True
    propagate: bool = False


@dataclass(slots=True)
class ProjectRuntimeLoggingContext:
    """Runtime log splitting result explicitly enabled by the project."""

    project_logger: logging.Logger
    framework_logger: logging.Logger
    project_log_file_path: str
    framework_log_file_path: str


def get_log_formatter() -> logging.Formatter:
    return logging.Formatter(
        '[%(asctime)s.%(msecs)03d] [%(filename)s %(lineno)d] [%(levelname)s]: %(message)s',
        '%H:%M:%S',
    )


def configure_logger(logger: logging.Logger, config: LoggerConfig) -> logging.Logger:
    """
    Explicitly configure logger.

    Single responsibility: adjust an existing logger to the target configuration.
    Only replaces handlers created by the framework, does not remove externally added handlers.
    """
    _close_managed_handlers(logger)
    logger.setLevel(config.level)
    logger.propagate = config.propagate
    logger.addHandler(_build_file_handler(logger, config))
    if config.add_console_handler:
        logger.addHandler(_prepare_handler(logging.StreamHandler(), logger, config))
    _install_i18n_log_wrappers(logger)
    return logger


def get_or_create_logger(name: str, config: LoggerConfig | None = None) -> logging.Logger:
    """
    Get logger by name.

    - If the framework has not yet attached a default handler for this logger, initialize with given config
    - If already initialized, reuse it directly
    - Does not skip default framework configuration even if external handlers are attached
    """
    logger = logging.getLogger(name)
    if any(_handler_belongs_to_logger(handler, logger) for handler in logger.handlers):
        return logger
    return configure_logger(logger, config or LoggerConfig())


def configure_project_runtime_logging(
    project_logger_name: str,
    project_log_file_path: str,
    framework_log_file_path: str,
    *,
    level: int = logging.INFO,
    project_add_console_handler: bool = False,
    framework_add_console_handler: bool = False,
    framework_logger_name: str = LOGGER_NAME,
) -> ProjectRuntimeLoggingContext:
    """
    Explicitly enable separation of project logs and framework logs at runtime.

    Default framework logs still go to `log.txt`; only when the project actively calls this function,
    the project logger and framework logger are redirected to specified files respectively.
    """
    if project_logger_name == framework_logger_name:
        raise ValueError(
            'configure_project_runtime_logging 需要不同的 '
            'project_logger_name 和 framework_logger_name；否则 '
            '_configure_runtime_logger 会对同一个 logger 调用两次 '
            '_close_managed_handlers，导致 ProjectRuntimeLoggingContext '
            '静默丢失其中一套 handler 配置。'
        )

    project_logger = logging.getLogger(project_logger_name)
    framework_logger = logging.getLogger(framework_logger_name)

    framework_logger = _configure_runtime_logger(
        framework_logger,
        log_file_path=framework_log_file_path,
        level=level,
        add_console_handler=framework_add_console_handler,
    )
    project_logger = _configure_runtime_logger(
        project_logger,
        log_file_path=project_log_file_path,
        level=level,
        add_console_handler=project_add_console_handler,
    )
    return ProjectRuntimeLoggingContext(
        project_logger=project_logger,
        framework_logger=framework_logger,
        project_log_file_path=project_log_file_path,
        framework_log_file_path=framework_log_file_path,
    )


def _configure_runtime_logger(
    logger: logging.Logger,
    *,
    log_file_path: str,
    level: int,
    add_console_handler: bool,
) -> logging.Logger:
    return configure_logger(
        logger,
        LoggerConfig(
            level=level,
            log_file_path=log_file_path,
            add_console_handler=add_console_handler,
            propagate=False,
        ),
    )


def get_log_file_path(log_file_path: str | None = None, default_name: str = 'log.txt') -> str:
    """
    Get log file path.

    - When `log_file_path` is not provided, use default filename under working directory `.log/`
    - When relative path/filename is given, still place under working directory `.log/`
    - When absolute path is given, use it directly
    """
    configured = (log_file_path or '').strip()
    if not configured:
        configured = default_name
    path = Path(configured)
    if path.is_absolute():
        return str(path)
    return str(Path(os_utils.get_path_under_work_dir('.log')) / path)


def get_logger() -> logging.Logger:
    """
    Get framework default logger.

    If not initialized, initialize once with default config; if framework default handler already exists, reuse directly.
    """
    return get_or_create_logger(LOGGER_NAME, LoggerConfig())


def set_log_level(level: int, logger: logging.Logger | None = None) -> None:
    """
    :param level:
    :return:
    """
    target = logger or log
    target.setLevel(level)
    for handler in target.handlers:
        if not _handler_belongs_to_logger(handler, target):
            continue
        handler.setLevel(level)


def mask_text(text: str) -> str:
    """
    Mask the given text, keeping some first and last characters, replacing the rest with *.
    If the number of characters is less than 5, only the first character is kept unmasked.

    :param text: Text to mask
    :return: Masked text
    """
    if len(text) < 5:
        return text[0] + '*' * (len(text) - 1)
    else:
        return text[:2] + '*' * (len(text) - 4) + text[-2:]


def _close_managed_handlers(logger: logging.Logger) -> None:
    for handler in list(logger.handlers):
        if not _handler_belongs_to_logger(handler, logger):
            continue
        logger.removeHandler(handler)
        with suppress(Exception):
            handler.close()


def _handler_belongs_to_logger(handler: logging.Handler, logger: logging.Logger) -> bool:
    return getattr(handler, _HANDLER_OWNER_ATTR, None) == logger.name


def _build_file_handler(logger: logging.Logger, config: LoggerConfig) -> logging.Handler:
    handler = SafeTimedRotatingFileHandler(
        get_log_file_path(config.log_file_path, default_name=config.default_name),
        when='midnight',
        interval=1,
        backupCount=3,
        encoding='utf-8',
        delay=True,
    )
    return _prepare_handler(handler, logger, config)


def _prepare_handler(
    handler: logging.Handler,
    logger: logging.Logger,
    config: LoggerConfig,
) -> logging.Handler:
    setattr(handler, _HANDLER_OWNER_ATTR, logger.name)
    handler.setLevel(config.level)
    handler.setFormatter(get_log_formatter())
    return handler


_WRAPPED_LOGGER_NAMES: set[str] = set()


def _maybe_translate_log_message(msg: object, args: tuple[object, ...]) -> tuple[object, tuple[object, ...]]:
    try:
        from one_dragon.utils.i18_utils import get_default_lang, gt

        if get_default_lang() == 'zh' or not isinstance(msg, str):
            return msg, args
        translated = gt(msg, 'log')
        if translated == msg:
            # log.info(gt('...')) uses ui catalog — fallback without changing call sites
            translated = gt(msg, 'ui')
        return translated, args
    except Exception:
        return msg, args


def _install_i18n_log_wrappers(logger: logging.Logger) -> None:
    """Translate static log templates via gettext log/ui modules."""
    if logger.name in _WRAPPED_LOGGER_NAMES:
        return
    _WRAPPED_LOGGER_NAMES.add(logger.name)
    for name in ('debug', 'info', 'warning', 'error', 'critical', 'exception'):
        original = getattr(logger, name)

        def make_wrapper(orig):  # noqa: ANN001
            def wrapper(msg: object, *args: object, **kwargs: object) -> None:
                t_msg, t_args = _maybe_translate_log_message(msg, args)
                return orig(t_msg, *t_args, **kwargs)

            return wrapper

        setattr(logger, name, make_wrapper(original))


log = get_logger()
_install_i18n_log_wrappers(log)
