# 完整棋盘状态
std_msgs/Header header
string fen                    # FEN格式棋盘状态
PiecePosition[] pieces        # 所有棋子位置
bool white_to_move            # 是否白方走子
int32 halfmove_clock          # 半回合计数
int32 fullmove_number         # 完整回合数
