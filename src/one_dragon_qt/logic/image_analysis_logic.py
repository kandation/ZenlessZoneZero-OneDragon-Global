import cv2
import numpy as np

from one_dragon.base.cv_process.cv_code_generator import CvCodeGenerator
from one_dragon.base.cv_process.cv_pipeline import CvPipeline, CvPipelineContext
from one_dragon.base.cv_process.cv_step import CvStep
from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon.base.screen.template_info import TemplateInfo
from one_dragon.utils import cv2_utils


class ImageAnalysisLogic:
    """
    UI logic layer (foreground) of CV pipeline visual debugger. Responsible for responding to UI events, calling core CV services, and managing UI state.
    """

    def __init__(self, ctx: OneDragonContext):
        """
        Initialize business logic
        """
        self.ctx: OneDragonContext = ctx
        self.cv_service = ctx.cv_service  # See code.

        self.pipeline: CvPipeline = CvPipeline()
        self.context: CvPipelineContext = None
        self.active_pipeline_name: str = None  # See code.

        self.view_options: list[str] = ['原始图像', '遮罩', '最终结果']
        self.current_view_index: int = 0

        # UI，
        self.available_steps: dict[str, type[CvStep]] = self.cv_service.available_steps

    def get_available_step_names(self) -> list[str]:
        """
        Get names of all available steps
        """
        return list(self.available_steps.keys())

    def add_step(self, step_name: str):
        """
        Add a step to the pipeline
        """
        if step_name in self.available_steps:
            step_class = self.available_steps[step_name]
            self.pipeline.steps.append(step_class())

    def remove_step(self, index: int):
        """
        Remove a step from the pipeline
        """
        if 0 <= index < len(self.pipeline.steps):
            self.pipeline.steps.pop(index)

    def move_step_up(self, index: int):
        """
        Move a step up
        """
        if index > 0 and index < len(self.pipeline.steps):
            self.pipeline.steps.insert(index - 1, self.pipeline.steps.pop(index))

    def move_step_down(self, index: int):
        """
        Move a step down
        """
        if index >= 0 and index < len(self.pipeline.steps) - 1:
            self.pipeline.steps.insert(index + 1, self.pipeline.steps.pop(index))

    def execute_pipeline(self) -> tuple[np.ndarray, list[str]]:
        """
        Execute the pipeline
        """
        if self.context is None or self.context.source_image is None:
            return None, ["请先加载图片"]

        # pipeline  execute， service
        self.context = self.pipeline.execute(
            source_image=self.context.source_image,
            service=self.cv_service,
            debug_mode=True
        )

        # See code.
        self.current_view_index = 2
        return self.get_display_image(), self.context.analysis_results

    def toggle_display(self):
        """
        Toggle displayed image
        """
        self.current_view_index = (self.current_view_index + 1) % len(self.view_options)

    def get_current_view_name(self) -> str:
        """
        Get current view name
        """
        if not self.view_options:
            return "无"
        return self.view_options[self.current_view_index]

    def load_image_from_path(self, file_path: str) -> bool:
        """
        Load image from file path and initialize related state.
        """
        try:
            source_image = cv2_utils.read_image(file_path)
            if source_image is None:
                return False

            return self._init_context_with_image(source_image)
        except Exception:
            return False

    def load_image_from_array(self, image_array: np.ndarray) -> bool:
        """
        Load image from numpy array and initialize related state.
:param image_array: RGB format numpy array
        """
        try:
            if image_array is None:
                return False

            return self._init_context_with_image(image_array)
        except Exception:
            return False

    def _init_context_with_image(self, source_image: np.ndarray) -> bool:
        """
        context
        :param source_image: RGB
        """
        self.context = CvPipelineContext(source_image, service=self.cv_service, debug_mode=True)

        height, width = source_image.shape[:2]
        self.context.mask_image = np.full((height, width), 255, dtype=np.uint8)

        self.current_view_index = 0
        return True

    def get_display_image(self) -> np.ndarray:
        """
        Get the current display image
        """
        if self.context is None:
            return None

        view_name = self.get_current_view_name()
        if view_name == '原始图像':
            return self.context.source_image
        elif view_name == '遮罩':
            return self.context.mask_image
        elif view_name == '最终结果':
            return self.context.display_image
        else:
            return self.context.source_image

    def get_color_info_at(self, image_x: int, image_y: int) -> dict | None:
        """
        Get color information at a coordinate point on the image. It returns the color of both the current displayed image and the original image.
        """
        if self.context is None:
            return None

        # 1.
        display_image = self.get_display_image()
        if display_image is None:
            return None

        # 2.
        image_height, image_width = display_image.shape[:2]
        if not (0 <= image_y < image_height and 0 <= image_x < image_width):
            return None

        # 3.
        display_color_value = display_image[image_y, image_x]
        if len(display_image.shape) == 2:  # See code.
            display_rgb = (int(display_color_value), int(display_color_value), int(display_color_value))
        else:  # BGR/RGB
            # ：OpenCVBGR，RGB
            display_rgb = (int(display_color_value[0]), int(display_color_value[1]), int(display_color_value[2]))
        display_hsv_raw = cv2.cvtColor(np.uint8([[display_rgb]]), cv2.COLOR_RGB2HSV)[0][0]
        display_hsv = (int(display_hsv_raw[0]), int(display_hsv_raw[1]), int(display_hsv_raw[2]))

        # 4.
        offset_x, offset_y = self.context.crop_offset
        source_x = image_x + offset_x
        source_y = image_y + offset_y

        source_image = self.context.source_image
        source_rgb = None
        source_hsv = None
        if source_image is not None:
            source_height, source_width = source_image.shape[:2]
            if 0 <= source_y < source_height and 0 <= source_x < source_width:
                source_color_rgb = source_image[source_y, source_x]
                source_rgb = (int(source_color_rgb[0]), int(source_color_rgb[1]), int(source_color_rgb[2]))
                source_hsv_raw = cv2.cvtColor(np.uint8([[source_rgb]]), cv2.COLOR_RGB2HSV)[0][0]
                source_hsv = (int(source_hsv_raw[0]), int(source_hsv_raw[1]), int(source_hsv_raw[2]))

        return {
            'pos': (image_x, image_y),
            'source_pos': (source_x, source_y),
            'display_rgb': display_rgb,
            'display_hsv': display_hsv,
            'source_rgb': source_rgb,
            'source_hsv': source_hsv
        }

    def get_pipeline_code(self) -> str:
        """
        Generate code for the entire pipeline
        """
        return CvCodeGenerator.generate_code(self.pipeline.steps)

    # ==================== (CvService) ====================

    def get_pipeline_names(self) -> list[str]:
        return self.cv_service.get_pipeline_names()

    def save_pipeline(self, name: str) -> bool:
        if self.cv_service.save_pipeline(name, self.pipeline):
            self.active_pipeline_name = name
            return True
        return False

    def load_pipeline(self, name: str) -> bool:
        pipeline = self.cv_service.load_pipeline(name)
        if pipeline is not None:
            self.pipeline = pipeline
            self.active_pipeline_name = name
            return True
        return False

    def delete_pipeline(self, name: str):
        self.cv_service.delete_pipeline(name)
        if self.active_pipeline_name == name:
            self.active_pipeline_name = None
            self.pipeline = CvPipeline()

    def rename_pipeline(self, old_name: str, new_name: str):
        self.cv_service.rename_pipeline(old_name, new_name)
        if self.active_pipeline_name == old_name:
            self.active_pipeline_name = new_name

    # ==================== (CvService) ====================

    def get_screen_names(self) -> list[str]:
        """
        Get all screen names for UI dropdown.
        """
        return list(self.ctx.screen_loader.screen_info_map.keys())

    def get_area_names_by_screen(self, screen_name: str) -> list[str]:
        """
        Get area names under a given screen.
        """
        screen = self.ctx.screen_loader.get_screen(screen_name)
        if screen is None:
            return []
        return [area.area_name for area in screen.area_list]

    def get_template_names(self) -> list[str]:
        return self.cv_service.get_template_names()

    def get_template_info_list(self) -> list[TemplateInfo]:
        """
        Get information of all templates
        """
        return self.ctx.template_loader.get_all_template_info_from_disk(need_raw=True, need_config=True)

    def save_contour_as_template(self, template_name: str, contour_index: int) -> bool:
        """
        Save a contour from the current context as a template
        """
        if self.context is None or not self.context.contours or not (0 <= contour_index < len(self.context.contours)):
            return False

        contour_to_save = self.context.contours[contour_index]
        return self.cv_service.save_template_contour(template_name, contour_to_save)

    def load_template_contour(self, template_name: str) -> np.ndarray:
        return self.cv_service.load_template_contour(template_name)

    def delete_template(self, template_name: str):
        self.cv_service.delete_template_contour(template_name)

    def rename_template(self, old_name: str, new_name: str):
        self.cv_service.rename_template_contour(old_name, new_name)

    def get_hsv_analysis_in_rect(self, left: int, top: int, right: int, bottom: int) -> dict | None:
        """
        HSV
        :param left: 
        :param top: 
        :param right: 
        :param bottom: 
        :return: HSV
        """
        if self.context is None or self.context.source_image is None:
            return None

        # See code.
        display_image = self.get_display_image()
        if display_image is None:
            return None

        # See code.
        offset_x, offset_y = self.context.crop_offset
        source_left = left + offset_x
        source_top = top + offset_y
        source_right = right + offset_x
        source_bottom = bottom + offset_y

        # HSV
        hsv_result = cv2_utils.get_hsv_range_in_rect(
            self.context.source_image,
            source_left, source_top, source_right, source_bottom
        )

        return hsv_result
