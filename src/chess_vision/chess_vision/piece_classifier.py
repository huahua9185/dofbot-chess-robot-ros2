#!/usr/bin/env python3
"""
棋子分类器
支持两种方案:
1. 深度学习方案 (使用TFLite模型)
2. 传统CV方案 (颜色+形状特征)
"""

import cv2
import numpy as np
import logging
import os


class PieceClassifier:
    """棋子分类器基类"""

    # 棋子类型定义
    PIECES = {
        'P': 'white_pawn',
        'N': 'white_knight',
        'B': 'white_bishop',
        'R': 'white_rook',
        'Q': 'white_queen',
        'K': 'white_king',
        'p': 'black_pawn',
        'n': 'black_knight',
        'b': 'black_bishop',
        'r': 'black_rook',
        'q': 'black_queen',
        'k': 'black_king',
        'empty': 'empty'
    }

    def classify(self, square_image):
        """
        分类单个格子中的棋子

        Args:
            square_image: 格子图像

        Returns:
            tuple: (piece_symbol, confidence)
                - piece_symbol: 棋子符号 ('P', 'p', 'empty'等)
                - confidence: 置信度 (0.0-1.0)
        """
        raise NotImplementedError


class TFLiteClassifier(PieceClassifier):
    """基于TensorFlow Lite的深度学习分类器"""

    def __init__(self, model_path):
        """
        初始化TFLite分类器

        Args:
            model_path: TFLite模型文件路径
        """
        try:
            import tensorflow as tf
            self.tf = tf
            self.model_loaded = True
        except ImportError:
            logging.error("TensorFlow not available. Please install: pip3 install tensorflow")
            self.model_loaded = False
            return

        if not os.path.exists(model_path):
            logging.error(f"Model file not found: {model_path}")
            self.model_loaded = False
            return

        # 加载TFLite模型
        try:
            self.interpreter = tf.lite.Interpreter(model_path=model_path)
            self.interpreter.allocate_tensors()

            # 获取输入输出详情
            self.input_details = self.interpreter.get_input_details()
            self.output_details = self.interpreter.get_output_details()

            # 输入形状
            self.input_shape = self.input_details[0]['shape']
            self.input_height = self.input_shape[1]
            self.input_width = self.input_shape[2]

            logging.info(f"TFLite model loaded: {model_path}")
            logging.info(f"Input shape: {self.input_shape}")

        except Exception as e:
            logging.error(f"Failed to load TFLite model: {e}")
            self.model_loaded = False

        # 类别标签 (13类: 6种白棋 + 6种黑棋 + 空格)
        self.class_labels = [
            'P', 'N', 'B', 'R', 'Q', 'K',
            'p', 'n', 'b', 'r', 'q', 'k',
            'empty'
        ]

    def classify(self, square_image):
        """使用TFLite模型分类棋子"""
        if not self.model_loaded:
            logging.warning("Model not loaded, returning empty")
            return 'empty', 0.0

        if square_image is None or square_image.size == 0:
            return 'empty', 0.0

        try:
            # 预处理图像
            preprocessed = self._preprocess(square_image)

            # 推理
            self.interpreter.set_tensor(self.input_details[0]['index'], preprocessed)
            self.interpreter.invoke()

            # 获取输出
            output = self.interpreter.get_tensor(self.output_details[0]['index'])
            probabilities = output[0]

            # 找到最大概率的类别
            class_idx = np.argmax(probabilities)
            confidence = float(probabilities[class_idx])
            piece_symbol = self.class_labels[class_idx]

            return piece_symbol, confidence

        except Exception as e:
            logging.error(f"Classification failed: {e}")
            return 'empty', 0.0

    def _preprocess(self, image):
        """预处理图像以匹配模型输入"""
        # 调整大小
        resized = cv2.resize(image, (self.input_width, self.input_height))

        # 归一化到 [0, 1]
        normalized = resized.astype(np.float32) / 255.0

        # 添加batch维度
        input_tensor = np.expand_dims(normalized, axis=0)

        return input_tensor


class TraditionalClassifier(PieceClassifier):
    """基于传统CV方法的分类器"""

    def __init__(self):
        super().__init__()

        # 颜色阈值 (HSV空间)
        self.white_lower = np.array([0, 0, 180])
        self.white_upper = np.array([180, 30, 255])

        self.black_lower = np.array([0, 0, 0])
        self.black_upper = np.array([180, 255, 80])

        # 空格检测阈值
        self.empty_threshold = 0.05  # 如果前景像素比例小于此值,认为是空格

    def classify(self, square_image):
        """使用传统CV方法分类棋子"""
        if square_image is None or square_image.size == 0:
            return 'empty', 0.0

        # 1. 检测是否有棋子
        has_piece, foreground_ratio = self._detect_piece(square_image)

        if not has_piece:
            return 'empty', 1.0 - foreground_ratio

        # 2. 分类颜色 (白/黑)
        color = self._classify_color(square_image)

        if color is None:
            return 'empty', 0.5

        # 3. 分类形状 (暂时简化处理,实际需要更复杂的特征提取)
        # 这里先返回兵(Pawn),实际应该使用形状特征区分不同棋子
        piece_type = self._classify_shape(square_image, color)

        # 组合颜色和类型
        if color == 'white':
            piece_symbol = piece_type.upper()
        else:
            piece_symbol = piece_type.lower()

        confidence = foreground_ratio

        return piece_symbol, confidence

    def _detect_piece(self, image):
        """检测格子中是否有棋子"""
        # 转换为灰度图
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # 边缘检测
        edges = cv2.Canny(gray, 50, 150)

        # 计算前景像素比例
        foreground_ratio = np.count_nonzero(edges) / edges.size

        has_piece = foreground_ratio > self.empty_threshold

        return has_piece, foreground_ratio

    def _classify_color(self, image):
        """分类棋子颜色"""
        # 转换到HSV空间
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

        # 检测白色
        white_mask = cv2.inRange(hsv, self.white_lower, self.white_upper)
        white_ratio = np.count_nonzero(white_mask) / white_mask.size

        # 检测黑色
        black_mask = cv2.inRange(hsv, self.black_lower, self.black_upper)
        black_ratio = np.count_nonzero(black_mask) / black_mask.size

        # 判断颜色
        if white_ratio > black_ratio and white_ratio > 0.1:
            return 'white'
        elif black_ratio > white_ratio and black_ratio > 0.1:
            return 'black'
        else:
            return None

    def _classify_shape(self, image, color):
        """
        分类棋子形状

        注意: 这是一个简化实现,实际应该使用更复杂的形状特征
        例如: Hu矩、轮廓匹配、HOG特征等
        """
        # 转换为灰度图
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # 二值化
        _, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)

        # 查找轮廓
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if len(contours) == 0:
            return 'p'  # 默认返回兵

        # 获取最大轮廓
        largest_contour = max(contours, key=cv2.contourArea)

        # 计算形状特征
        area = cv2.contourArea(largest_contour)
        perimeter = cv2.arcLength(largest_contour, True)

        if perimeter == 0:
            return 'p'

        # 圆形度 (越接近1越圆)
        circularity = 4 * np.pi * area / (perimeter ** 2)

        # 简单的启发式规则 (实际需要训练分类器)
        # 这里只是演示,实际效果不佳
        if circularity > 0.8:
            return 'p'  # 兵(相对圆)
        elif circularity > 0.6:
            return 'r'  # 车
        elif circularity > 0.4:
            return 'b'  # 象
        else:
            return 'k'  # 王/后/马

        # TODO: 实现更准确的形状分类
        # 可以使用:
        # - Hu矩不变量
        # - 模板匹配
        # - HOG + SVM
        # - 简单的CNN


class ChessPieceClassifier:
    """棋子分类器工厂类"""

    def __init__(self, method='traditional', model_path=None):
        """
        初始化棋子分类器

        Args:
            method: 分类方法 ('tflite' 或 'traditional')
            model_path: TFLite模型路径 (仅在method='tflite'时需要)
        """
        self.method = method

        if method == 'tflite':
            if model_path is None:
                logging.error("TFLite model path required")
                logging.info("Falling back to traditional classifier")
                self.classifier = TraditionalClassifier()
            else:
                self.classifier = TFLiteClassifier(model_path)
                # 如果加载失败,回退到传统方法
                if not self.classifier.model_loaded:
                    logging.info("Falling back to traditional classifier")
                    self.classifier = TraditionalClassifier()
        elif method == 'traditional':
            self.classifier = TraditionalClassifier()
            logging.info("Using traditional CV-based piece classification")
        else:
            logging.error(f"Unknown classification method: {method}")
            self.classifier = TraditionalClassifier()

    def classify_piece(self, square_image):
        """
        分类单个格子中的棋子

        Args:
            square_image: 格子图像

        Returns:
            tuple: (piece_symbol, confidence)
        """
        return self.classifier.classify(square_image)

    def classify_board(self, squares_dict):
        """
        分类整个棋盘的所有格子

        Args:
            squares_dict: {square_name: square_image} 字典

        Returns:
            dict: {square_name: (piece_symbol, confidence)}
        """
        results = {}

        for square_name, square_image in squares_dict.items():
            piece_symbol, confidence = self.classify_piece(square_image)
            results[square_name] = (piece_symbol, confidence)

        return results


if __name__ == '__main__':
    """测试代码"""
    import sys

    # 测试传统分类器
    classifier = ChessPieceClassifier(method='traditional')

    # 如果提供了图像路径,测试分类
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        image = cv2.imread(image_path)

        if image is not None:
            piece, confidence = classifier.classify_piece(image)
            print(f"Detected: {piece} (confidence: {confidence:.2f})")

            # 显示图像
            cv2.imshow("Square", image)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        else:
            print(f"Failed to load image: {image_path}")
    else:
        print("Usage: python3 piece_classifier.py <square_image_path>")
        print("\nNote: Traditional classifier has limited accuracy.")
        print("For better results, train and use a TFLite model.")
