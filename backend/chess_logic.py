# Initial board setup: 8x8 chessboard with pieces in their standard positions
board = [
    ['br', '.', '.', 'br', '.', '.', 'bk', '.'],  # black pieces
    ['.', 'bp', '.', '.', '.', 'bp', 'bp', 'bp'],
    ['bp' , '.' , '.' , '.' , '.' , 'bn' , '.' , '.' ],
    ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.' ],
    ['.' , '.' , '.' , '.' , 'wp' , '.' , 'bb' , '.' ],
    ['.' , 'wp' , '.' , '.' , 'wb' , '.' , '.' , '.' ],
    ['wp', 'wq', '.', '.', '.', 'wp', 'wp', 'wp'],
    ['.', 'wn', 'wb', 'bk', 'bb', '.', 'wk', '.']   # white pieces
]

# White starts
turn = 'w'  # Track current turn: 'w' for white, 'b' for black
en_passant = None  # Track en passant square

# Track castling rights
castle = {
    'white': {
        'king': board[7][4] == 'wk',
        'leftRook': board[7][7] == 'wr',
        'rightRook': board[7][0] == 'wr',
    },
    'black': {
        'king': board[0][4] == 'bk',
        'leftRook': board[0][7] == 'br',
        'rightRook': board[0][0] == 'br',
    }
}

# Apply a move and update board state
def make_move(move):
    global board, turn, en_passant, castle

    # Handle special move types
    if move['type'] == 'enpassant':
        board[en_passant['row']][en_passant['col']] = '.'  # Remove captured pawn
    elif move['type'] == 'rightCastle':
        board[move['from']['row']][5] = f"{turn}r"  # Move rook during right castle
        board[move['from']['row']][7] = '.'        # Remove rook from original square
    elif move['type'] == 'leftCastle':
        board[move['from']['row']][3] = f"{turn}r"  # Move rook during left castle
        board[move['from']['row']][0] = '.'         # Remove rook from original square
    elif move['type'] == 'double':
        en_passant = {'row': move['to']['row'], 'col': move['to']['col']}  # Track double pawn move
    else:
        en_passant = None  # Reset en passant

    # Determine color for castling rights
    color = 'white' if turn == 'w' else 'black'

    # Update castling rights if king or rook moves
    if move['piece'] == 'k':
        castle[color]['king'] = False
    if move['piece'] == 'r':
        if move['from']['col'] == 0:
            castle[color]['leftRook'] = False
        elif move['from']['col'] == 7:
            castle[color]['rightRook'] = False

    # Move piece on board
    board[move['to']['row']][move['to']['col']] = f"{turn}{move['piece']}"
    board[move['from']['row']][move['from']['col']] = '.'

    # Switch turn
    turn = 'b' if turn == 'w' else 'w'
    return check_game_status(turn)

# Get all legal moves for a piece at given square
def get_moves(square,color):
    # Not player's turn
    #if board[square['row']][square['col']][0] != turn:
     #   return []

    moves_piece = []

    piece_type = board[square['row']][square['col']][1]
    
    if piece_type == 'p':
        moves_piece = pawn_moves(square, color)
    elif piece_type == 'r':
        moves_piece = rook_moves(square, color)
    elif piece_type == 'n':
        moves_piece = knight_moves(square, color)
    elif piece_type == 'b':
        moves_piece = bishop_moves(square, color)
    elif piece_type == 'q':
        moves_piece = queen_moves(square, color)
    elif piece_type == 'k':
        moves_piece = king_moves(square, color)
        # Add castle moves
        moves_piece.extend(get_castle_move(square, color))

    # Filter moves leaving king safe
    return get_safe_moves(moves_piece, color)

def get_all_moves(color):
    all_moves = [] 
    for i in range(8):
        for j in range(8):
            if board[i][j] != '.' and board[i][j][0] == color :
                all_moves.extend(get_moves({'row': i , 'col': j},color))
    
    return all_moves

# Pawn movement rules
def pawn_moves(square, color):
    possible_moves = []
    direction = -1 if color == 'w' else 1
    new_row = square['row'] + direction

    # Normal move forward
    if 0 <= new_row <= 7 and board[new_row][square['col']] == '.':
        possible_moves.append({
            'piece': 'p',
            'from': {'row': square['row'], 'col': square['col']},
            'to':   {'row': new_row, 'col': square['col']},
            'type': 'normal'
        })

        # Promotion check
        if new_row == 0 or new_row == 7:
            possible_moves[-1]['type'] = 'promotion'

        # Double move from starting row
        if (square['row'] == 6 and color == 'w') or (square['row'] == 1 and color == 'b'):
            if board[new_row + direction][square['col']] == '.':
                possible_moves.append({
                    'piece': 'p',
                    'from': {'row': square['row'], 'col': square['col']},
                    'to':   {'row': new_row + direction, 'col': square['col']},
                    'type': 'double'
                })

    # Capture diagonally
    attack_positions = [
        {'row': new_row, 'col': square['col'] - 1},
        {'row': new_row, 'col': square['col'] + 1}
    ]

    for p in attack_positions:
        if 0 <= p['row'] <= 7 and 0 <= p['col'] <= 7:
            # Normal capture
            if board[p['row']][p['col']] != '.' and board[p['row']][p['col']][0] != turn:
                possible_moves.append({
                    'piece': 'p',
                    'from': {'row': square['row'], 'col': square['col']},
                    'to':   {'row': p['row'], 'col': p['col']},
                    'type': 'capture'
                })
                if p['row'] == 0 or p['row'] == 7:
                    possible_moves[-1]['type'] = 'promotion'

            # En passant capture
            if en_passant and en_passant['row'] == square['row'] and en_passant['col'] == p['col']:
                possible_moves.append({
                    'piece': 'p',
                    'from': {'row': square['row'], 'col': square['col']},
                    'to':   {'row': p['row'], 'col': p['col']},
                    'type': 'enpassant'
                })

    return possible_moves

# Knight moves (L-shape)
def knight_moves(square, color):
    possible_moves = []
    directions = [
        {'row': 2, 'col': -1}, {'row': 2, 'col': 1},
        {'row': 1, 'col': -2}, {'row': 1, 'col': 2},
        {'row': -1, 'col': -2}, {'row': -1, 'col': 2},
        {'row': -2, 'col': -1}, {'row': -2, 'col': 1},
    ]

    for dir in directions:
        new_row = square['row'] + dir['row']
        new_col = square['col'] + dir['col']

        if 0 <= new_row <= 7 and 0 <= new_col <= 7:
            if board[new_row][new_col] == '.' or board[new_row][new_col][0] != color:
                possible_moves.append({
                    'piece': 'n',
                    'from': {'row': square['row'], 'col': square['col']},
                    'to':   {'row': new_row, 'col': new_col},
                    'type': 'capture' if board[new_row][new_col] != '.' else 'normal'
                })

    return possible_moves

# Bishop moves (diagonal)
def bishop_moves(square, color):
    bishop_dirs = [
        {'row': 1, 'col': 1},
        {'row': 1, 'col': -1},
        {'row': -1, 'col': 1},
        {'row': -1, 'col': -1}
    ]
    return generate_moves_in_direction('b', square, bishop_dirs, color)

# Rook moves (straight lines)
def rook_moves(square, color):
    rook_dirs = [
        {'row': 1, 'col': 0},
        {'row': -1, 'col': 0},
        {'row': 0, 'col': 1},
        {'row': 0, 'col': -1}
    ]
    return generate_moves_in_direction('r', square, rook_dirs, color)

# Queen moves (rook + bishop combined)
def queen_moves(square, color):
    queen_dirs = [
        {'row': 1, 'col': 0}, {'row': -1, 'col': 0},
        {'row': 0, 'col': 1}, {'row': 0, 'col': -1},
        {'row': 1, 'col': 1}, {'row': 1, 'col': -1},
        {'row': -1, 'col': 1}, {'row': -1, 'col': -1}
    ]
    return generate_moves_in_direction('q', square, queen_dirs, color)

# Generate moves in straight lines until blocked (used by rook, bishop, queen)
def generate_moves_in_direction(piece, square, directions, color):
    possible_moves = []

    for dir in directions:
        i = 1
        while True:
            new_row = square['row'] + dir['row'] * i
            new_col = square['col'] + dir['col'] * i

            if new_row < 0 or new_row > 7 or new_col < 0 or new_col > 7:
                break

            target = board[new_row][new_col]

            if target == '.':
                possible_moves.append({
                    'piece': piece,
                    'from': {'row': square['row'], 'col': square['col']},
                    'to': {'row': new_row, 'col': new_col},
                    'type': "normal"
                })
            elif target[0] != color:
                possible_moves.append({
                    'piece': piece,
                    'from': {'row': square['row'], 'col': square['col']},
                    'to': {'row': new_row, 'col': new_col},
                    'type': "capture"
                })
                break
            else:  # blocked by own piece
                break
            i += 1

    return possible_moves

# King moves (1 square in any direction)
def king_moves(square, color):
    possible_moves = []
    directions = [
        {'row': 1, 'col': 0}, {'row': -1, 'col': 0},
        {'row': 0, 'col': 1}, {'row': 0, 'col': -1},
        {'row': 1, 'col': 1}, {'row': 1, 'col': -1},
        {'row': -1, 'col': 1}, {'row': -1, 'col': -1}
    ]

    for dir in directions:
        new_row = square['row'] + dir['row']
        new_col = square['col'] + dir['col']

        if new_row < 0 or new_row > 7 or new_col < 0 or new_col > 7:
            continue

        target = board[new_row][new_col]

        if target == '.' or target[0] != color:
            possible_moves.append({
                'piece': 'k',
                'from': {'row': square['row'], 'col': square['col']},
                'to': {'row': new_row, 'col': new_col},
                'type': "capture" if target != '.' else "normal"
            })
    return possible_moves

# Castle logic
def get_castle_move(square, color):
    possible_moves = []
    color_name = 'white' if color == 'w' else 'black'
    enemy = 'b' if color_name == 'white' else 'w'

    if castle[color_name]['king']:
        # Right-side castle
        if castle[color_name]['rightRook']:
            path_clear = True
            for i in range(5, 7):
                if not is_safe_square({'row': square['row'], 'col': i}, enemy) or board[square['row']][i] != '.':
                    path_clear = False
                    break
            if path_clear:
                possible_moves.append({
                    'piece': 'k',
                    'from': {'row': square['row'], 'col': square['col']},
                    'to': {'row': square['row'], 'col': 6},
                    'type': "rightCastle"
                })

        # Left-side castle
        if castle[color_name]['leftRook']:
            path_clear = True
            for i in range(1, 4):
                if not is_safe_square({'row': square['row'], 'col': i}, enemy) or board[square['row']][i] != '.':
                    path_clear = False
                    break
            if path_clear:
                possible_moves.append({
                    'piece': 'k',
                    'from': {'row': square['row'], 'col': square['col']},
                    'to': {'row': square['row'], 'col': 2},
                    'type': "leftCastle"
                })

    return possible_moves

# Check if king is in check
def is_in_check(color=None):
    global turn
    if color is None:
        color = turn

    king_pos = find_king(color)
    if not king_pos:
        return False

    enemy = 'b' if color == 'w' else 'w'
    return not is_safe_square(king_pos, enemy)

# Check if a square is safe from enemy attacks
def is_safe_square(square, color):
    for i in range(8):
        for j in range(8):
            p = board[i][j]
            if p == '.' or p[0] != color:
                continue

            sqr = {'row': i, 'col': j}
            moves_piece = []

            if p[1] == 'p':
                moves_piece = pawn_attack_moves(sqr, color)
            elif p[1] == 'r':
                moves_piece = rook_moves(sqr, color)
            elif p[1] == 'n':
                moves_piece = knight_moves(sqr, color)
            elif p[1] == 'b':
                moves_piece = bishop_moves(sqr, color)
            elif p[1] == 'q':
                moves_piece = queen_moves(sqr, color)
            elif p[1] == 'k':
                moves_piece = king_moves(sqr, color)

            for mov in moves_piece:
                if mov['to']['row'] == square['row'] and mov['to']['col'] == square['col']:
                    return False
    return True

# Apply a move and return captured piece
def apply_move(move):
    captured = board[move['to']['row']][move['to']['col']]
    board[move['to']['row']][move['to']['col']] = board[move['from']['row']][move['from']['col']]
    board[move['from']['row']][move['from']['col']] = '.'
    return captured

# Undo a move using captured piece
def undo_move(move, captured):
    board[move['from']['row']][move['from']['col']] = board[move['to']['row']][move['to']['col']]
    board[move['to']['row']][move['to']['col']] = captured

# Filter moves that leave king safe
def get_safe_moves(moves, color):
    safe_moves = []
    for move in moves:
        captured = apply_move(move)
        if not is_in_check(color):
            safe_moves.append(move)
        undo_move(move, captured)
    return safe_moves

# Find king's position
def find_king(color):
    for i in range(8):
        for j in range(8):
            if board[i][j] == color + 'k':
                return {'row': i, 'col': j}
    return None

# Generate pawn attack moves (used for check detection)
def pawn_attack_moves(square, color):
    direction = -1 if color == 'w' else 1
    attack_squares = []
    left = square['col'] - 1
    right = square['col'] + 1
    new_row = square['row'] + direction

    if 0 <= new_row <= 7:
        if left >= 0:
            attack_squares.append({
                'from': {'row': square['row'], 'col': square['col']},
                'to': {'row': new_row, 'col': left},
                'type': 'capture'
            })
        if right <= 7:
            attack_squares.append({
                'from': {'row': square['row'], 'col': square['col']},
                'to': {'row': new_row, 'col': right},
                'type': 'capture'
            })
    return attack_squares

# Check the game status for the given color
def check_game_status(color):
    # Get all possible moves for the given color
    moves = get_all_moves(color)
    # If there are no legal moves
    if not moves:
        if is_in_check(color):
            # If yes, it's checkmate. The opponent wins.
            return {"status": "checkmate", "winner": "w" if color == "b" else "b"}
        else:
            # If not, it's a stalemate (no legal moves but not in check)
            return {"status": "stalemate"}
    # If not enough pieces to checkmate
    if is_insufficient_material():
        return {"status": "drawn"}
    # Game is still ongoing
    return {"status": "continuing"}

    
def is_insufficient_material():
    pieces = []      # list to store non-king pieces
    bishop_positions = []   # list to store coordinates of bishops

    for row in range(8):
        for col in range(8):
            p = board[row][col]
            if p != '.':
                if p[1] != 'k':          # ignore kings
                    pieces.append(p)
                    if p[1] == 'b':
                        bishop_positions.append((row, col))  # store position of bishops

    if not pieces:
        return True   # only kings left → draw

    elif len(pieces) == 1 and pieces[0][1] in ('b', 'n'):
        return True   # only one minor piece (bishop or knight) → draw

    elif len(pieces) == 2:
        p1, p2 = pieces[0], pieces[1]
        # two bishops of the same player
        if p1[1] == p2[1] == 'b':
            if p1[0] == p2[0] :
                c1, c2 = bishop_positions[0], bishop_positions[1]
                color1 = (c1[0] + c1[1]) % 2  # square color (0=black,1=white)
                color2 = (c2[0] + c2[1]) % 2
                if color1 == color2:
                    return True   # bishops on same-color squares → draw
                else:
                    return False  # bishops on different-color squares → mate possible
            else :
                return True

        # two knights of different players
        elif p1[1] == p2[1] == 'n' and p1[0] != p2[0]:
            return True   # knight vs knight → draw

        # knight vs bishop
        elif (p1[1], p2[1]) in [('n', 'b'), ('b', 'n')] and p1[0] != p2[0]:
            return True   # knight vs bishop → draw

        else:
            return False  # any other two-piece combination may allow mate

    else:
        return False  # more than 2 pieces → insufficient material not guaranteed
    
def undo_move_make(move, captured, prev_turn, prev_en_passant, prev_castle):
    global board, turn, en_passant, castle

    # Restore piece positions
    board[move['from']['row']][move['from']['col']] = f"{prev_turn}{move['piece']}"
    board[move['to']['row']][move['to']['col']] = captured

    # Undo special moves
    if move['type'] == 'enpassant':
        if prev_turn == 'w':
            board[move['to']['row']+1][move['to']['col']] = 'bp'  # restore captured pawn
        else:
            board[move['to']['row']-1][move['to']['col']] = 'wp'
    elif move['type'] == 'rightCastle':
        row = move['from']['row']
        board[row][7] = board[row][5]  # move rook back
        board[row][5] = '.'
    elif move['type'] == 'leftCastle':
        row = move['from']['row']
        board[row][0] = board[row][3]  # move rook back
        board[row][3] = '.'

    # Restore global states
    turn = prev_turn
    en_passant = prev_en_passant
    castle = prev_castle


