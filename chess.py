#chess.py

import os 
import pygame 
from chess_maps import get_map 
import chess_pieces 
import threading 
import random 
import time
import chess_sound

# ===========
#   Utility
# ===========

def board_to_world(col, row):
    """ turn col and row into world x and y"""
    x = (col - 3.5) * CELL_SIZE
    y = (3.5 - row) * CELL_SIZE
    return x, y

def world_to_screen(x, y, cam_x, cam_y, zoom):
    """turn world-space positions into screen positions"""
    return ((x - cam_x) * zoom + WIDTH // 2, (y - cam_y) * zoom + HEIGHT // 2)

def world_to_board(x, y):
    """turn world-space positions into col and row"""
    col = int(round(x / CELL_SIZE + 3.5))
    row = int(round(3.5 - y / CELL_SIZE))
    return col, row

# ===============
#   class Piece
# ===============

class Piece:
    def __init__(self, board, ID, team, col, row, team_pov):
        self.is_piece_selection_dot = False
        self.upgradeable_ID = None
        self.board = board
        self.ID = ID
        self.team = team
        self.col = col
        self.row = row
        self.original_image = None
        self.upgradeables = []
        self.x, self.y = board_to_world(self.col, self.row)  #world-space positions
        if not (self.ID, self.team) == (0, 0):
            self.pov = team_pov 
            self.visible = True  # show or hide
            self.move_loader = False  # whose move is loading
            self.width, self.height = 0, 0  # img size
        # --- dot UI / special (-1) ---
        if (self.team == -1):
            self.target = None
            self.main_obj = None
            image_path = chess_pieces.get_path(self.ID, self.team)
            if image_path is not None:
                self.original_image = pygame.image.load(image_path).convert_alpha()
                self.width, self.height = self.original_image.get_size()
            else:
                self.original_image = None
                self.width, self.height = 0, 0
        # --- real chess pieces (1..4) ---
        if self.team in (1, 2, 3, 4):
            self.moved = 0  # số lần đã di chuyển
            image_path = chess_pieces.get_path(self.ID, self.team)
            if image_path is not None:
                self.original_image = pygame.image.load(image_path).convert_alpha()
                self.width, self.height = self.original_image.get_size()
            else:
                self.original_image = None
                self.width, self.height = 0, 0
                self.s_vector = (0, 0)  # vector of last move
            if ID == 6:
                self.board.add_king(self)

    def add_target(self, piece):
        # dot -1 type 3 (killable place)
        if self.team == -1 and self.ID == 3:
            self.target = piece

    def add_moveable_obj(self, piece):
        if self.team == -1 and self.ID in (2, 3):
            self.main_obj = piece

    def get_move(self):
        if self.ID == 1:
            return chess_pieces.get_pawn_move(
                self.team, self.col, self.row, self.board.team_pov, self.board, self.moved
            )
        elif self.ID in (3, 6):
            if self.ID == 6:
                moves = chess_pieces.get_fixed_move(
                    self.ID, self.team, self.col, self.row, self.board.team_pov, self.board, self.moved
                )
                moves += self.board.get_castling_moves(self)  # gọi method của board
                return moves
            return chess_pieces.get_fixed_move(
                self.ID, self.team, self.col, self.row, self.board.team_pov, self.board, self.moved
            )
        elif self.ID in (2, 4, 5):
            return chess_pieces.get_ray_move(
                self.ID, self.team, self.col, self.row, self.board.team_pov, self.board, self.moved
            )

    def draw(self, surface, cam_x, cam_y, zoom):
        if getattr(self, "visible", True) and self.original_image is not None:
            draw_x, draw_y = world_to_screen(self.x, self.y, cam_x, cam_y, zoom)
            scaled_w, scaled_h = int(self.width * zoom), int(self.height * zoom)
            if zoom != 1:
                scaled_image = pygame.transform.smoothscale(self.original_image, (scaled_w, scaled_h))
            else:
                scaled_image = self.original_image
            surface.blit(
                scaled_image,
                (draw_x - scaled_image.get_width() // 2, draw_y - scaled_image.get_height() // 2),
            )

    def is_clicked(self, pos, cam_x, cam_y, zoom):
        if (self.ID, self.team) == (0, 0) or not getattr(self, "visible", True):
            return
        if self.original_image is None:
            return
        draw_x, draw_y = world_to_screen(self.x, self.y, cam_x, cam_y, zoom)
        scaled_w, scaled_h = int(self.width * zoom), int(self.height * zoom)
        rect = pygame.Rect(draw_x - scaled_w // 2, draw_y - scaled_h // 2, scaled_w, scaled_h)

        if rect.collidepoint(pos):
            if self.team in (1, 2, 3, 4):
                if self.team != self.board.check_turn():
                    return
                if self is self.board.selected_piece and self.move_loader:
                    self.board.clear_moves()
                    return
                self.board.clear_moves()
                self.move_loader = True
                self.board.selected_piece = self
                moves = self.get_move()
                self.board.load_new_move(moves, self)
                return

            # dot UI
            if self.team == -1:
                if self.ID == 13:
                    # dot upgrade
                    if self.is_piece_selection_dot:
                        self.board.apply_upgrade(self.upgradeable_ID)
                    else:
                        if self.main_obj is not None:
                            # KHÔNG gọi clear_moves trước khi mở upgrade interface
                            self.board.open_upgrade_interface(self.main_obj, [2, 3, 4, 5])
                    return  # <--- return ngay, không cho clear_moves phía dưới chạy

                # các dot khác (move, kill, castling)
                if self.main_obj is not None and self.main_obj.team == self.board.check_turn():
                    if self.ID in (2, 3):
                        if self.target is not None:
                            self.board.move_piece(self.main_obj.col, self.main_obj.row,
                                                  self.col, self.row,
                                                  self.target.col, self.target.row)
                        else:
                            self.board.move_piece(self.main_obj.col, self.main_obj.row,
                                                  self.col, self.row)
                if self.ID in (6, 7):
                    self.board.start_castling()
                self.board.clear_moves()




# ====================
#   Class ChessBoard
# ====================

class ChessBoard:
    def __init__(self, game_data, team_pov):
        self.killed = []  # killed pieces
        self.team_pov = team_pov
        self.turn = self.team_pov  # start team
        self.matrix = game_data.get('main_map')  # matrix
        self.map = game_data.get('map', 'normal') if not self.matrix else None  # map by name
        self.upgrade_rule = game_data.get('pawn_upgrade', True)  # pawn rule
        self.more_pieces = game_data.get('more_pieces', False)  # add more special pieces
        self.random_map = game_data.get('random_map', False) if not (self.map or self.matrix) else False  # random map
        self.random_pieces = game_data.get('random_pieces', False) if not (self.matrix) else False  # random pieces
        self.time_limit = game_data.get('time_limit')  # time limit setting
        self.turn_rule = game_data.get('turn_rule')  # turning setting
        self.players = min(max(game_data.get('players', 2), 1), 4)  # num of player
        self.history = []
        self.moved_from_check = 0
        # STATES
        self.selected_piece = None #clicked piece
        self.all_kings = []
        self.checking = []  # kings who is checked
        self.move_obj = None 
        self.castling = None  # castling check
        self.afair = None  # stupid move check
        
        self.move_dots = []  # simple moveable place
        self.kill_dots = []  # killable place & killable pieces

        # sentinel: environment pieces
        self.EMPTY_PIECE = Piece(self, 0, 0, -1, -1, 0)  # empty
        self.BARRIER = Piece(self, 1, 0, -1, -1, 0)      # barrier

        raw_matrix, self.lenght_row, self.lenght_col = get_map(self.map, self.EMPTY_PIECE)  # get root map
        self.matrix = raw_matrix  # dict {(x,y): Piece}
    
    # --- upgrade processors --- #
    
    def open_upgrade_interface(self, piece, choices):
        """Mở giao diện upgrade cho pawn `piece` với danh sách `choices` (IDs: 2=rook, 3=knight, 4=bishop, 5=queen)."""
        self.upgrading_pawn = piece
        self.upgrade_choices = choices
        self.upgrade_ui_open = True

    def apply_upgrade(self, choice_id):
        pawn = self.upgrading_pawn
        if pawn is None:
            return
        new_piece = Piece(self, choice_id, pawn.team, pawn.col, pawn.row, self.team_pov)
        self.matrix[(pawn.col, pawn.row)] = new_piece
        self.upgrading_pawn = None
        self.upgrade_choices = []
        self.upgrade_ui_open = False
        self.clear_moves()    
        
    # --- king manage ---
    def add_king(self, piece):
        self.all_kings.append(piece)

    # --- check / update cell ---
    def get_piece_at(self, x, y):
        if x < 0 or y < 0 or x >= self.lenght_row or y >= self.lenght_col:
            return self.BARRIER
        return self.matrix.get((x, y), self.EMPTY_PIECE)

    def add_piece(self, piece):
        self.matrix[(piece.col, piece.row)] = piece

    # --- turn manager ---
    def next_turn(self):
        now = self.turn
        if self.map == 'normal' or self.players != 2:
            team = [1, 2]
            try:
                new = team.index(now) + 1
                if new > (len(team) - 1):
                    new = 0
                self.turn = team[new]
            except Exception as e:
                print(e)

    def check_turn(self):
        return self.turn
    
    # --- Piece datas processor --- #
    def add_upgradeables(self, px, py, pieces):
        piece = self.get_piece_at(px, py)
        piece.upgradeables = pieces
        self.matrix[(px, py)] = piece

        
    # --- special algorithm ---
    def attacked_squares(self, enemy_team):
        attacked = set()
        for piece in self.matrix.values():
            if piece.team in (1, 2, 3, 4) and piece.team == enemy_team and piece.ID != 6:
                if piece.ID == 1:  # pawn
                    direction = -1 if piece.team == 1 else 1
                    attacked.add((piece.col - 1, piece.row + direction))
                    attacked.add((piece.col + 1, piece.row + direction))
                elif piece.ID == 3:  # knight
                    moves = chess_pieces.get_fixed_move(piece.ID, piece.team, piece.col, piece.row,
                                                        self.team_pov, self, piece.moved)
                    for mv in moves:
                        attacked.add(tuple(mv['locate']))
                else:  # Xe, Tượng, Hậu
                    moves = chess_pieces.get_ray_move(piece.ID, piece.team, piece.col, piece.row,
                                                      self.team_pov, self, piece.moved)
                    for mv in moves:
                        if mv['type'] == 'simple_move':
                            attacked.add(tuple(mv['locate']))
                        elif mv['type'] == 'move&kill':
                            attacked.add((mv['locate'][2], mv['locate'][3]))
        return attacked

    def get_castling_moves(self, king):
        moves = []
        if king.moved > 0:
            return moves
        directions = [(1,0), (-1,0), (0,1), (0,-1)]  # 4 hướng cơ bản
        for dx, dy in directions:
            cx, cy = king.col, king.row
            while 0 <= cx+dx < self.lenght_row and 0 <= cy+dy < self.lenght_col:
                cx += dx
                cy += dy
                piece = self.get_piece_at(cx, cy)
                if piece.team == 0:
                    continue
                elif piece.ID == 2 and piece.team == king.team and piece.moved == 0:  # 2 = xe
                    path = []
                    for step in range(1, abs(cx - king.col)):
                        px = king.col + dx*step
                        py = king.row + dy*step
                        if self.get_piece_at(px, py).team != 0:
                            path = None
                            break
                        path.append((px, py))
                    if path is not None:
                        positions_to_check = [(king.col, king.row)]
                        for step in range(1, 3):
                            px = king.col + dx*step
                            py = king.row + dy*step
                            positions_to_check.append((px, py))
                        target = (king.col + dx*2, king.row + dy*2)
                        if self.is_castling_safe(king, positions_to_check):
                            moves.append({
                                'locate': (piece.col, piece.row, target[0] - dx, target[1] - dy,
                                           king.col, king.row, target[0], target[1]),
                                'type': 'castling'
                            })
                break
        return moves

    # --- checkers ---
    
    def is_castling_safe(self, king, positions):
        enemy = 1 if king.team == 2 else 2
        attacked = self.attacked_squares(enemy)
        for pos in positions:
            if pos in attacked:
                return False
        return True
    
    def check_if_king_checked(self):
        self.checking.clear()
        for king in self.all_kings:
            for piece in self.matrix.values():
                if piece.team in (1, 2, 3, 4) and piece.team != king.team and piece.ID != 6:
                    for move in piece.get_move():
                        if move['type'] == 'move&kill' and (king.col, king.row) == (move['locate'][2], move['locate'][3]):
                            self.checking.append(king)
    
    def check_if_end(self):
        for i in self.all_kings:
            if (not i.get_move()) and (i in self.checking):
                print(f'end_of_team: {i.team}')
                self.cleared_teams.append(i.team)
                self.all_kings.remove(i)
                self.render_killed.append(i)
    
    def _stupid_move_warning(self, piece):
        time.sleep(0.5)
        for i in range(7):
            chess_sound.sound_effect(5)
            self.afair = piece
            time.sleep(0.1)
            self.afair = None
            time.sleep(1)

    def check_if_safe_move(self):
        self.check_if_king_checked()
        turn = self.turn
        if not self.checking:
            return True
        else:
            for k in self.checking:
                if k.team == turn:
                    threading.Thread(target=self._stupid_move_warning, args=(k,)).start()
                    print(self.history)
                    self.undo_chessboard()
                    return False
            return True

    # --- move managers ---
    def move_piece(self, x1, y1, x2, y2, x3=None, y3=None, log_history=True, safe_move=True, change_turn=True):
        piece = self.get_piece_at(x1, y1)
        if piece.team == 0:
            return
        killed_piece = None
        chess_sound.sound_effect(1)

        if x3 is not None and y3 is not None:
            killed_piece_obj = self.get_piece_at(x3, y3)
            if killed_piece_obj.team != 0:
                killed_piece = killed_piece_obj
                self.killed.append(killed_piece)
        
        piece.moved += 1
        try:
            dest = self.get_piece_at(x2, y2)
            if (dest.team, dest.ID) != (0, 1):
                self.matrix[(x2, y2)] = piece
                self.matrix[(x1, y1)] = Piece(self, 0, 0, x1, y1, self.team_pov)
                if killed_piece is not None:
                    if (x3, y3) != (x2, y2):
                        self.matrix[(x3, y3)] = self.EMPTY_PIECE

                piece.last_move = (x2, y2)
                piece.col = x2
                piece.row = y2
                piece.x, piece.y = board_to_world(x2, y2)
                piece.s_vector = (abs(x1 - x2), abs(y1 - y2))
                if log_history:
                    if killed_piece is not None:
                        self.history.append({
                            'locate': (x1, y1, x2, y2, x3, y3),
                            'type': 'move&kill',
                            'piece': killed_piece
                        })
                    else:
                        self.history.append({
                            'locate': (x1, y1, x2, y2, None, None),
                            'type': 'simple_move',
                            'piece': None
                        })


                self.check_if_king_checked()
        except Exception:
            pass
        if safe_move:
            if self.check_if_safe_move():
                if change_turn:
                    self.next_turn()
                self.selected_piece = None


    def undo_chessboard(self):
        def undo_data(board, previous):
            older_previous = board.history[-2] if len(board.history) > 1 else previous
            piece = board.get_piece_at(previous['locate'][0], previous['locate'][1])
            if piece.team in (1, 2, 3, 4):
                piece.moved -= 2 if piece.moved >= 2 else 1
            if older_previous and len(older_previous['locate']) >= 4:
                x1, y1, x2, y2 = older_previous['locate'][:4]
                piece.s_vector = (abs(x2 - x1), abs(y2 - y1))
            else:
                piece.s_vector = (0, 0)

        if len(self.history) == 0:
            return

        chess_sound.sound_effect(1)
        previous = self.history[-1]
        try:
            if previous['type'] == 'simple_move':
                x1, y1, x2, y2, _, _ = previous['locate']
                self.move_piece(x2, y2, x1, y1, log_history=False, safe_move=False)
                undo_data(self, previous)

            elif previous['type'] == 'move&kill':
                x1, y1, x2, y2, x3, y3 = previous['locate']
                piece = self.get_piece_at(x2, y2)

                # trả quân chủ động về vị trí cũ
                self.matrix[(x1, y1)] = piece
                self.matrix[(x2, y2)] = Piece(self, 0, 0, x2, y2, self.team_pov)
                piece.col, piece.row = x1, y1
                piece.x, piece.y = board_to_world(x1, y1)

                # hồi sinh quân bị ăn
                snap = previous['piece']
                if snap is not None:
                    revived = snap
                    revived.col, revived.row = x3, y3
                    revived.x, revived.y = board_to_world(x3, y3)
                    self.matrix[(x3, y3)] = revived

                    if revived.ID == 6:
                        self.add_king(revived)
                    if revived in self.killed:
                        self.killed.remove(revived)

                    print(f"reborn: {revived.ID} team {revived.team} at ({x3},{y3})")

                undo_data(self, previous)

            elif previous['type'] == 'castling':
                orx, ory, rx, ry, okx, oky, kx, ky = previous['locate']
                self.move_piece(rx, ry, orx, ory, change_turn=False, safe_move=False, log_history=False)
                self.move_piece(kx, ky, okx, oky, safe_move=False, log_history=False)
                undo_data(self, previous)

            # cuối cùng pop history
            self.history.pop()
            self.check_if_king_checked()
        except Exception as e:
            print("undo error:", e)
                      

    def clear_moves(self):
        self.move_dots = []
        self.kill_dots = []
        self.castling = None
        self.selected_piece = None
        for piece in self.matrix.values():
            piece.move_loader = False

    def start_castling(self):
        if self.castling:
            i = self.castling
            self.move_piece(i[0], i[1], i[2], i[3], log_history=False, change_turn=False, safe_move=False)
            self.move_piece(i[4], i[5], i[6], i[7], log_history=False, change_turn=False, safe_move=False)
            self.history.append({'locate': i, 'type': 'castling', 'piece': None})
            self.castling = None
            self.next_turn()        

    def load_new_move(self, moves, origin_piece=None):
        self.move_dots, self.kill_dots = [], []
        for move in moves:
            
            if move['type'] == 'simple_move':
                nx, ny = move['locate']
                dot = Piece(self, 2, -1, nx, ny, self.team_pov)
                if origin_piece is not None:
                    dot.add_moveable_obj(origin_piece)
                    self.move_obj = Piece(self, 1, -1, origin_piece.x, origin_piece.y, self.team_pov)
                self.move_dots.append(dot)
                
            elif move['type'] == 'move&kill':
                nx, ny, kx, ky = move['locate']
                dot = Piece(self, 3, -1, nx, ny, self.team_pov)
                if origin_piece is not None:
                    dot.add_moveable_obj(origin_piece)
                target_piece = self.get_piece_at(kx, ky)
                dot.add_target(target_piece)   # <--- quan trọng
                kill_obj = Piece(self, 4, -1, kx, ky, self.team_pov)
                self.kill_dots.append((dot, kill_obj))

                
            elif move['type'] == 'castling':
                rx, ry, nrx, nry, kx, ky, nkx, nky = move['locate']
                self.castling = (rx, ry, nrx, nry, kx, ky, nkx, nky)
                dot = Piece(self, 6, -1, nkx, nky, self.team_pov)
                self.move_dots.append(dot)
            
            elif self.upgrade_rule and move['type'] == 'upgrade':
                nx, ny = move['locate']
                dot = Piece(self, 13, -1, nx, ny, self.team_pov)
                dot.add_moveable_obj(origin_piece)
                dot.is_piece_selection_dot = False   # dot trigger
                self.move_dots.append(dot)


# --- render modules---

    def render_upgrade_ui(self, surface, cam_x, cam_y, zoom):
        if not getattr(self, "upgrade_ui_open", False):
            return
        pawn = self.upgrading_pawn
        if pawn is None:
            return

        start_x, start_y = pawn.col, pawn.row
        for i, choice_id in enumerate(self.upgrade_choices):
            nx, ny = start_x + (i - len(self.upgrade_choices)//2), start_y
            dot = Piece(self, 13, -1, nx, ny, self.team_pov)
            dot.is_piece_selection_dot = True
            dot.upgradeable_ID = choice_id
            dot.add_moveable_obj(pawn)

            # set hình ảnh theo quân cờ thật
            image_path = chess_pieces.get_path(choice_id, pawn.team)
            if image_path:
                dot.original_image = pygame.image.load(image_path).convert_alpha()
                dot.width, dot.height = dot.original_image.get_size()

            self.move_dots.append(dot)
            dot.draw(surface, cam_x, cam_y, zoom)



    def render_piece(self, surface, cam_x, cam_y, zoom):
        if self.checking:
            self.king_check_render(surface, cam_x, cam_y, zoom)
        if self.afair:
            self.stupid_move_warning_render(surface, cam_x, cam_y, zoom, self.afair)
        for piece in self.matrix.values():
            if piece.original_image:
                if not (piece is self.afair or piece in self.checking):
                    piece.draw(surface, cam_x, cam_y, zoom)

    def render_moves(self, surface, cam_x, cam_y, zoom):
        if self.move_obj is not None:
            self.move_obj.draw(surface, cam_x, cam_y, zoom)
        for i in self.move_dots:
            i.draw(surface, cam_x, cam_y, zoom)
        for dot, kill_obj in self.kill_dots:
            dot.draw(surface, cam_x, cam_y, zoom)
            kill_obj.draw(surface, cam_x, cam_y, zoom)
        if self.castling:
            self.castling_render(surface, cam_x, cam_y, zoom)
        
    def king_check_render(self, surface, cam_x, cam_y, zoom):
        for king in self.checking:
            check_dot = Piece(self, 5, -1, king.col, king.row, self.team_pov)
            check_dot.draw(surface, cam_x, cam_y, zoom)
            king.draw(surface, cam_x + random.randint(-3, 3), cam_y + random.randint(-3, 3), zoom)
    
    def castling_render(self, surface, cam_x, cam_y, zoom):
        nkx, nky = self.castling[6], self.castling[7]
        if self.turn in (1, 2):
            castling_dot = Piece(self, 6, -1, nkx, nky, self.team_pov)
        else:
            castling_dot = Piece(self, 7, -1, nkx, nky, self.team_pov)
        castling_dot.draw(surface, cam_x, cam_y, zoom)
    
    def stupid_move_warning_render(self, surface, cam_x, cam_y, zoom, piece):
        def render_afair(surface, cam_x, cam_y, zoom, piece):
            dot = Piece(self, 8, -1, piece.col, piece.row, self.team_pov)
            dot.draw(surface, cam_x, cam_y, zoom)
        
        for i in self.all_kings:
            if i.team == piece.team:
                i.draw(surface, cam_x, cam_y + 3, zoom)
                threading.Thread(target=render_afair, args=(surface, cam_x, cam_y, zoom, piece, )).start()
                
                
        
# ========
#    UI
# ========

def draw_board(surface, cam_x, cam_y, zoom):
    colors = [(240, 217, 181), (181, 136, 99)]
    for row in range(8):
        for col in range(8):
            color = colors[(row + col) % 2]
            x, y = board_to_world(col, row)
            draw_x, draw_y = world_to_screen(x, y, cam_x, cam_y, zoom)
            rect = pygame.Rect(
                draw_x - CELL_SIZE * zoom / 2,
                draw_y - CELL_SIZE * zoom / 2,
                CELL_SIZE * zoom,
                CELL_SIZE * zoom,
            )
            pygame.draw.rect(surface, color, rect)

# ================================
#  Game loop for 1 ChessBoard
# ================================

def run_chess_game(chessboard):
    global screen, WIDTH, HEIGHT
    pygame.display.set_caption("Chess")
    cam_x, cam_y = 0, 0  # camera world-space
    zoom = 1.5

    dragging = False
    last_mouse_pos = (0, 0)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); raise SystemExit
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_x, mouse_y = event.pos
                    game_x = (mouse_x - WIDTH // 2) / zoom + cam_x
                    game_y = (mouse_y - HEIGHT // 2) / zoom + cam_y
                    col, row = world_to_board(game_x, game_y)
                    piece = chessboard.get_piece_at(col, row)
                    if piece:
                        piece.is_clicked(event.pos, cam_x, cam_y, zoom)
                    for dot in chessboard.move_dots:
                        dot.is_clicked(event.pos, cam_x, cam_y, zoom)
                    for dot, target in chessboard.kill_dots:
                        dot.is_clicked(event.pos, cam_x, cam_y, zoom)
                        target.is_clicked(event.pos, cam_x, cam_y, zoom)
                elif event.button == 3:
                    dragging = True
                    last_mouse_pos = event.pos
                elif event.button == 4:
                    mouse_x, mouse_y = event.pos
                    world_x = (mouse_x - WIDTH // 2) / zoom + cam_x
                    world_y = (mouse_y - HEIGHT // 2) / zoom + cam_y
                    new_zoom = min(zoom + 0.1, 5)
                    cam_x = world_x - (mouse_x - WIDTH // 2) / new_zoom
                    cam_y = world_y - (mouse_y - HEIGHT // 2) / new_zoom
                    zoom = new_zoom
                elif event.button == 5:
                    mouse_x, mouse_y = event.pos
                    world_x = (mouse_x - WIDTH // 2) / zoom + cam_x
                    world_y = (mouse_y - HEIGHT // 2) / zoom + cam_y
                    new_zoom = max(zoom - 0.1, 0.1)
                    cam_x = world_x - (mouse_x - WIDTH // 2) / new_zoom
                    cam_y = world_y - (mouse_y - HEIGHT // 2) / new_zoom
                    zoom = new_zoom
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 3:
                    dragging = False
            elif event.type == pygame.MOUSEMOTION and dragging:
                dx = (event.pos[0] - last_mouse_pos[0]) / zoom
                dy = (event.pos[1] - last_mouse_pos[1]) / zoom
                cam_x -= dx
                cam_y -= dy
                last_mouse_pos = event.pos

        screen.fill((240, 240, 240))
        draw_board(screen, cam_x, cam_y, zoom)
        chessboard.render_moves(screen, cam_x, cam_y, zoom)
        chessboard.render_piece(screen, cam_x, cam_y, zoom)
        chessboard.render_upgrade_ui(screen, cam_x, cam_y, zoom)
        pygame.display.flip()

# =========================
#  MAIN: tạo NHIỀU bàn cờ được (mỗi lần gọi run_chess_game cho 1 bàn)
# =========================

os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"  # ẩn banner pygame
pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 800, 800
CELL_SIZE = 500 / 8
screen = pygame.display.set_mode((WIDTH, HEIGHT))

if __name__ == "__main__":
    pov = 1
    game_setting = {'map': 'normal'}

    # tạo 1 board
    chessboard = ChessBoard(game_setting, pov)

    normal_team = [2, 3, 4, 5, 6, 4, 3, 2]
    for i in range(0, 8):
        chessboard.add_piece(Piece(chessboard, normal_team[i], 1, i, 0, pov))
        chessboard.add_piece(Piece(chessboard, normal_team[i], 2, i, 7, pov))
#         chessboard.add_piece(Piece(chessboard, 1, 6, i, i, pov))    
#         chessboard.add_piece(Piece(chessboard, 1, 0, i, 7-i, pov))
    run_chess_game(chessboard)