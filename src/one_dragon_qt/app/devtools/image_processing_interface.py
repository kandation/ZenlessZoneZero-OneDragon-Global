from qfluentwidgets import FluentIcon

from one_dragon.base.operation.one_dragon_context import OneDragonContext
from one_dragon_qt.widgets.pivot_navi_interface import PivotNavigatorInterface
from one_dragon_qt.app.devtools.image_stitching_interface import ImageStitchingInterface
from one_dragon_qt.app.devtools.image_matting_interface import ImageMattingInterface
from one_dragon.i18n import Lng


class ImageProcessingInterface(PivotNavigatorInterface):
    """Image processing interface"""

    def __init__(self, ctx: OneDragonContext, parent=None):
        self.ctx: OneDragonContext = ctx
        
        PivotNavigatorInterface.__init__(
            self,
            object_name='image_processing_interface',
            nav_text_cn=Lng.UI_K_7808A68EE1,
            nav_icon=FluentIcon.PHOTO,
            parent=parent,
        )

    def create_sub_interface(self):
        """Create sub-interface"""
        
        # See code.
        self.add_sub_interface(ImageStitchingInterface(self.ctx, parent=self))
        
        # See code.
        self.add_sub_interface(ImageMattingInterface(self.ctx, parent=self))
