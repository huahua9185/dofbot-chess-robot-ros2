# 国际象棋走法
std_msgs/Header header
string from_square            # 起始位置(如"e2")
string to_square              # 目标位置(如"e4")
string promotion              # 升变棋子类型(可选: "Q", "R", "B", "N")
bool is_capture               # 是否吃子
bool is_castling              # 是否王车易位
bool is_en_passant            # 是否吃过路兵
string uci                    # UCI格式走法(如"e2e4")
