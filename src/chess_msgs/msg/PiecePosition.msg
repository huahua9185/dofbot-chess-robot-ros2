# 单个棋子的位置信息
string square          # 棋盘位置(如"e4")
string piece_type      # 棋子类型(如"P"=白兵, "p"=黑兵, "R"=白车等)
geometry_msgs/Point position  # 3D空间坐标(mm)
float32 confidence     # 识别置信度(0.0-1.0)
