from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from enum import StrEnum
from typing import TYPE_CHECKING, Optional, TypeVar

from one_dragon.base.operation.context_event_bus import ContextEventBus
from one_dragon.base.operation.notify_pool import NotifyPool
from one_dragon.utils import thread_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng

if TYPE_CHECKING:
    from one_dragon.base.operation.application.application_config import (
        ApplicationConfig,
    )
    from one_dragon.base.operation.application.application_factory import (
        ApplicationFactory,
    )
    from one_dragon.base.operation.application_base import Application
    from one_dragon.base.operation.application_run_record import AppRunRecord
    from one_dragon.base.operation.one_dragon_context import OneDragonContext


class ApplicationRunContextStateEnum(StrEnum):
    """Application run context state enumeration."""

    STOP = "STOP"  # See code.
    RUNNING = "RUNNING"  # See code.
    PAUSE = "PAUSE"  # See code.


class ApplicationRunContextStateEventEnum(StrEnum):
    """Application run context state event enumeration."""

    START = "start"  # See code.
    PAUSE = "pause"  # See code.
    RESUME = "resume"  # See code.
    STOP = "stop"  # See code.


CONFIG = TypeVar('CONFIG', bound="ApplicationConfig")
RECORD = TypeVar('RECORD', bound="AppRunRecord")

class ApplicationRunContext:
    """
    Application run context management class.

    Responsible for managing the application lifecycle, state transitions, instance creation, and run scheduling.
    Provides functions such as application registration, status query, async execution, and maintains the currently running application information.

    Attributes:
        _application_factory_map: Application factory mapping, stores the mapping from app_id to factory
        _run_state: Current running state
        _executor: Thread pool executor for async application execution
        current_app_id: Currently running application ID
        current_instance_idx: Currently running instance index
        current_group_id: Currently running group ID
    """

    def __init__(
        self,
        ctx: OneDragonContext
    ):
        """
        Initialize the application run context.

        Create an empty factory mapping, set the initial state to stopped, initialize the thread pool and event bus.
        """
        self.ctx: OneDragonContext = ctx
        self._application_factory_map: dict[str, ApplicationFactory] = {}
        self._run_state: ApplicationRunContextStateEnum = (
            ApplicationRunContextStateEnum.STOP
        )
        self._executor = ThreadPoolExecutor(
            thread_name_prefix="one_dragon_app_run_context", max_workers=1
        )
        self.event_bus: ContextEventBus = ContextEventBus()
        self.default_group_apps: list = []  # ID

        # See code.
        self.current_app_id: Optional[str] = None
        self.current_instance_idx: Optional[int] = None
        self.current_group_id: Optional[str] = None
        self.current_application: Optional[Application] = None

        # ，
        self.notify_pool: NotifyPool = NotifyPool()

    def registry_application(
        self,
        factory: ApplicationFactory | list[ApplicationFactory],
        default_group: bool = False,
    ):
        """
        Register application factories.

Register application factories or a list of factories into the context, so that corresponding application instances can be created later via app_id.

Args:
    factory: Application factory instance or list of factories
    default_group: Whether the application belongs to the default application group, default is False
        """
        if isinstance(factory, list):
            for f in factory:
                self._application_factory_map[f.app_id] = f
                if default_group:
                    self.default_group_apps.append(f.app_id)
        else:
            self._application_factory_map[factory.app_id] = factory
            if default_group:
                self.default_group_apps.append(factory.app_id)

    def clear_applications(self) -> None:
        """
        Clear all registered application factories.

Called before refreshing application registrations, clears existing registration info.
        """
        self._application_factory_map.clear()
        self.default_group_apps.clear()

    @property
    def notify_app_map(self) -> dict[str, str]:
        """
        Return the dictionary of applications that need notification: {app_id: app_name}.

Notes:
    1. Determine whether notification is needed via the `need_notify` flag of the factory.
    2. If an application does not have an app_name set, use app_id as fallback value.

Returns:
    dict[str,str]: Mapping of applications where need_notify is True, sorted by app_id.
        """
        tmp: list[tuple[str, str]] = []
        for app_id, factory in self._application_factory_map.items():
            if factory.need_notify:
                app_name = factory.app_name or app_id
                tmp.append((app_id, app_name))

        return dict(sorted(tmp, key=lambda x: x[0]))

    def is_app_registered(self, app_id: str) -> bool:
        """
        Check whether an application is registered.

Args:
    app_id: Application ID

Returns:
    bool: Whether the application is registered
        """
        return app_id in self._application_factory_map

    def is_app_need_notify(self, app_id: str) -> bool:
        """
        Check whether an application needs notification.

Args:
    app_id: Application ID

Returns:
    bool: Whether the application needs notification, returns False if not registered
        """
        factory = self._application_factory_map.get(app_id)
        return factory.need_notify if factory else False

    def get_application(
        self, app_id: str, instance_idx: int, group_id: str
    ) -> Application:
        """
        Create an application instance.

Create an application instance with the specified parameters via the registered factory.

Args:
    app_id: Application ID
    instance_idx: Account instance index
    group_id: Application group ID, allows grouping applications for execution

Returns:
    Application: Created application instance
        """
        if app_id not in self._application_factory_map:
            raise Exception(f"应用未注册 {app_id}")
        factory = self._application_factory_map[app_id]
        return factory.create_application(instance_idx=instance_idx, group_id=group_id)

    def get_application_name(self, app_id: str) -> str:
        """
        Args:
            app_id: ID

        Returns:
            str:
        """
        if app_id not in self._application_factory_map:
            raise Exception(f"应用未注册 {app_id}")

        return self._application_factory_map[app_id].app_name

    def get_config(
        self,
        app_id: Optional[str] = None,
        instance_idx: Optional[int] = None,
        group_id: Optional[str] = None,
    ) -> CONFIG:
        """
        Get a configuration instance.

Get the application configuration with the specified parameters via the registered factory.

Args:
    app_id: Application ID, uses current running if empty
    instance_idx: Account instance index, uses current running if empty
    group_id: Application group ID, uses current running if empty; different groups can have different configurations

Returns:
    ApplicationConfig: Application configuration object

Raises:
    Exception: If the registered application does not require configuration (ApplicationFactory.create_config not implemented), calling this method raises an exception
        """
        if app_id is None:
            app_id = self.current_app_id
        if instance_idx is None:
            instance_idx = self.current_instance_idx
        if group_id is None:
            group_id = self.current_group_id

        if app_id is None or instance_idx is None or group_id is None:
            raise Exception("参数不能为空")

        if app_id not in self._application_factory_map:
            raise Exception(f"应用未注册 {app_id}")

        factory = self._application_factory_map[app_id]
        return factory.get_config(instance_idx, group_id)

    def get_run_record(
        self,
        app_id: Optional[str] = None,
        instance_idx: Optional[int] = None,
    ) -> RECORD:
        """
        Get a run record instance.

Get the application run record with the specified parameters via the registered factory.

Args:
    app_id: Application ID, uses current running if empty
    instance_idx: Account instance index, uses current running if empty

Returns:
    AppRunRecord: Run record object

Raises:
    Exception: If the subclass application does not require configuration (ApplicationFactory.create_run_record not implemented), calling this method raises an exception
        """
        if app_id is None:
            app_id = self.current_app_id
        if instance_idx is None:
            instance_idx = self.current_instance_idx

        if app_id is None or instance_idx is None:
            raise Exception("参数不能为空")

        if app_id not in self._application_factory_map:
            raise Exception(f"应用未注册 {app_id}")

        factory = self._application_factory_map[app_id]
        return factory.get_run_record(instance_idx)

    @property
    def is_context_stop(self) -> bool:
        """
        Check whether the context is in a stopped state.

Returns:
    bool: Whether it is in a stopped state
        """
        return self._run_state == ApplicationRunContextStateEnum.STOP

    @property
    def is_context_running(self) -> bool:
        """
        Check whether the context is in a running state.

Returns:
    bool: Whether it is in a running state
        """
        return self._run_state == ApplicationRunContextStateEnum.RUNNING

    @property
    def is_context_pause(self) -> bool:
        """
        Check whether the context is in a paused state.

Returns:
    bool: Whether it is in a paused state
        """
        return self._run_state == ApplicationRunContextStateEnum.PAUSE

    def start_running(self) -> bool:
        """
        Start running.

Set the context state to running, initialize the controller, and send a start event.
Only allowed to start running from stopped state.

Returns:
    bool: Whether the start was successful
        """
        if not self.is_context_stop:
            log.error(*log_nt('Please stop other running functions first before starting'))
            return False
        if self.ctx.controller is None:
            log.error(*log_nt('Controller not initialized'))
            return False

        if self.ctx.controller.init_before_context_run():
            self._run_state = ApplicationRunContextStateEnum.RUNNING
            self.event_bus.dispatch_event(
                ApplicationRunContextStateEventEnum.START, self._run_state
            )
            return True
        else:
            return False

    def stop_running(self):
        """
        Stop running.

Set the context state to stopped. If currently running, pause first, then send a stop event.
        """
        if self.is_context_stop:
            return
        if self.is_context_running:  # See code.
            self.switch_context_pause_and_run()
        self._run_state = ApplicationRunContextStateEnum.STOP
        log.info(*log_nt('Stop running'))
        self.event_bus.dispatch_event(
            ApplicationRunContextStateEventEnum.STOP, self._run_state
        )

    def switch_context_pause_and_run(self):
        """
        Toggle between pause and running states.

Switch between paused and running based on the current state, and send corresponding events.
        """
        if self._run_state == ApplicationRunContextStateEnum.RUNNING:
            log.info(*log_nt('Paused running'))
            self._run_state = ApplicationRunContextStateEnum.PAUSE
            self.event_bus.dispatch_event(
                ApplicationRunContextStateEventEnum.PAUSE, self._run_state
            )
        elif self._run_state == ApplicationRunContextStateEnum.PAUSE:
            log.info(*log_nt('Resume operation'))
            self._run_state = ApplicationRunContextStateEnum.RUNNING
            self.event_bus.dispatch_event(
                ApplicationRunContextStateEventEnum.RESUME, self._run_state
            )

    @property
    def run_status_text(self) -> str:
        if self._run_state == ApplicationRunContextStateEnum.STOP:
            return gt(Lng.OP_K_87BB5BBCC3)
        elif self._run_state == ApplicationRunContextStateEnum.RUNNING:
            return gt(Lng.OP_K_D679AEA3AA)
        elif self._run_state == ApplicationRunContextStateEnum.PAUSE:
            return gt(Lng.OP_K_741ACC93F2)
        else:
            return gt(Lng.OP_K_1622DC9B6B)

    def run_application(
        self,
        app_id: str,
        instance_idx: int,
        group_id: str,
        init_timeout: int = 60,
    ) -> bool:
        """
        Run the specified application synchronously.

Set the current running info, create an application instance and execute it, then clean up the running state.

Args:
    app_id: Application ID
    instance_idx: Account instance index
    group_id: Application group ID, allows grouping applications for execution
    init_timeout: Timeout (seconds) waiting for initialization

Returns:
    bool: Whether the run was successfully started (does not concern the execution result)
        """
        start_time = time.time()
        while not self.ctx.ready_for_application:
            now = time.time()
            if now - start_time >= init_timeout:
                log.error(*log_pt('Waiting for app %(p0)s initialization timeout', app_id))
                return False

            time.sleep(1)

        if not self.is_app_registered(app_id):
            log.error(*log_nt('Application %(p0)s not registered', p0=app_id))
            return False

        if not self.start_running():
            return False

        app = self.get_application(app_id, instance_idx, group_id)
        if app is None:
            log.error(*log_nt('Application %(p0)s not registered', p0=app_id))
            return False

        try:
            self.current_app_id = app_id
            self.current_instance_idx = instance_idx
            self.current_group_id = group_id
            self.current_application = app

            op_result = app.execute()
        except Exception:
            log.error(*log_pt('Failed to run app %(p0)s', app_id))
        finally:
            self.stop_running()
            self.current_app_id = None
            self.current_instance_idx = None
            self.current_group_id = None
            self.current_application = None

        return True

    def run_application_async(
        self,
        app_id: str,
        instance_idx: int,
        group_id: str,
        init_timeout: int = 60,
    ) -> bool:
        """
        Run the specified application asynchronously.

        Uses a thread pool to run the application in the background without blocking the main thread.
        Asynchronous execution can only be started when the context is in the stopped state.

        Args:
            app_id: Application ID
            instance_idx: Account instance index
            group_id: Application group ID, allows grouping applications for execution
            init_timeout: Timeout for waiting initialization (seconds)

        Returns:
            bool: Whether successfully submitted to the thread pool (result not tracked)
        """
        if not self.is_context_stop:
            return False

        if not self.is_app_registered(app_id):
            return False

        future = self._executor.submit(self.run_application, app_id, instance_idx, group_id, init_timeout)
        future.add_done_callback(thread_utils.handle_future_result)

        return True

    def check_and_update_all_run_record(self, instance_idx: int) -> None:
        """
        Args:
            instance_idx:
        """
        for app_id in self._application_factory_map.keys():
            try:
                run_record = self.get_run_record(app_id=app_id, instance_idx=instance_idx)
                run_record.check_and_update_status()
            except Exception:
                # See code.
                pass

    def after_app_shutdown(self) -> None:
        """
        Cleanup after the entire script finishes

        Close the application run context, including stopping current running tasks and clearing run state.
        """
        # ，
        self.stop_running()

        # See code.
        self._executor.shutdown(wait=False, cancel_futures=True)
