# 游戏状态
std_msgs/Header header

# 游戏状态枚举
uint8 IDLE = 0
uint8 WAIT_HUMAN_MOVE = 1
uint8 DETECTING_MOVE = 2
uint8 VALIDATING_MOVE = 3
uint8 AI_THINKING = 4
uint8 ROBOT_MOVING = 5
uint8 CHECK_GAME_OVER = 6
uint8 GAME_FINISHED = 7
uint8 ERROR = 8

uint8 state               # 当前状态
string state_description  # 状态描述
bool is_check             # 是否将军
bool is_checkmate         # 是否将死
bool is_stalemate         # 是否和棋
string result             # 对局结果("1-0", "0-1", "1/2-1/2", "")
