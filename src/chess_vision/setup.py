from setuptools import setup
import os
from glob import glob

package_name = 'chess_vision'

setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='majun',
    maintainer_email='majun@example.com',
    description='chess_vision for chess robot',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'camera_node = chess_vision.camera_node:main',
            'board_detector_node = chess_vision.board_detector_node:main',
            'piece_classifier_node = chess_vision.piece_classifier_node:main',
        ],
    },
)
