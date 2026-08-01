import os
import shutil
import threading
import time
from collections.abc import Callable
from logging import DEBUG

from cv2.typing import MatLike

from one_dragon.base.matcher.match_result import MatchResult, MatchResultList
from one_dragon.base.matcher.ocr import ocr_utils
from one_dragon.base.matcher.ocr.ocr_match_result import OcrMatchResult
from one_dragon.base.matcher.ocr.ocr_matcher import OcrMatcher
from one_dragon.base.web.common_downloader import CommonDownloaderParam
from one_dragon.base.web.zip_downloader import ZipDownloader
from one_dragon.utils import http_utils, os_utils, str_utils
from one_dragon.utils.i18_utils import gt
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log

DEFAULT_OCR_MODEL_NAME: str = 'ppocrv5'
TH_OCR_MODEL_NAME: str = 'ppocrv5_th'
THAI_REC_ONNX_URL: str = (
    'https://huggingface.co/monkt/paddleocr-onnx/resolve/main/languages/thai/rec.onnx'
)
THAI_DICT_URL: str = (
    'https://huggingface.co/monkt/paddleocr-onnx/resolve/main/languages/thai/dict.txt'
)


def _log_ocr_debug(summary: str, elapsed_s: float) -> None:
    """Log OCR at DEBUG only when text was recognized (skip empty scans)."""
    if not log.isEnabledFor(DEBUG) or not summary:
        return
    log.debug(*log_nt(
        'OCR result %(texts)s in %(seconds).2f s',
        texts=summary,
        seconds=elapsed_s,
    ))
GITHUB_DOWNLOAD_URL: str = 'https://github.com/OneDragon-Anything/OneDragon-Env/releases/download'
GITEE_DOWNLOAD_URL: str = 'https://gitee.com/OneDragon-Anything/OneDragon-Env/releases/download'


def get_ocr_model_dir(ocr_model_name: str) -> str:
    return os_utils.get_path_under_work_dir('assets', 'models', 'onnx_ocr', ocr_model_name)


def get_ocr_download_url_github(ocr_model_name: str) -> str:
    return get_ocr_download_url(GITHUB_DOWNLOAD_URL, ocr_model_name)


def get_ocr_download_url_gitee(ocr_model_name: str) -> str:
    return get_ocr_download_url(GITEE_DOWNLOAD_URL, ocr_model_name)


def get_ocr_download_url(website: str, ocr_model_name: str) -> str:
    return f'{website}/{ocr_model_name}/{ocr_model_name}.zip'


def get_final_file_list(ocr_model_name: str) -> list[str]:
    """
    :param ocr_model_name: 
    :return:
    """
    base_dir = get_ocr_model_dir(ocr_model_name)
    dict_name = 'ppocrv5_th_dict.txt' if ocr_model_name == TH_OCR_MODEL_NAME else 'ppocrv5_dict.txt'
    return [
        os.path.join(base_dir, 'det.onnx'),
        os.path.join(base_dir, 'rec.onnx'),
        os.path.join(base_dir, 'cls.onnx'),
        os.path.join(base_dir, dict_name),
        os.path.join(base_dir, 'simfang.ttf'),
    ]


def ocr_model_for_game_language(game_language: str | None) -> str:
    """Pick ONNX OCR bundle from game client language (not UI language)."""
    if game_language == 'th':
        return TH_OCR_MODEL_NAME
    return DEFAULT_OCR_MODEL_NAME


def _download_url_to_file(
    url: str,
    dest_path: str,
    *,
    proxy_url: str | None = None,
    progress_callback: Callable[[float, str], None] | None = None,
) -> bool:
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    try:
        return http_utils.download_file(
            url,
            dest_path,
            proxy=proxy_url,
            progress_callback=progress_callback,
        )
    except Exception:
        log.error(*log_nt('Failed to download OCR asset from %(url)s', url=url), exc_info=True)
        return False


def ensure_thai_ocr_model_files(
    *,
    proxy_url: str | None = None,
    progress_callback: Callable[[float, str], None] | None = None,
) -> bool:
    """Assemble ``ppocrv5_th``: shared det/cls from ``ppocrv5`` + Thai rec/dict from HuggingFace."""
    th_dir = get_ocr_model_dir(TH_OCR_MODEL_NAME)
    base_dir = get_ocr_model_dir(DEFAULT_OCR_MODEL_NAME)
    os.makedirs(th_dir, exist_ok=True)

    for name in ('det.onnx', 'cls.onnx', 'simfang.ttf'):
        dst = os.path.join(th_dir, name)
        src = os.path.join(base_dir, name)
        if os.path.isfile(dst):
            continue
        if not os.path.isfile(src):
            log.error(*log_nt('Base OCR model missing %(path)s — download ppocrv5 first', path=src))
            return False
        shutil.copy2(src, dst)

    rec_path = os.path.join(th_dir, 'rec.onnx')
    dict_path = os.path.join(th_dir, 'ppocrv5_th_dict.txt')
    if not os.path.isfile(rec_path):
        log.info(*log_nt('Downloading Thai OCR recognition model'))
        if not _download_url_to_file(
            THAI_REC_ONNX_URL,
            rec_path,
            proxy_url=proxy_url,
            progress_callback=progress_callback,
        ):
            return False
    if not os.path.isfile(dict_path):
        log.info(*log_nt('Downloading Thai OCR character dictionary'))
        if not _download_url_to_file(
            THAI_DICT_URL,
            dict_path,
            proxy_url=proxy_url,
            progress_callback=progress_callback,
        ):
            return False

    return all(os.path.isfile(path) for path in get_final_file_list(TH_OCR_MODEL_NAME))


class OnnxOcrParam:
    """
    OCR configuration entity class, containing various parameter settings of the OCR engine
    Default values see onnxocr.utils
    """

    def __init__(
            self,
            ocr_model_name: str = DEFAULT_OCR_MODEL_NAME,
            det_model_name: str = 'det.onnx',
            rec_model_name: str = 'rec.onnx',
            cls_model_name: str = 'cls.onnx',
            dict_name: str = 'ppocrv5_dict.txt',
            font_name: str = 'simfang.ttf',
            use_gpu: bool = False,
            use_angle_cls: bool = False,
            det_limit_side_len: float = 960.0,
    ):
        self.ocr_model_name: str = ocr_model_name
        self.models_dir: str = get_ocr_model_dir(ocr_model_name)
        # ===================================================================
        # I.  (Device & Performance)
        # ===================================================================
        self.use_gpu = use_gpu  # GPU

        # ===================================================================
        # II.  (Model Paths)
        # ===================================================================
        self.det_model_dir = os.path.join(self.models_dir, det_model_name)  # See code.
        self.rec_model_dir = os.path.join(self.models_dir, rec_model_name)  # See code.
        self.cls_model_dir = os.path.join(self.models_dir, cls_model_name)  # See code.
        self.rec_char_dict_path = os.path.join(self.models_dir, dict_name)  # See code.
        self.vis_font_path = os.path.join(self.models_dir, font_name)  # See code.

        # ===================================================================
        # III.  (Core Feature Switches)
        # ===================================================================
        self.use_angle_cls = use_angle_cls  # See code.

        # ===================================================================
        # IV.  (Detection Hyperparameters)
        # ===================================================================
        self.det_limit_side_len = det_limit_side_len  # See code.

    def to_dict(self):
        """Convert OCR configuration to dictionary format."""
        return {
            'use_gpu': self.use_gpu,
            'det_model_dir': self.det_model_dir,
            'rec_model_dir': self.rec_model_dir,
            'cls_model_dir': self.cls_model_dir,
            'rec_char_dict_path': self.rec_char_dict_path,
            'vis_font_path': self.vis_font_path,
            'use_angle_cls': self.use_angle_cls,
            'det_limit_side_len': self.det_limit_side_len,
        }


def build_ocr_param_for_game_language(
    game_language: str | None,
    *,
    use_gpu: bool,
    det_limit_side_len: float,
) -> OnnxOcrParam:
    """Build OCR params; Thai clients use ``ppocrv5_th`` (Thai+English rec model)."""
    model_name = ocr_model_for_game_language(game_language)
    if model_name == TH_OCR_MODEL_NAME:
        return OnnxOcrParam(
            ocr_model_name=TH_OCR_MODEL_NAME,
            dict_name='ppocrv5_th_dict.txt',
            use_gpu=use_gpu,
            det_limit_side_len=det_limit_side_len,
        )
    return OnnxOcrParam(
        use_gpu=use_gpu,
        det_limit_side_len=det_limit_side_len,
    )


class OnnxOcrMatcher(OcrMatcher, ZipDownloader):
    """
    Use ONNX OCR model for faster speed
    """

    def __init__(self, ocr_param: OnnxOcrParam | None =  None):
        if ocr_param is None:
            ocr_param = OnnxOcrParam()
        OcrMatcher.__init__(self)
        param = CommonDownloaderParam(
            save_file_path=ocr_param.models_dir,
            save_file_name=f'{ocr_param.ocr_model_name}.zip',
            github_release_download_url=get_ocr_download_url_github(ocr_param.ocr_model_name),
            gitee_release_download_url=get_ocr_download_url_gitee(ocr_param.ocr_model_name),
            mirror_chan_download_url='',
            check_existed_list=get_final_file_list(ocr_param.ocr_model_name)
        )
        ZipDownloader.__init__(
            self,
            param=param,
        )
        self._ocr_param: OnnxOcrParam = ocr_param
        self._model = None
        self._init_lock = threading.Lock()
        self._loading: bool = False
        self.overlay_debug_bus = None

    @staticmethod
    def _rect_from_anchor(anchor_position) -> tuple[int, int, int, int] | None:
        """
        Convert OCR detector quadrilateral points to an axis-aligned rectangle.

        Some models return rotated polygons; using only point[0]/point[1]/point[3]
        can produce shifted overlay boxes. We normalize to min/max bounds.
        """
        if anchor_position is None:
            return None

        try:
            xs: list[int] = []
            ys: list[int] = []
            for point in anchor_position:
                if point is None or len(point) < 2:
                    continue
                xs.append(int(round(float(point[0]))))
                ys.append(int(round(float(point[1]))))

            if len(xs) == 0 or len(ys) == 0:
                return None

            x1 = min(xs)
            y1 = min(ys)
            x2 = max(xs)
            y2 = max(ys)
            return x1, y1, max(1, x2 - x1), max(1, y2 - y1)
        except Exception:
            return None

    def init_model(
            self,
            download_by_github: bool = True,
            download_by_gitee: bool = False,
            download_by_mirror_chan: bool = False,
            proxy_url: str | None = None,
            ghproxy_url: str | None = None,
            skip_if_existed: bool = True,
            progress_callback: Callable[[float, str], None] | None = None
            ) -> bool:
        with self._init_lock:
            log.info(*log_nt('Loading OCR model'))

            if self._model is not None:
                log.info(*log_nt('OCR model loaded'))
                return True

            if self._ocr_param.ocr_model_name == TH_OCR_MODEL_NAME:
                base = OnnxOcrMatcher(
                    OnnxOcrParam(
                        use_gpu=self._ocr_param.use_gpu,
                        det_limit_side_len=self._ocr_param.det_limit_side_len,
                    )
                )
                if not base.download(
                    download_by_github=download_by_github,
                    download_by_gitee=download_by_gitee,
                    download_by_mirror_chan=download_by_mirror_chan,
                    proxy_url=proxy_url,
                    ghproxy_url=ghproxy_url,
                    skip_if_existed=skip_if_existed,
                    progress_callback=progress_callback,
                ):
                    log.error(*log_nt('Failed to download base OCR model for Thai bundle'))
                    return False
                if not ensure_thai_ocr_model_files(
                    proxy_url=proxy_url,
                    progress_callback=progress_callback,
                ):
                    log.error(*log_nt('Failed to prepare Thai OCR model'))
                    return False
            else:
                done: bool = self.download(
                    download_by_github=download_by_github,
                    download_by_gitee=download_by_gitee,
                    download_by_mirror_chan=download_by_mirror_chan,
                    proxy_url=proxy_url,
                    ghproxy_url=ghproxy_url,
                    skip_if_existed=skip_if_existed,
                    progress_callback=progress_callback
                )
                if not done:
                    log.error(*log_nt('Failed to download OCR model'))
                    return False

            # See code.
            from onnxocr.onnx_paddleocr import ONNXPaddleOcr

            try:
                args = self._ocr_param.to_dict()
                self._model = ONNXPaddleOcr(**args)
                log.info(*log_nt('OCR model loaded'))
                return True
            except Exception:
                log.error(*log_nt('OCR model loading error'), exc_info=True)
                return False

    def update_use_gpu(self, use_gpu: bool) -> None:
        """
        GPU

        Args:
            use_gpu: GPU
        """
        if self._ocr_param.use_gpu == use_gpu:
            return

        self._ocr_param.use_gpu = use_gpu
        del self._model
        self._model = None

    def is_use_gpu(self) -> bool:
        return self._ocr_param.use_gpu

    def run_ocr_single_line(self, image: MatLike, threshold: float = 0, strict_one_line: bool = True) -> str:
        """
        :param image: 
        :param threshold: 
        :param strict_one_line: True False
        :return:
        """
        if strict_one_line:
            return self._run_ocr_without_det(image, threshold)
        else:
            ocr_map: dict = self.run_ocr(image, threshold)
            tmp = ocr_utils.merge_ocr_result_to_single_line(ocr_map, join_space=False)
            return tmp

    def run_ocr(self, image: MatLike, threshold: float | None = 0,
                merge_line_distance: float = -1) -> dict[str, MatchResultList]:
        """
        OCR 
        :param image: 
        :param threshold: 
        :param merge_line_distance:  -1  
        :return: {key_word: []}
        """
        if image is None:
            log.warning(*log_nt('OCR input image is None'))
            return {}
        if self._model is None and not self.init_model():
            return {}
        start_time = time.time()
        result_map: dict = {}
        scan_result_list: list = self._model.ocr(
            image,
            det=True,
            rec=True,
            cls=self._ocr_param.use_angle_cls
        )
        if len(scan_result_list) == 0:
            return result_map

        scan_result = scan_result_list[0]
        for anchor in scan_result:
            anchor_position = anchor[0]
            anchor_text = anchor[1][0]
            anchor_score = anchor[1][1]
            if anchor_score < threshold:
                continue
            rect = self._rect_from_anchor(anchor_position)
            if rect is None:
                continue
            if anchor_text not in result_map:
                result_map[anchor_text] = MatchResultList(only_best=False)
            result_map[anchor_text].append(
                MatchResult(
                    anchor_score,
                    rect[0],
                    rect[1],
                    rect[2],
                    rect[3],
                    data=anchor_text,
                )
            )

        if merge_line_distance != -1:
            result_map = ocr_utils.merge_ocr_result_to_multiple_line(result_map, join_space=True,
                                                                     merge_line_distance=merge_line_distance)

        elapsed_ms = (time.time() - start_time) * 1000.0
        self._emit_overlay_vision(result_map)
        self._emit_overlay_perf_and_timeline(elapsed_ms, len(result_map))

        if result_map:
            _log_ocr_debug(', '.join(result_map.keys()), time.time() - start_time)
        return result_map

    def _run_ocr_without_det(self, image: MatLike, threshold: float = 0) -> str:
        """
        Do not use detection model to analyze text distribution in the image
        The input image is assumed to contain only text information by default
        :param image: Image
        :param threshold: Matching threshold
        :return: [[("text", "score"),]] Since spaces are disabled, you can directly take the first element
        """
        if self._model is None and not self.init_model():
            return ""
        start_time = time.time()
        scan_result: list = self._model.ocr(
            image,
            det=False,
            rec=True,
            cls=self._ocr_param.use_angle_cls
        )
        img_result = scan_result[0]  # See code.
        if len(img_result) > 1:
            log.debug(*log_nt('Disabled OCR model returned multiple recognition results'))  # See code.

        if img_result[0][1] < threshold:
            log.debug(*log_nt('OCR model recognition confidence below threshold'))
            return ""
        _log_ocr_debug(img_result[0][0], time.time() - start_time)
        return img_result[0][0]

    def match_words(
            self,
            image: MatLike, words: list[str],
            threshold: float = 0,
            same_word: bool = False,
            ignore_case: bool = True,
            lcs_percent: float = -1,
            merge_line_distance: float = -1,
    ) -> dict[str, MatchResultList]:
        """
        :param image: 
        :param words: 
        :param threshold: 
        :param same_word: 
        :param ignore_case: 
        :param lcs_percent:  -1 same_word=True
        :param merge_line_distance:  -1
        :return: {key_word: []}
        """
        all_match_result: dict = self.run_ocr(image, threshold, merge_line_distance=merge_line_distance)
        match_key = set()
        for k in all_match_result.keys():
            for w in words:
                ocr_result: str = k
                ocr_target = gt(w, 'ocr')
                if ignore_case:
                    ocr_result = ocr_result.lower()
                    ocr_target = ocr_target.lower()

                if same_word:
                    if ocr_result == ocr_target:
                        match_key.add(k)
                else:
                    if lcs_percent == -1:
                        if ocr_result.find(ocr_target) != -1:
                            match_key.add(k)
                    else:
                        if str_utils.find_by_lcs(ocr_target, ocr_result, percent=lcs_percent):
                            match_key.add(k)

        return {key: all_match_result[key] for key in match_key if key in all_match_result}

    def ocr(
            self,
            image: MatLike,
            threshold: float = 0,
            merge_line_distance: float = -1,
    ) -> list[OcrMatchResult]:
        """
        OCR 

        Args:
            image: 
            threshold: 
            merge_line_distance:  -1  

        Returns:
            ocr_result_list:
        """
        start_time = time.time()
        ocr_result_list: list[OcrMatchResult] = []

        scan_result_list: list = self._model.ocr(image, cls=False)
        if len(scan_result_list) == 0:
            if log.isEnabledFor(DEBUG):
                log.debug(*log_pt('OCR result [] took %.2f seconds', time.time() - start_time))
            return ocr_result_list

        scan_result = scan_result_list[0]  # See code.
        for anchor in scan_result:
            anchor_position = anchor[0]
            anchor_text = anchor[1][0]
            anchor_score = anchor[1][1]
            if anchor_score < threshold:
                continue
            rect = self._rect_from_anchor(anchor_position)
            if rect is None:
                continue

            result = OcrMatchResult(
                anchor_score,
                rect[0],
                rect[1],
                rect[2],
                rect[3],
                data=anchor_text)
            ocr_result_list.append(result)

        if merge_line_distance != -1:
            pass  # TODO

        elapsed_ms = (time.time() - start_time) * 1000.0
        self._emit_overlay_vision_from_ocr_results(ocr_result_list)
        self._emit_overlay_perf_and_timeline(elapsed_ms, len(ocr_result_list))

        if ocr_result_list:
            _log_ocr_debug(
                ', '.join(i.data for i in ocr_result_list),
                time.time() - start_time,
            )

        return ocr_result_list

    def _emit_overlay_vision(
        self,
        result_map: dict[str, MatchResultList],
    ) -> None:
        bus = getattr(self, "overlay_debug_bus", None)
        if bus is None or not result_map:
            return

        try:
            from one_dragon.base.operation.overlay_debug_bus import VisionDrawItem
        except Exception:
            return

        ox, oy = bus.crop_offset
        pushed = 0
        max_items = 60
        for text, match_list in result_map.items():
            if match_list is None:
                continue
            for match in match_list.arr:
                if pushed >= max_items:
                    return
                label = str(text or "").strip()
                if len(label) > 32:
                    label = label[:29] + "..."
                bus.add_vision(
                    VisionDrawItem(
                        source="ocr",
                        label=label,
                        x1=match.x + ox,
                        y1=match.y + oy,
                        x2=match.x + match.w + ox,
                        y2=match.y + match.h + oy,
                        score=match.confidence,
                        color="#ff6ac1",
                        ttl_seconds=1.4,
                    )
                )
                pushed += 1

    def _emit_overlay_vision_from_ocr_results(
        self,
        ocr_results: list[OcrMatchResult],
    ) -> None:
        bus = getattr(self, "overlay_debug_bus", None)
        if bus is None or not ocr_results:
            return

        try:
            from one_dragon.base.operation.overlay_debug_bus import VisionDrawItem
        except Exception:
            return

        offset_x, offset_y = bus.crop_offset
        for i, result in enumerate(ocr_results[:60]):
            label = str(result.data or "").strip()
            if len(label) > 32:
                label = label[:29] + "..."
            bus.add_vision(
                VisionDrawItem(
                    source="ocr",
                    label=label,
                    x1=result.x + offset_x,
                    y1=result.y + offset_y,
                    x2=result.x + result.w + offset_x,
                    y2=result.y + result.h + offset_y,
                    score=result.confidence,
                    color="#ff6ac1",
                    ttl_seconds=1.4,
                )
            )

    def _emit_overlay_perf_and_timeline(self, elapsed_ms: float, item_count: int) -> None:
        bus = getattr(self, "overlay_debug_bus", None)
        if bus is None:
            return
        try:
            from one_dragon.base.operation.overlay_debug_bus import (
                PerfMetricSample,
                TimelineItem,
            )
        except Exception:
            return
        bus.add_performance(
            PerfMetricSample(
                metric="ocr_ms",
                value=float(elapsed_ms),
                unit="ms",
                ttl_seconds=20.0,
                meta={"text_items": item_count},
            )
        )
        bus.add_timeline(
            TimelineItem(
                category="vision",
                title="ocr",
                detail=f"{item_count} items / {elapsed_ms:.1f}ms",
                level="DEBUG",
                ttl_seconds=15.0,
            )
        )


def __debug():
    ocr = OnnxOcrMatcher()
    ocr.init_model(
        download_by_github=False,
        download_by_gitee=True)

    from one_dragon.utils import debug_utils
    img = debug_utils.get_debug_image('1')
    print(ocr.run_ocr(img))


if __name__ == '__main__':
    __debug()
