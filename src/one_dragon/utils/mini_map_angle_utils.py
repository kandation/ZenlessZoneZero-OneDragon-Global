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
    Generate coordinate mapping tables to "unfold" a circular area into a rectangle (polar view).

    How it works:
    Imagine cutting a circular piece of paper from the center along a radius and then completely unfolding it into a rectangle.
    This function generates the necessary "operation guide" for this process.
    It creates two mapping tables (mx, my), which `cv2.remap` uses to map pixels from the original circular image to the new rectangular image one-to-one.

    In the new rectangular image:
    - The horizontal axis (x) represents the angle (0° to 360°).
    - The vertical axis (y) represents the radius (from center to edge).

    Coordinate system convention:
    - The 0° angle is at the rightmost direction.
    - Angles increase counterclockwise.

    Args:
        d: Side length of the original square image.
        angle_resolution: Length along the horizontal axis to which the angle is mapped.

    Returns:
        mx, my: x, y coordinate mapping tables for cv2.remap.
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
    Find peaks from a gradient signal and project them onto a one-dimensional angular histogram.

    The core function of this method is to take a scattered peak signal (possibly from a 2D image) and,
    through a "voting" mechanism, count and convert it into a one-dimensional angle "confidence" array.

    Workflow:
    1.  **find_peaks**: Find all peak points in the input 1D gradient signal `gradient_signal` that meet the `peak_params` conditions, and obtain their indices.
    2.  **Angle projection (modulo %)**: For each peak index, compute its corresponding "angle" position by taking the modulo with the total angular resolution `angular_resolution`.
        If the original signal comes from a flattened 2D image, this step effectively obtains its original column number.
    3.  **Vote counting (bincount)**: `np.bincount` counts the total number of peak points at each "angle" position, ultimately generating a one-dimensional histogram representing "angle confidence".

    Args:
        gradient_signal (np.ndarray): Input 1D gradient signal (usually `gradient.ravel()`).
        angular_resolution (int): Total angular resolution, i.e., the total number of pixels representing 360 degrees.

    Returns:
        np.ndarray: A one-dimensional array whose index represents the angle and whose value represents the number of peaks detected at that angle.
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
    Evaluate the confidence of the highest peak to judge the reliability of angle detection.
    The reliability is assessed by comparing the difference between the highest peak and the second highest peak.

    Args:
        arr (np.ndarray): One-dimensional array, typically the angle response intensity array.

    Returns:
        float: Confidence value, range 0-1. Closer to 1 indicates more reliable detection.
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
    Efficiently implement periodic convolution with a triangular kernel using SciPy to smooth an array.

    Args:
        arr (np.ndarray): Input one-dimensional array.
        kernel (int): Parameter determining the width and sharpness of the triangular kernel. Total kernel width is 2*kernel - 1.

    Returns:
        np.ndarray: Smoothed array after convolution.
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
    """[0, 360)"""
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
    Calculate the character's facing angle on the minimap using the standard polar coordinate system: 0° is to the right, increasing counterclockwise.
    Requires a fan-shaped field-of-view region on the minimap. Returns the angle of the right boundary.

    Algorithm principle:
    1. There is a fan-shaped field-of-view region at the center of the minimap, indicating the character's facing direction.
    2. Extract the boundary of this fan shape through image processing.
    3. Convert circular coordinates to rectangular coordinates for easier processing.
    4. Use gradient detection to find the left and right boundaries of the fan.
    5. Determine the final angle through convolution and peak detection.

    Args:
        view_mask: Minimap image processed as a view mask, should be square.
        scale: Image scaling factor. Enlarging can improve detection accuracy.
        angle_resolution: Angular resolution, width when unfolding the central circle. Smaller values yield faster computation but larger errors.
        radius_range: Radius range used for calculation to avoid interference from the center point and edges.
        view_angle: Field-of-view angle, i.e., the fan angle, typically 90 degrees.
        debug_steps: Whether to save debug step results.

    Returns:
        tuple: (angle, step_results dictionary)
            - angle: float, character's facing angle (degrees) in standard polar coordinate system: 0° is to the right, increasing counterclockwise.
            - step_results dictionary: dict containing intermediate results of each processing step.
                - 'original': Original minimap image.
                - 'yuv_v_channel': V channel of YUV color space.
                - 'inverted': Image after inverting brightness.
                - 'polar_transform': Image after polar transformation.
                - 'gradient': Gradient detection result.
                - 'left_boundary': Left boundary detection result.
                - 'right_boundary': Right boundary detection result.
                - 'convolution_results': Convolution matching results.
                - 'final_result': Final response result.
                - 'confidence': Detection confidence.
                - 'view_angle': Detected angle.
                - 'max_index': Index of maximum response position.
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
    Automatically calculate the fan-shaped field-of-view angle on the minimap using the same algorithm as `calculate`.

    This method does not require a preset view angle; instead, it automatically detects the actual fan angle by analyzing gradient boundaries.
    Suitable for games with unknown view angles or scenarios requiring dynamic detection of the fan size.

    Algorithm principle:
    1. Uses the same image preprocessing and polar transformation as `calculate`.
    2. Finds the left and right boundaries of the fan through gradient detection.
    3. Finds the strongest response position for the left and right boundaries separately.
    4. Calculates the angular difference between the two boundaries as the fan angle.
    5. Handles the special case of crossing 0°/360°.

    Args:
        view_mask: Minimap image, should be square.
        scale: Image scaling factor. Enlarging can improve detection accuracy.
        angle_resolution: Angular resolution, width when unfolding the central circle. Smaller values yield faster computation but larger errors.
        radius_range: Radius range used for calculation to avoid interference from the center point and edges.
        debug_steps: Whether to save debug step results.

    Returns:
        tuple: (fan_angle, step_results dictionary)
            - fan_angle: float, detected fan angle (degrees).
            - step_results dictionary: dict containing intermediate results of each processing step.
                - 'original': Original minimap image.
                - 'yuv_v_channel': V channel of YUV color space.
                - 'inverted': Image after inverting brightness.
                - 'polar_transform': Image after polar transformation.
                - 'gradient': Gradient detection result.
                - 'left_boundary': Left boundary detection result.
                - 'right_boundary': Right boundary detection result.
                - 'left_boundary_smoothed': Smoothed left boundary.
                - 'right_boundary_smoothed': Smoothed right boundary.
                - 'left_angle': Left boundary angle.
                - 'right_angle': Right boundary angle.
                - 'sector_angle': Fan angle.
                - 'confidence': Detection confidence.
                - 'left_max_index': Index of maximum response on left boundary.
                - 'right_max_index': Index of maximum response on right boundary.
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
