#chess_maps.py

# chess_maps.py
def get_map(board_type, air_piece):
    matrix = {}
    if isinstance(board_type, str):
        if board_type == 'normal':
            for i in range(8):
                for j in range(8):
                    matrix[(i, j)] = air_piece
            l_row = 8
            l_col = 8
        elif board_type == 'empty':
            matrix = {}
            l_row = 0
            l_col = 0
    elif isinstance(board_type, int):
        size = board_type
        for i in range(size):
            for j in range(size):
                matrix[(i, j)] = air_piece
        l_row = size
        l_col = size
    else:
        matrix = {}
        l_row = l_col = 0

    return matrix, l_row, l_col
