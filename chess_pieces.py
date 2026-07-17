#chess_pieces.py
import os

def get_path(ID, team):
    
    imgs = [None,
            'pawn',
            'rook',
            'knight',
            'bishop',
            'queen',
            'king'
            ]
    
    imgs2 = [None,
             'board.png'
             ]
    
    img3 = [None,
            'piece_to_move.png',
            'moveable_place.png',
            'killable_place.png',
            'killable_obj.png',
            'king_checked.png',
            'castling_white.png',
            'castling_black.png',
            'afair.png',
            'upgrade_pawn.png',
            'cracked1.png',
            'cracked2.png',
            'cracked3.png',
            'upgrade_pawn.png'
            ]
    
    img = None
    
    if team == 1:
        img = os.path.join('pieces', 'w_' + imgs[ID] + '.png')
    elif team == 2:
        img = os.path.join('pieces', 'b_' + imgs[ID] + '.png')
    elif team == 0:
        img = os.path.join('chessboards', imgs2[ID])
    elif team == -1:
        img = os.path.join('dots_and_effects', img3[ID])
    
    return os.path.join('assets\\textures', img)
    

def get_ray_move(ID, team, x, y, pov, chess_board, moved):
    move = []
    if ID == 2:
        rays = ((0, 1), (1, 0), (0, -1), (-1, 0))       # rook
    elif ID == 4:
        rays = ((-1, 1), (1, 1), (1, -1), (-1, -1))     # bishop
    elif ID == 5:
        rays = ((-1, 1), (1, 1), (1, -1), (-1, -1),     # queen
                (0, 1), (1, 0), (0, -1), (-1, 0))
    else:
        return move

    max_range = max(chess_board.lenght_row, chess_board.lenght_col)

    for dx, dy in rays:
        for step in range(1, max_range):
            nx = x + dx * step
            ny = y + dy * step
            target = chess_board.get_piece_at(nx, ny)
            
            # --- ENEMY ---
            if target.team in (1, 2, 3, 4) and target.team != team:
                move.append({'locate': (nx, ny, nx, ny), 'type': 'move&kill'})
                break  # stop ray right here
            
            # --- EMPTY ---
            if (target.ID, target.team) == (0, 0):
                move.append({'locate': (nx, ny), 'type': 'simple_move'})
                continue
            
            if ID == 2:
                if moved == 0:
                    height_check1 = x - 8
            
            # --- BARRIER or teammate ---
            break

    return move

def get_kill_in_range(chessboard, x1, y1, x2, y2):
    area = []
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for y in range(min(y1, y2), max(y1, y2) + 1):
            piece = chessboard.get_piece_at(x, y)
            if piece.team in (1, 2, 3, 4):
                area.append((x, y))
    return area


def get_fixed_move(ID, team, x, y, pov, chess_board, moved):
    move = []
    
    if ID == 3:  # knight
        for dx, dy in [(-1, 2), (1, 2), (2, 1), (2, -1), (-1, -2), (1, -2), (-2, -1), (-2, 1)]:
            piece = chess_board.get_piece_at(x+dx, y+dy)
            if (piece.team in (1, 2, 3, 4) and piece.team != team):
                move.append({'locate': (x+dx, y+dy, x+dx, y+dy), 'type': 'move&kill'})
            if (piece.ID, piece.team) == (0, 0):
                move.append({'locate': (x+dx, y+dy), 'type': 'simple_move'})
                

    if ID == 6:  # King
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                piece = chess_board.get_piece_at(x+dx, y+dy)
                if (piece.team in (1, 2, 3, 4) and piece.team != team):
                    move.append({'locate': (x+dx, y+dy, x+dx, y+dy), 'type': 'move&kill'})
                if (piece.ID, piece.team) == (0, 0):
                    move.append({'locate': (x+dx, y+dy), 'type': 'simple_move'})
    return move
                                
def get_pawn_move(team, x, y, pov, chess_board, moved):
    """
    get pawn moves (4 teams).
    return list of dicts:
      - simple_move: {'locate': (nx, ny), 'type': 'simple_move'}
      - move&kill : {'locate': (nx, ny, kx, ky), 'type': 'move&kill'}
      - upgrade: {'locate: (nx, ny), 'type': 'upgrade'}
    """

    moves = []

    # --- helpers ---
    def is_empty(px, py):
        p = chess_board.get_piece_at(px, py)
        # empty đúng nghĩa: team=0 và ID=0 (tránh nhầm BARRIER team=0, ID=1)
        return (p.team, p.ID) == (0, 0)
    
    # --- xác định hướng tiến & trái/phải theo pov ---
    same_group = ((pov in (1, 2) and team in (1, 2)) or
                  (pov in (3, 4) and team in (3, 4)))

    if same_group:
        # đi theo trục Y
        forward = (0, 1) if team == pov else (0, -1)
        left    = (-1, 0)
        right   = (1, 0)
        
    else:
        # đi theo trục X
        if (pov, team) in ((1, 3), (3, 2), (2, 4), (4, 1)):
            forward = (1, 0)
            left    = (0, 1)
            right   = (0, -1)
        else:
            forward = (-1, 0)
            left    = (0, -1)
            right   = (0, 1)

    # chéo = tiến + trái/phải
    diag_left  = (forward[0] + left[0],  forward[1] + left[1])
    diag_right = (forward[0] + right[0], forward[1] + right[1])

    # --- đi thẳng 1 ô ---
    n1 = (x + forward[0], y + forward[1])
    if is_empty(*n1):
        moves.append({'locate': n1, 'type': 'simple_move'})

        # --- đi thẳng 2 ô nếu chưa di chuyển & đường thông ---
        if moved == 0:
            n2 = (x + 2 * forward[0], y + 2 * forward[1])
            if is_empty(*n2):
                moves.append({'locate': n2, 'type': 'simple_move'})

    # --- ăn chéo chuẩn ---
    for d in (diag_left, diag_right):
        cx, cy = x + d[0], y + d[1]
        target = chess_board.get_piece_at(cx, cy)
        if target.team in (1, 2, 3, 4) and target.team != team:
            moves.append({'locate': (cx, cy, cx, cy), 'type': 'move&kill'})

    # --- en passant (4 đội) ---
    for side, diag in ((left, diag_left), (right, diag_right)):
        adj  = (x + side[0], y + side[1])          # tốt đối phương đứng kề ngang
        land = (x + diag[0],  y + diag[1])         # ô hạ cánh (chéo phía trước)
        if is_empty(*land):
            adj_piece = chess_board.get_piece_at(*adj)
            if (adj_piece.ID == 1 and
                adj_piece.team in (1, 2, 3, 4) and adj_piece.team != team and
                adj_piece.moved == 1 and adj_piece.s_vector in [(0, 2), (2, 0)]):
                # locate = (đến, quân bị bắt)
                moves.append({'locate': land + adj, 'type': 'move&kill'})
    
    # --- ungrade check --- #
    def check_upgrade(nx, ny):
        if forward == (0, 1) and ny == chess_board.lenght_col - 1:       # đi lên
            return True
        if forward == (0, -1) and ny == 0:                               # đi xuống
            return True
        if forward == (1, 0) and nx == chess_board.lenght_row - 1:       # đi sang phải
            return True
        if forward == (-1, 0) and nx == 0:                               # đi sang trái
            return True
        return False

    # check upgrade cho n1
    if is_empty(*n1):
        if check_upgrade(*n1):
            moves.append({'locate': n1, 'type': 'upgrade'})
            chess_board.add_upgradeables(x, y, [2, 3, 4, 5])
        else:
            moves.append({'locate': n1, 'type': 'simple_move'})

        # đi 2 ô nếu chưa di chuyển
        if moved == 0:
            n2 = (x + 2 * forward[0], y + 2 * forward[1])
            if is_empty(*n2):
                if check_upgrade(*n2):
                    moves.append({'locate': n2, 'type': 'upgrade'})
                    chess_board.add_upgradeables(x, y, [2, 3, 4, 5])
                else:
                    moves.append({'locate': n2, 'type': 'simple_move'})

        return moves
  
        
def get_piece(ID, team, team_pov, chess_board):
    hearts = None
    strong = None
    skill = None
    if chess_board.gamerule == 1:
        hearts = 1
        strong = 1
        skill = None
    
#     pieces = [{'name': '', 'move_range': '', 'kill_range': '', 'move_by_kill': False},
#              {'name': 'pawn', 'move_range': 's', 'kill_range': '', 'move_by_kill': True},
#              {'name': 'rook', 'move_range': 'r', 'kill_range': '', 'move_by_kill': True},
#              {'name': 'knight', 'move_range': 'f', 'kill_range': '', 'move_by_kill': True},
#              {'name': 'bishop', 'move_range': 'r', 'kill_range': '', 'move_by_kill': True},
#              {'name': 'queen', 'move_range': 'r', 'kill_range': '', 'move_by_kill': True},
#              {'name': 'king', 'move_range': 'f', 'kill_range': '', 'move_by_kill': True}
#              ]
#     
#     symbols = [{'id': 0, 'team': -1, 'name': 'move-obj'},
#                {'id': 1, 'team': -1, 'name': 'moveable'},
#                {'id': 2, 'team': -1, 'name': 'killable'},
#                {'id': 3, 'team': -1, 'name': 'kill-obj'}
#                ]
#     
#     environments = [{'id': 0, 'team': 0},
#                     {'id': 1, 'team': 0},
#                     {'id': 2, 'team': 0},
#                     ]
    
    return hearts, strong, skill
    