from abc import ABC
from types import ModuleType

from one_dragon.base.operation.application.application_config import ApplicationConfig
from one_dragon.base.operation.application_base import Application
from one_dragon.base.operation.application_run_record import AppRunRecord


class ApplicationFactory(ABC):
    """
    Abstract base class for application factory.

    Factory class responsible for creating application instances, application configurations, and run records, providing a caching mechanism to avoid duplicate creation.
    Each concrete application needs to inherit this class and implement its abstract methods to define the creation logic of the application.

    Application grouping:
        - Declare whether it belongs to the default application group via the `default_group` parameter of the constructor
        - Default is True, meaning the application will appear in the one-dragon run list
        - In the const file, you can define `DEFAULT_GROUP = False` to indicate it does not belong to the default group
    """

    # app_const
    REQUIRED_CONST_FIELDS: tuple[str, ...] = (
        'APP_ID',
        'APP_NAME',
        'DEFAULT_GROUP',
        'NEED_NOTIFY',
    )

    # （）
    OPTIONAL_PLUGIN_FIELDS: tuple[str, ...] = (
        'PLUGIN_AUTHOR',
        'PLUGIN_HOMEPAGE',
        'PLUGIN_VERSION',
        'PLUGIN_DESCRIPTION',
    )

    def __init__(self, app_const: ModuleType):
        """
        Initialize application factory.

        Automatically parse the following fields from the app_const module:
            - APP_ID: Application unique identifier
            - APP_NAME: Display application name
            - DEFAULT_GROUP: Whether it belongs to the default application group
            - NEED_NOTIFY: Whether the application needs notification

        Args:
            app_const: Application constant module
        """
        self.app_id: str = app_const.APP_ID
        self.app_name: str = app_const.APP_NAME
        self.default_group: bool = app_const.DEFAULT_GROUP
        self.need_notify: bool = app_const.NEED_NOTIFY
        self._config_cache: dict[str, ApplicationConfig] = {}
        self._run_record_cache: dict[str, AppRunRecord] = {}

    def create_application(self, instance_idx: int, group_id: str) -> Application:
        """
        Create application instance.

        Implemented by subclass to create specific application instance object.

        Args:
            instance_idx: Account instance index
            group_id: Application group ID, used to run applications in groups

        Returns:
            Application: Created application instance object
        """
        raise Exception(f"未提供应用创建方法 {self.app_id}")

    def create_config(
        self, instance_idx: int, group_id: str
    ) -> ApplicationConfig:
        """
        Create configuration instance.

        Implemented by subclass to create specific configuration object for the application.

        Args:
            instance_idx: Account instance index
            group_id: Application group ID, different groups can have different configurations

        Returns:
            ApplicationConfig: Created configuration object
        """
        raise Exception(f"未提供应用配置创建方法 {self.app_id}")

    def create_run_record(self, instance_idx: int) -> AppRunRecord:
        """
        Create run record instance.

        Implemented by subclass to create a run record object for the application, used to record running status and history.

        Args:
            instance_idx: Account instance index

        Returns:
            AppRunRecord: Created run record object
        """
        raise Exception(f"未提供应用运行记录创建方法 {self.app_id}")

    def get_config(
        self, instance_idx: int, group_id: str
    ) -> ApplicationConfig:
        """
        Get configuration instance.

        Uses caching mechanism: returns cached configuration if exists, otherwise creates new one and caches it.

        Args:
            instance_idx: Account instance index
            group_id: Application group ID, different groups can have different configurations

        Returns:
            ApplicationConfig: Configuration object

        Raises:
            Exception: If the subclass does not require configuration (i.e., does not provide create_config), calling this method will raise an exception
        """
        key = f"{instance_idx}_{group_id}"
        if key in self._config_cache:
            return self._config_cache[key]

        config = self.create_config(instance_idx, group_id)
        if config is not None:
            self._config_cache[key] = config

        return config

    def get_run_record(self, instance_idx: int) -> AppRunRecord:
        """
        Get run record instance.

        Uses caching mechanism: returns cached record if exists, otherwise creates new one and caches it.

        Args:
            instance_idx: Account instance index

        Returns:
            AppRunRecord: Run record object, returns None if creation fails

        Raises:
            Exception: If the subclass does not require configuration (i.e., does not provide create_run_record), calling this method will raise an exception
        """
        key = f"{instance_idx}"
        if key in self._run_record_cache:
            return self._run_record_cache[key]

        record = self.create_run_record(instance_idx)
        if record is not None:
            self._run_record_cache[key] = record

        return record
