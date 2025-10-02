#!/usr/bin/env python3
"""
棋盘检测算法
支持两种方案:
1. 边缘检测方案 (Canny + Hough Lines + 透视变换)
2. ArUco标记方案 (使用棋盘四角的ArUco marker)
"""

import cv2
import numpy as np
import logging


class BoardDetector:
    """棋盘检测器基类"""

    def __init__(self):
        self.board_size = (8, 8)  # 棋盘大小
        self.square_size = 40  # 每个格子的像素大小(用于透视变换后)

    def detect(self, image):
        """
        检测棋盘并返回透视变换后的图像

        Args:
            image: 输入图像(BGR格式)

        Returns:
            tuple: (warped_image, corners, success)
                - warped_image: 透视变换后的俯视图
                - corners: 检测到的四个角点
                - success: 是否成功检测
        """
        raise NotImplementedError


class EdgeBasedDetector(BoardDetector):
    """基于边缘检测的棋盘检测器"""

    def __init__(self):
        super().__init__()
        # Canny边缘检测参数
        self.canny_threshold1 = 50
        self.canny_threshold2 = 150

        # 霍夫直线检测参数
        self.hough_threshold = 100
        self.hough_min_line_length = 100
        self.hough_max_line_gap = 10

    def detect(self, image):
        """使用边缘检测方法检测棋盘"""
        if image is None or image.size == 0:
            logging.error("Invalid input image")
            return None, None, False

        # 1. 灰度化
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # 2. 高斯模糊
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # 3. Canny边缘检测
        edges = cv2.Canny(blurred, self.canny_threshold1, self.canny_threshold2)

        # 4. 霍夫直线检测
        lines = cv2.HoughLinesP(
            edges,
            rho=1,
            theta=np.pi / 180,
            threshold=self.hough_threshold,
            minLineLength=self.hough_min_line_length,
            maxLineGap=self.hough_max_line_gap
        )

        if lines is None or len(lines) < 4:
            logging.warning("Not enough lines detected")
            return None, None, False

        # 5. 找到棋盘四个角点
        corners = self._find_board_corners(lines, image.shape)

        if corners is None:
            logging.warning("Failed to find board corners")
            return None, None, False

        # 6. 透视变换
        warped = self._perspective_transform(image, corners)

        return warped, corners, True

    def _find_board_corners(self, lines, image_shape):
        """
        从检测到的直线中找出棋盘的四个角点

        Args:
            lines: 霍夫直线检测结果
            image_shape: 图像形状

        Returns:
            numpy.ndarray: 四个角点坐标 [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                         顺序: 左上、右上、右下、左下
        """
        # 分类直线为水平和垂直
        horizontal_lines = []
        vertical_lines = []

        for line in lines:
            x1, y1, x2, y2 = line[0]
            angle = np.abs(np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi)

            if angle < 45 or angle > 135:
                horizontal_lines.append(line[0])
            else:
                vertical_lines.append(line[0])

        if len(horizontal_lines) < 2 or len(vertical_lines) < 2:
            return None

        # 找到最外侧的两条水平线和两条垂直线
        h_sorted = sorted(horizontal_lines, key=lambda l: (l[1] + l[3]) / 2)
        v_sorted = sorted(vertical_lines, key=lambda l: (l[0] + l[2]) / 2)

        top_line = h_sorted[0]
        bottom_line = h_sorted[-1]
        left_line = v_sorted[0]
        right_line = v_sorted[-1]

        # 计算四个交点
        tl = self._line_intersection(top_line, left_line)
        tr = self._line_intersection(top_line, right_line)
        br = self._line_intersection(bottom_line, right_line)
        bl = self._line_intersection(bottom_line, left_line)

        if None in [tl, tr, br, bl]:
            return None

        corners = np.array([tl, tr, br, bl], dtype=np.float32)

        return corners

    def _line_intersection(self, line1, line2):
        """计算两条线段的交点"""
        x1, y1, x2, y2 = line1
        x3, y3, x4, y4 = line2

        denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(denom) < 1e-6:
            return None

        px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / denom
        py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / denom

        return (px, py)

    def _perspective_transform(self, image, corners):
        """透视变换获取棋盘俯视图"""
        output_size = self.board_size[0] * self.square_size

        # 目标四个角点
        dst_corners = np.array([
            [0, 0],
            [output_size, 0],
            [output_size, output_size],
            [0, output_size]
        ], dtype=np.float32)

        # 计算透视变换矩阵
        M = cv2.getPerspectiveTransform(corners, dst_corners)

        # 应用透视变换
        warped = cv2.warpPerspective(image, M, (output_size, output_size))

        return warped


class ArucoBasedDetector(BoardDetector):
    """基于ArUco标记的棋盘检测器"""

    def __init__(self, aruco_dict_type=cv2.aruco.DICT_4X4_50):
        super().__init__()
        # ArUco字典和检测器参数
        self.aruco_dict = cv2.aruco.getPredefinedDictionary(aruco_dict_type)
        self.aruco_params = cv2.aruco.DetectorParameters()

        # 预期的ArUco ID (棋盘四角)
        self.corner_ids = {
            0: 'top_left',      # 左上角 (a8)
            1: 'top_right',     # 右上角 (h8)
            2: 'bottom_right',  # 右下角 (h1)
            3: 'bottom_left'    # 左下角 (a1)
        }

    def detect(self, image):
        """使用ArUco标记检测棋盘"""
        if image is None or image.size == 0:
            logging.error("Invalid input image")
            return None, None, False

        # 检测ArUco标记
        corners_list, ids, rejected = cv2.aruco.detectMarkers(
            image,
            self.aruco_dict,
            parameters=self.aruco_params
        )

        if ids is None or len(ids) < 4:
            logging.warning(f"Not enough ArUco markers detected: {len(ids) if ids is not None else 0}/4")
            return None, None, False

        # 检查是否检测到所有四个角点
        detected_ids = ids.flatten()
        if not all(corner_id in detected_ids for corner_id in self.corner_ids.keys()):
            logging.warning(f"Missing required ArUco markers. Detected: {detected_ids}")
            return None, None, False

        # 提取四个角点的中心
        board_corners = self._extract_board_corners(corners_list, ids)

        if board_corners is None:
            return None, None, False

        # 透视变换
        warped = self._perspective_transform(image, board_corners)

        return warped, board_corners, True

    def _extract_board_corners(self, corners_list, ids):
        """从ArUco标记中提取棋盘四个角点"""
        corner_positions = {}

        for i, marker_id in enumerate(ids.flatten()):
            if marker_id in self.corner_ids:
                # 获取ArUco标记的中心点
                marker_corners = corners_list[i][0]
                center = marker_corners.mean(axis=0)
                corner_positions[marker_id] = center

        if len(corner_positions) < 4:
            return None

        # 按顺序排列: 左上、右上、右下、左下
        board_corners = np.array([
            corner_positions[0],  # top_left
            corner_positions[1],  # top_right
            corner_positions[2],  # bottom_right
            corner_positions[3]   # bottom_left
        ], dtype=np.float32)

        return board_corners

    def _perspective_transform(self, image, corners):
        """透视变换获取棋盘俯视图"""
        output_size = self.board_size[0] * self.square_size

        # 目标四个角点
        dst_corners = np.array([
            [0, 0],
            [output_size, 0],
            [output_size, output_size],
            [0, output_size]
        ], dtype=np.float32)

        # 计算透视变换矩阵
        M = cv2.getPerspectiveTransform(corners, dst_corners)

        # 应用透视变换
        warped = cv2.warpPerspective(image, M, (output_size, output_size))

        return warped


class ChessBoardDetector:
    """棋盘检测器工厂类"""

    def __init__(self, method='aruco'):
        """
        初始化棋盘检测器

        Args:
            method: 检测方法 ('edge' 或 'aruco')
        """
        self.method = method

        if method == 'edge':
            self.detector = EdgeBasedDetector()
            logging.info("Using edge-based board detection")
        elif method == 'aruco':
            self.detector = ArucoBasedDetector()
            logging.info("Using ArUco-based board detection")
        else:
            logging.error(f"Unknown detection method: {method}")
            self.detector = ArucoBasedDetector()  # 默认使用ArUco

    def detect_board(self, image):
        """
        检测棋盘

        Args:
            image: 输入图像

        Returns:
            tuple: (warped_image, corners, success)
        """
        return self.detector.detect(image)

    def split_squares(self, warped_image):
        """
        将棋盘图像分割为64个格子

        Args:
            warped_image: 透视变换后的棋盘图像

        Returns:
            dict: {square_name: square_image} 格子名称到图像的映射
        """
        if warped_image is None:
            return None

        height, width = warped_image.shape[:2]
        square_height = height // 8
        square_width = width // 8

        squares = {}

        files = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
        ranks = ['8', '7', '6', '5', '4', '3', '2', '1']  # 从上到下

        for i, rank in enumerate(ranks):
            for j, file_char in enumerate(files):
                square_name = file_char + rank

                y1 = i * square_height
                y2 = (i + 1) * square_height
                x1 = j * square_width
                x2 = (j + 1) * square_width

                square_img = warped_image[y1:y2, x1:x2]
                squares[square_name] = square_img

        return squares


if __name__ == '__main__':
    """测试代码"""
    import sys

    # 测试ArUco检测器
    detector = ChessBoardDetector(method='aruco')

    # 如果提供了图像路径,测试检测
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        image = cv2.imread(image_path)

        if image is not None:
            warped, corners, success = detector.detect_board(image)

            if success:
                print("Board detected successfully!")
                print(f"Corners: {corners}")

                # 分割格子
                squares = detector.split_squares(warped)
                print(f"Split into {len(squares)} squares")

                # 显示结果
                cv2.imshow("Original", image)
                cv2.imshow("Warped", warped)

                # 在原图上绘制角点
                if corners is not None:
                    for corner in corners:
                        cv2.circle(image, tuple(corner.astype(int)), 10, (0, 255, 0), -1)
                    cv2.imshow("Detected Corners", image)

                cv2.waitKey(0)
                cv2.destroyAllWindows()
            else:
                print("Failed to detect board")
        else:
            print(f"Failed to load image: {image_path}")
    else:
        print("Usage: python3 board_detector.py <image_path>")
