from __future__ import annotations

import os
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from enum import Enum
from typing import TYPE_CHECKING

import librosa
import numpy as np
from cv2.typing import MatLike
from scipy.signal import butter, correlate, filtfilt
from sklearn.preprocessing import scale

from one_dragon.base.conditional_operation.state_recorder import StateRecord
from one_dragon.utils import cal_utils, os_utils, thread_utils, yolo_config_utils
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from zzz_od.context.zzz_context import ZContext
from zzz_od.yolo.flash_classifier import FlashClassifier

if TYPE_CHECKING:
    from zzz_od.auto_battle.auto_battle_operator import AutoBattleOperator


# ，
_dodge_check_executor = ThreadPoolExecutor(thread_name_prefix='od_dodge_check', max_workers=16)


class AudioRecorder:
    """
    Audio recording class, used to record and process audio data.
    """

    def __init__(self):
        self.running: bool = False  # See code.
        self._run_lock = threading.Lock()  # See code.

        self._sample_rate = 32000  # See code.
        self._used_channel = 2  # See code.
        self._sample_len = 0.01  # （）
        self._chunk_size = int(self._sample_rate * self._sample_len)  # See code.

        self.trigger_threshold = 0.1  # See code.

        self._filter_degree = 4  # bathworth,
        self._cut_off = 1000  # Hz,,,

        # Butterworth
        self.filter_b, self.filter_a = butter(
            self._filter_degree,
            self._cut_off,
            btype='highpass',
            output='ba',
            fs=self._sample_rate
        )

        self.latest_audio = np.empty(shape=(0,), dtype=np.float64)  # See code.
        self._update_audio_lock = threading.Lock()

    def start_running_async(self) -> None:
        """
        Asynchronously start audio recording.
        """
        with self._run_lock:
            if self.running:
                return

            self.running = True

        self.latest_audio = np.zeros(int(self._sample_rate // 2))  # ，0.5
        future = _dodge_check_executor.submit(self._record_loop)
        future.add_done_callback(thread_utils.handle_future_result)

    def _record_loop(self) -> None:
        """
        Audio recording loop, continuously record audio data.
        """
        # QT
        import soundcard as sc
        from soundcard.mediafoundation import SoundcardRuntimeWarning
        import warnings
        warnings.filterwarnings('ignore', category=SoundcardRuntimeWarning)

        _mic = sc.get_microphone(id=str(sc.default_speaker().name), include_loopback=True)
        _recorder = _mic.recorder(samplerate=self._sample_rate, channels=self._used_channel)

        with _recorder as audio_recorder:
            while self.running:
                stream_data = audio_recorder.record(numframes=self._chunk_size)
                if self._used_channel > 1:
                    stream_data = librosa.to_mono(stream_data.T)
                else:
                    stream_data = stream_data.T

                with self._update_audio_lock:
                    # latest_audio
                    self.latest_audio[:-len(stream_data)] = self.latest_audio[len(stream_data):]
                    self.latest_audio[-len(stream_data):] = stream_data

    def stop_running(self) -> None:
        """
        Stop audio recording.
        """
        self.running = False

    def clear_audio(self) -> None:
        """
        Clear current audio recording
        """
        with self._update_audio_lock:
            self.latest_audio = np.zeros(int(self._sample_rate // 2))


class YoloStateEventEnum(Enum):
    """
    YOLO state event enum class, defining different dodge recognition events.
    """
    DODGE_YELLOW = '闪避识别-黄光'
    DODGE_RED = '闪避识别-红光'
    DODGE_AUDIO = '闪避识别-声音'


class AutoBattleDodgeContext:
    """
    Battle dodge context class, used to manage and process dodge recognition related logic.
    """

    def __init__(self, ctx: ZContext):
        self.ctx: ZContext = ctx  # See code.

        self._flash_model: FlashClassifier | None = None  # See code.
        self._audio_recorder: AudioRecorder = AudioRecorder()  # See code.
        self._audio_template: np.ndarray | None = None  # See code.

        # ，
        self._check_dodge_flash_lock = threading.Lock()
        self._check_audio_lock = threading.Lock()

        # See code.
        self._check_dodge_interval: float | list[float] = 0
        self._check_audio_interval: float = 0.02

        # See code.
        self._last_check_dodge_time: float = 0
        self._last_check_audio_time: float = 0

        # See code.
        self._audio_event_interval: float = 0.1
        self._last_audio_event_time: float = 0

    def init_auto_op(
            self,
            auto_op: AutoBattleOperator,
    ) -> None:
        """
        Action when loading the auto-battle operator
        """
        self._check_dodge_interval = auto_op.check_dodge_interval
        self._check_audio_interval = 0.02

        use_gpu = self.ctx.model_config.flash_classifier_gpu
        if self._flash_model is None or self._flash_model.gpu != use_gpu:
            self._flash_model = FlashClassifier(
                model_name=self.ctx.model_config.flash_classifier,
                backup_model_name=self.ctx.model_config.flash_classifier_backup,
                model_parent_dir_path=yolo_config_utils.get_model_category_dir('flash_classifier'),
                gh_proxy=self.ctx.env_config.is_gh_proxy,
                gh_proxy_url=self.ctx.env_config.gh_proxy_url if self.ctx.env_config.is_gh_proxy else None,
                personal_proxy=self.ctx.env_config.personal_proxy if self.ctx.env_config.is_personal_proxy else None,
                gpu=use_gpu
            )

    def init_battle_dodge_context(
            self,
    ) -> None:
        """
        Initialize the context, call before running.
        """
        # See code.
        self._last_check_dodge_time = 0
        self._last_check_audio_time = 0

        # See code.
        _dodge_check_executor.submit(self.init_audio_template)

    def init_audio_template(self) -> None:
        """
        Load audio template.
        """
        if self._audio_template is not None:
            return
        log.info(*log_nt('Loading sound template'))
        self._audio_template, _ = librosa.load(os.path.join(
            os_utils.get_path_under_work_dir('assets', 'template', 'dodge_audio'),
            'template_1.wav'
        ), sr=32000)

        self._audio_template = self._get_filter_wave(self._audio_template)  # See code.

        log.info(*log_nt('Sound template loaded'))

    def check_dodge_flash(self, screen: MatLike, screenshot_time: float, audio_future: Future[bool] | None = None) -> bool:
        """
        Check if there is a flash on screen.
:param screen: Screenshot image.
:param screenshot_time: Screenshot timestamp.
:param audio_future: Future object for audio recognition result.
:return: Whether to dodge (flash or sound detected).
        """
        if not self._check_dodge_flash_lock.acquire(blocking=False):
            return False

        try:
            if screenshot_time - self._last_check_dodge_time < cal_utils.random_in_range(self._check_dodge_interval):
                # See code.
                return False

            self._last_check_dodge_time = screenshot_time

            result = self._flash_model.run(screen)
            state_name: str | None = None
            if result.class_idx == 1:
                state_name = YoloStateEventEnum.DODGE_RED.value
            elif result.class_idx == 2:
                state_name = YoloStateEventEnum.DODGE_YELLOW.value
            elif audio_future is not None:
                audio_result = audio_future.result()
                if audio_result:
                    state_name = YoloStateEventEnum.DODGE_AUDIO.value

            should_dodge = state_name is not None
            if should_dodge:
                self.ctx.auto_battle_context.state_record_service.update_state(StateRecord(state_name, screenshot_time))

            return should_dodge
        except Exception:
            log.error(*log_nt('Recognize screen flash failed'), exc_info=True)
            return False
        finally:
            self._check_dodge_flash_lock.release()

    def check_dodge_audio(self, screenshot_time: float) -> bool:
        """
        Check if the audio contains a dodge prompt.
:param screenshot_time: Screenshot timestamp.
:return: Whether an audio prompt is detected.
        """
        if not self._check_audio_lock.acquire(blocking=False):
            return False

        try:
            if screenshot_time - self._last_check_audio_time < cal_utils.random_in_range(self._check_audio_interval):
                # See code.
                return False
            if self._audio_template is None:
                return False
            self._last_check_audio_time = screenshot_time

            if self._audio_recorder.latest_audio.size == 0:
                return False

            corr = self.get_max_corr(self._audio_template, self._audio_recorder.latest_audio)
            # log.debug(' %.2f' % corr)

            # See code.
            if corr > self._audio_recorder.trigger_threshold:
                self._last_audio_event_time = screenshot_time
                self._audio_recorder.clear_audio()
                return True

            return False
        except Exception:
            log.error(*log_nt('Recognize screen flash failed'), exc_info=True)
            return False
        finally:
            self._check_audio_lock.release()

    def get_max_corr(self, x: np.ndarray, y: np.ndarray):
        """
        Compute the maximum correlation between two audio signals.
        :param x: Audio signal x
        :param y: Audio signal y
        :return: Maximum correlation coefficient
        """
        y = self._get_filter_wave(y)  # See code.

        # See code.
        wx = scale(x, with_mean=False)
        wy = scale(y, with_mean=False)

        # NCC
        if wx.shape[0] > wy.shape[0]:
            correlation = correlate(wx, wy, mode='same', method='fft') / wx.shape[0]
        else:
            correlation = correlate(wy, wx, mode='same', method='fft') / wy.shape[0]

        max_corr = np.max(correlation)

        return max_corr

    def _get_filter_wave(self, x: np.ndarray):
        """
        Audio filtering.
        :param x: Audio signal x
        :return: Filtered waveform
        """
        wx = filtfilt(self._audio_recorder.filter_b,
                      self._audio_recorder.filter_a,
                      x)
        return wx

    def start_context_async(self) -> None:
        """
        Start the context, start audio recording.
        """
        self._audio_recorder.start_running_async()

    def stop_context(self) -> None:
        """
        Stop the context, stop audio recording.
        """
        self._audio_recorder.stop_running()

    def after_app_shutdown(self) -> None:
        """
        Operations after app shutdown: close all possible resource operations
        """
        _dodge_check_executor.shutdown(wait=False, cancel_futures=True)
