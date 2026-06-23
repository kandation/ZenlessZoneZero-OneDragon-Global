from functools import lru_cache

import cv2
import numpy as np
from cv2.typing import MatLike
from scipy import signal


@lru_cache
def generate_polar_remap_maps(
        d: int,
        angle_resolution: int = 360,
):
    """
    生成坐标映射表，用于将圆形区域“展开”成一个矩形（极坐标视图）。

    工作原理:
    想象一下将一个圆形的纸片从中心沿着一条半径剪开，然后将其完全展开成一个矩形。
    这个函数就是为这个过程生成所需的“操作指南”。
    它会创建两个映射表（mx, my），`cv2.remap` 函数会依据这两个表，将原始圆形图像上的像素点一一对应到新的矩形图像上。

    在新生成的矩形图像中：
    - 横轴 (x) 代表角度 (0° 到 360°)。
    - 纵轴 (y) 代表半径 (从圆心到边缘)。

    坐标系约定:
    - 0度角位于正右方。
    - 角度沿逆时针方向增加。

    Args:
        d: 原始正方形图像的边长。
        angle_resolution: 角度映射到横坐标的长度

    Returns:
        mx, my: 用于 cv2.remap 的x, y坐标映射表。
    """
    # 。
    # i () , j () 。
    i, j = np.meshgrid(np.arange(d), np.arange(angle_resolution), indexing='ij')

    # (i, j)  (radius, angle)。
    # 0  d/2。
    radius = i / 2
    # j  0  angle_resolution ，angles  0  2*pi (360)
    angles = 2 * np.pi * j / angle_resolution

    # ---  ---
    # (radius, angle)  (mx, my)。
    # 。
    # mx = centerX + r * cos(theta)
    # my = centerY - r * sin(theta)  (：y，)
    center = d / 2
    mx = (center + radius * np.cos(angles)).astype(np.float32)
    my = (center - radius * np.sin(angles)).astype(np.float32)

    return mx, my


def create_angular_histogram_from_peaks(
    gradient_signal: np.ndarray,
    angular_resolution: int,
) -> np.ndarray:
    """
    从一个梯度信号中查找峰值，并将其投影到一维角度直方图上。

    这个函数的核心作用是，将一个（可能来自二维图像的）分散的峰值信号，
    通过类似“投票”的方式，统计并转换成一个一维的角度“置信度”数组。

    工作流程:
    1.  **查找峰值 (find_peaks)**: 在输入的一维梯度信号 `gradient_signal` 上找到
        所有符合 `peak_params` 条件的峰值点，并获取它们的索引。
    2.  **角度投影 (modulo %)**: 将每个峰值点的索引，通过对总角度分辨率
        `angular_resolution` 取模，计算出它对应的“角度”位置。
        如果原始信号来自一个被压平的2D图像，这一步等同于获取其原始的列号。
    3.  **统计票数 (bincount)**: `np.bincount` 负责统计每个“角度”位置上总共出现了
        多少个峰值点，最终生成一个代表“角度置信度”的一维直方图。

    Args:
        gradient_signal (np.ndarray): 输入的一维梯度信号 (通常是`gradient.ravel()`)。
        angular_resolution (int): 角度的总分辨率，即代表360度的像素总数。

    Returns:
        np.ndarray: 一个一维数组，其索引代表角度，值代表该角度上检测到的峰值数量。
    """
    # 1.
    # `signal.find_peaks` ，
    peak_indices = signal.find_peaks(
        gradient_signal,
        height=35,  # ，
        wlen=angular_resolution,  # See code.
    )[0]

    # 2.
    angular_positions = peak_indices % angular_resolution

    # 3. bincount“-”
    # minlength，
    histogram = np.bincount(angular_positions, minlength=angular_resolution)

    return histogram


def peak_confidence(arr: np.ndarray) -> float:
    """
    评估最高峰的置信度，用于判断角度检测的可靠性
    通过比较最高峰和第二高峰的差异来评估检测结果的可信度

    Args:
        arr (np.ndarray): 一维数组，通常是角度响应强度数组

    Returns:
        float: 置信度值，范围0-1，越接近1表示检测越可靠
    """
    length = len(arr)  # See code.

    # 3，（）
    # See code.
    extended_arr = np.concatenate((arr, arr, arr))
    peak_indices, properties = signal.find_peaks(
        extended_arr,
        height=0,
        prominence=5,
    )

    # ，
    # [  |  |  ]
    mask = (peak_indices >= length) & (peak_indices < 2 * length)
    valid_heights = properties['peak_heights'][mask]

    # 2，
    if valid_heights.size < 2:
        # 1，，1
        # 0，0 ()
        return 1.0 if valid_heights.size == 1 else 0.0

    # np.partition k
    partitioned = np.partition(valid_heights, -2)
    highest: float = float(partitioned[-1])
    second: float = float(partitioned[-2])

    # See code.
    if highest == 0:
        return 0.0

    # ：( - ) /
    # ，
    confidence = (highest - second) / highest
    return confidence


def convolve(arr: np.ndarray, kernel: int = 3) -> np.ndarray:
    """
    使用 SciPy 高效实现带三角核的周期性卷积，用于平滑数组。

    Args:
        arr (np.ndarray): 输入的一维数组。
        kernel (int): 决定三角核宽度和锐度的参数。核的总宽度为 2*kernel - 1。

    Returns:
        np.ndarray: 卷积后的平滑数组。
    """
    # 1.  (Triangular Kernel)
    # -kernel+1  kernel-1， 2*kernel - 1
    kernel_range = np.arange(-kernel + 1, kernel)

    # (kernel - abs(i)) / kernel 。
    triangle_kernel = (kernel - np.abs(kernel_range)) / float(kernel)

    # 2.  SciPy  convolve
    # mode='same' 。
    # method='fft' ，。
    return signal.convolve(arr, triangle_kernel, mode='same', method='fft')


def normalize_angle(angle: float) -> float:
    """将角度标准化到[0, 360)范围"""
    while angle >= 360:
        angle -= 360
    while angle < 0:
        angle += 360
    return angle

def calculate(
        view_mask: MatLike,
        scale: int = 1,
        angle_resolution: int = 360,
        radius_range: tuple[float, float] = (0.1, 0.6),
        view_angle: int = 90,
        debug_steps: bool = False,
) -> tuple[float, dict]:
    """
    计算小地图上角色的朝向角度，使用标准极坐标系：正右方为0度，逆时针方向增加
    需要小地图上有一个扇形的视野区域，返回的是右边界的角度

    算法原理：
    1. 小地图中心有一个扇形视野区域，表示角色的朝向
    2. 通过图像处理提取这个扇形的边界
    3. 将圆形坐标转换为矩形坐标，便于处理
    4. 使用梯度检测找到扇形的左右边界
    5. 通过卷积和峰值检测确定最终角度

    Args:
        view_mask: 小地图图像，处理为视野遮罩的mask，应为正方形
        scale: 图像的缩放因子，放大可用于提高检测精度
        angle_resolution: 角度分辨率，中心圆形展开时的宽度，值越小计算越快，误差大
        radius_range: 计算采用的半径范围，避免中心点和边缘的干扰
        view_angle: 视野角度 即扇形的角度 通常是90度
        debug_steps: 是否保存调试步骤结果

    Returns:
        tuple: (角度, 步骤结果字典)
            - 角度: float, 角色朝向角度（度），标准极坐标系：0度为正右方向，逆时针增加
            - 步骤结果字典: dict, 包含每个处理步骤的中间结果
                - 'original': 原始小地图图像
                - 'yuv_v_channel': YUV色彩空间的V通道
                - 'inverted': 反转亮度后的图像
                - 'polar_transform': 极坐标变换后的图像
                - 'gradient': 梯度检测结果
                - 'left_boundary': 左边界检测结果
                - 'right_boundary': 右边界检测结果
                - 'convolution_results': 卷积匹配结果
                - 'final_result': 最终响应结果
                - 'confidence': 检测置信度
                - 'view_angle': 检测到的角度
                - 'max_index': 最大响应位置索引
    """
    d = view_mask.shape[0]  # See code.

    # ：，
    # See code.
    m1, m2 = generate_polar_remap_maps(d, angle_resolution=angle_resolution)

    # remap
    # ：， remap.shape=(d, angle_resolution)
    remap = cv2.remap(view_mask, m1, m2, cv2.INTER_LINEAR)
    # ，
    remap = remap[int(d * radius_range[0]):int(d * radius_range[1])].astype(np.float32)
    # scale，
    remap = cv2.resize(remap, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)

    # ：，
    # Scharrx（）
    gradient = cv2.Scharr(remap, cv2.CV_32F, 1, 0)

    # ：，
    # （）（）
    # ravel() 2D1D 123
    l_hist = create_angular_histogram_from_peaks(
        gradient_signal=gradient.ravel(),
        angular_resolution=angle_resolution * scale
    )
    # ：gradient，
    r_hist = create_angular_histogram_from_peaks(
        gradient_signal=-gradient.ravel(),
        angular_resolution=angle_resolution * scale
    )

    # ：，
    # See code.
    l, r = np.maximum(l_hist - r_hist, 0), np.maximum(r_hist - l_hist, 0)

    # ：，
    # 1.  r
    kernel_width = 2 * scale
    triangle_ker_size = 3 * kernel_width
    r_convolved = convolve(r, triangle_ker_size)

    # 3. ，
    conv0 = []
    view_angle_width = int(angle_resolution * view_angle * scale / 360)
    for offset in range(-kernel_width + 1, kernel_width):
        # np.roll
        blurred_r_template = np.roll(r_convolved, shift=-view_angle_width + offset)
        # * ，
        conv0.append(l * blurred_r_template)

    # ：
    # 1，
    conv0 = np.maximum(conv0, 1)
    # ，
    maximum = np.max(conv0, axis=0)
    # See code.
    rotation_confidence = round(peak_confidence(maximum), 3)

    if rotation_confidence > 0:
        result = maximum
    else:
        # See code.
        average = np.mean(conv0, axis=0)  # See code.
        minimum = np.min(conv0, axis=0)   # See code.

        # 、，
        # ，
        result = convolve(maximum * average * minimum, 2 * scale)
        rotation_confidence = round(peak_confidence(maximum), 3)

    # ：
    if rotation_confidence <= 0:
        # See code.
        max_index = None
        degree = None
    else:
        # （）
        max_index = int(np.argmax(result))
        # ：[0,360)
        # See code.
        degree = (max_index * 360.0 / (angle_resolution * scale)) + (view_angle / 2.0)
        # [0, 360)
        degree = normalize_angle(degree)

    # See code.
    if debug_steps:
        steps = {
            'original': view_mask,
            'polar_transform': remap,
            'gradient': gradient,
            'left_boundary': l,
            'right_boundary': r,
            'convolution_results': np.array(conv0),
            'final_result': result,
            'confidence': rotation_confidence,
            'max_index': max_index,
            'view_angle': degree
        }
    else:
        steps = None

    return degree, steps


def calculate_sector_angle(
        view_mask: MatLike,
        scale: int = 1,
        angle_resolution: int = 360,
        radius_range: tuple[float, float] = (0.1, 0.6),
        debug_steps: bool = False,
) -> tuple[float, dict]:
    """
    自动计算小地图上扇形视野的角度，使用与calculate相同的算法

    这个方法不需要预设视野角度，而是通过分析梯度边界来自动检测扇形的实际角度。
    适用于未知视野角度的游戏或需要动态检测扇形大小的场景。

    算法原理：
    1. 使用与calculate相同的图像预处理和极坐标变换
    2. 通过梯度检测找到扇形的左右边界
    3. 分别找到左右边界的最强响应位置
    4. 计算两个边界之间的角度差作为扇形角度
    5. 处理跨越0°/360°的特殊情况

    Args:
        view_mask: 小地图图像，应为正方形
        scale: 图像的缩放因子，放大可用于提高检测精度
        angle_resolution: 角度分辨率，中心圆形展开时的宽度，值越小计算越快，误差大
        radius_range: 计算采用的半径范围，避免中心点和边缘的干扰
        debug_steps: 是否保存调试步骤结果

    Returns:
        tuple: (扇形角度, 步骤结果字典)
            - 扇形角度: float, 检测到的扇形角度（度）
            - 步骤结果字典: dict, 包含每个处理步骤的中间结果
                - 'original': 原始小地图图像
                - 'yuv_v_channel': YUV色彩空间的V通道
                - 'inverted': 反转亮度后的图像
                - 'polar_transform': 极坐标变换后的图像
                - 'gradient': 梯度检测结果
                - 'left_boundary': 左边界检测结果
                - 'right_boundary': 右边界检测结果
                - 'left_boundary_smoothed': 平滑后的左边界
                - 'right_boundary_smoothed': 平滑后的右边界
                - 'left_angle': 左边界角度
                - 'right_angle': 右边界角度
                - 'sector_angle': 扇形角度
                - 'confidence': 检测置信度
                - 'left_max_index': 左边界最大响应索引
                - 'right_max_index': 右边界最大响应索引
    """
    d = view_mask.shape[0]  # See code.

    # ：，（calculate）
    # See code.
    m1, m2 = generate_polar_remap_maps(d, angle_resolution=angle_resolution)

    # remap
    # ：， remap.shape=(d, angle_resolution)
    remap = cv2.remap(view_mask, m1, m2, cv2.INTER_LINEAR)
    # ，
    remap = remap[int(d * radius_range[0]):int(d * radius_range[1])].astype(np.float32)
    # scale，
    remap = cv2.resize(remap, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)

    # ：，（calculate）
    # Scharrx（）
    gradient = cv2.Scharr(remap, cv2.CV_32F, 1, 0)

    # ：，（calculate）
    # （）（）
    # ravel() 2D1D 123
    l_hist = create_angular_histogram_from_peaks(
        gradient_signal=gradient.ravel(),
        angular_resolution=angle_resolution * scale
    )
    # ：gradient，
    r_hist = create_angular_histogram_from_peaks(
        gradient_signal=-gradient.ravel(),
        angular_resolution=angle_resolution * scale
    )

    # ：，
    # See code.
    l, r = np.maximum(l_hist - r_hist, 0), np.maximum(r_hist - l_hist, 0)

    # ：
    # ，
    kernel_width = 2 * scale
    triangle_ker_size = 3 * kernel_width

    l_smoothed = convolve(l, triangle_ker_size)
    r_smoothed = convolve(r, triangle_ker_size)

    # ：
    # See code.
    left_max_index = int(np.argmax(l_smoothed))
    left_angle = (left_max_index * 360.0 / (angle_resolution * scale))

    # See code.
    right_max_index = int(np.argmax(r_smoothed))
    right_angle = (right_max_index * 360.0 / (angle_resolution * scale))

    # ：，0°/360°
    left_angle = normalize_angle(left_angle)
    right_angle = normalize_angle(right_angle)

    # ，0°
    if abs(left_angle - right_angle) <= 180:
        # ，0°
        sector_angle = abs(left_angle - right_angle)
    else:
        # 0°
        sector_angle = 360 - abs(left_angle - right_angle)

    # ：
    # See code.
    left_confidence = peak_confidence(l_smoothed)
    right_confidence = peak_confidence(r_smoothed)
    overall_confidence = round((left_confidence + right_confidence) / 2, 3)

    # See code.
    if debug_steps:
        steps = {
            'original': view_mask,
            'polar_transform': remap,
            'gradient': gradient,
            'left_boundary': l,
            'right_boundary': r,
            'left_boundary_smoothed': l_smoothed,
            'right_boundary_smoothed': r_smoothed,
            'left_angle': left_angle,
            'right_angle': right_angle,
            'sector_angle': sector_angle,
            'confidence': overall_confidence,
            'left_max_index': left_max_index,
            'right_max_index': right_max_index,
        }
    else:
        steps = None

    return sector_angle, steps
