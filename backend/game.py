import copy

class GameState :
    
    def __init__(self):
        self.board = [
            ['br', 'bn', 'bb', 'bq', 'bk', 'bb', 'bn', 'br'],  # black pieces
            ['bp', 'bp', 'bp', 'bp', 'bp', 'bp', 'bp', 'bp'],
            ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.' ],
            ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.' ],
            ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.' ],
            ['.' , '.' , '.' , '.' , '.' , '.' , '.' , '.' ],
            ['wp', 'wp', 'wp', 'wp', 'wp', 'wp', 'wp', 'wp'],
            ['wr', 'wn', 'wb', 'wq', 'wk', 'wb', 'wn', 'wr']   # white pieces
        ]
        self.turn = 'w'
        self.enpassant = None
        self.castle = (True, True, True, True) # (white K, white Q, black K, black Q)
        self.white_king = (7,4)
        self.black_king = (0,4)
        self.status ="ongoing"
        self.moves_log=[]

    # Move / Undo
    def make_move(self, move): ...
    def undo_move(self, move, move_info): ...
    
    # Moves generation
    def get_moves(self, square, color): ...
    def get_all_moves(self, color): ...
    def get_safe_moves(self, moves, color): ...
    def generate_moves_in_direction(self, piece, square, directions, color): ...

    # Piece moves
    def pawn_moves(self, square, color): ...
    def knight_moves(self, square, color): ...
    def bishop_moves(self, square, color): ...
    def rook_moves(self, square, color): ...
    def queen_moves(self, square, color): ...
    def king_moves(self, square, color): ...
    def get_castle_moves(self, square, color): ...

     # Check / Status
    def is_in_check(self, color=None): ...
    def is_safe_square(self, square, color): ...
    def find_king(self, color): ...
    def pawn_attack_moves(self, square, color): ...
    def check_game_status(self, color): ...
    def is_insufficient_material(self): ...
    #helper functions for move application and undoing 
    def apply_move(self, move, color): ...
    def remove_move(self, move, move_state, color): ...

    # Apply a move and update board state
    def make_move(self, move):
        old_enpassant = copy.deepcopy(self.enpassant)
        old_castle = self.castle
        old_status = self.status
        old_white_king = self.white_king
        old_black_king = self.black_king


        # Handle special move types
        if move['type'] == 'enpassant':
            self.board[self.enpassant['row']][self.enpassant['col']] = '.'  # Remove captured pawn

        elif move['type'] == 'castleK':
            self.board[move['from']['row']][5] = f"{self.turn}r"  # Move rook during right castle
            self.board[move['from']['row']][7] = '.'        # Remove rook from original square

        elif move['type'] == 'castleQ':
            self.board[move['from']['row']][3] = f"{self.turn}r"  # Move rook during left castle
            self.board[move['from']['row']][0] = '.'         # Remove rook from original square
            
        elif move['type'] == 'double':
            self.enpassant = {'row': move['to']['row'], 'col': move['to']['col']}  # Track double pawn move
            
        else:
            self.enpassant = None  # Reset en passant

         # Move piece on board
        captured = self.board[move['to']['row']][move['to']['col']]
        self.board[move['to']['row']][move['to']['col']] = f"{self.turn}{move['piece']}"
        self.board[move['from']['row']][move['from']['col']] = '.'

        # Update castling rights if king or rook moves
        wK, wQ, bK, bQ = self.castle
        if move['piece'] == 'k':
            if self.turn == 'w':
                wK = wQ = False
                self.white_king= (move['to']['row'],move['to']['col'])

            else:
                bK = bQ = False
                self.black_king= (move['to']['row'],move['to']['col']) 

        if move['piece'] == 'r':
            if move['from']['col'] == 0:
                if self.turn == 'w':
                    wQ = False
                else:
                    bQ = False
            elif move['from']['col'] == 7:
                if self.turn == 'w':
                    wK = False
                else:
                    bK = False
        if(captured != '.' and captured[1] == 'r' ):
            if( move['to']['col'] == 0):
                if captured[0] == 'w':
                    wQ = False
                else:
                    bQ = False
            elif(move['to']['col'] == 7):
                if captured[0] == 'w':
                    wK = False
                else:
                    bK = False
        
        self.castle = (wK, wQ, bK, bQ)

        # Switch turn
        self.turn = 'b' if self.turn == 'w' else 'w'
        #  Add the move to the move history
        self.moves_log.append(move)
        # Update game status for side to move
        self.status = self.check_game_status(self.turn)
        return {
            'captured': captured,
            'enpassant': old_enpassant,
            'castle': old_castle,
            'status': old_status,
            'white_king': old_white_king,
            'black_king': old_black_king
        }
    
    def undo_move(self, move_info):
        # Switch turn back
        move = self.moves_log.pop()

        self.turn = 'b' if self.turn == 'w' else 'w'  #


        self.board[move['from']['row']][move['from']['col']] = f"{self.turn}{move['piece']}"
        self.board[move['to']['row']][move['to']['col']] = move_info['captured']

        # Undo special moves
        if move['type'] == 'enpassant':
            if self.turn == 'w':
                self.board[move['to']['row']+1][move['to']['col']] = 'bp'
            else:
                self.board[move['to']['row']-1][move['to']['col']] = 'wp'

        elif move['type'] == 'castleK':
            row = move['from']['row']
            self.board[row][7] = self.board[row][5]  # move rook back
            self.board[row][5] = '.'

        elif move['type'] == 'castleQ':
            row = move['from']['row']
            self.board[row][0] = self.board[row][3]  # move rook back
            self.board[row][3] = '.'
        elif move['type'] == 'promotion':
            self.board[move['from']['row']][move['from']['col']] = f"{self.turn}p"  # demote back to pawn
             # Restore board
        
        

        # Restore en passant, castle rights, and status
        self.enpassant = move_info['enpassant']
        self.castle = move_info['castle']
        self.status = move_info['status']
        self.white_king= move_info['white_king']
        self.black_king= move_info['black_king']
        


    # Get all legal moves for a piece at given square
    def get_moves(self, square, color):
        # Not player's turn
        if self.board[square['row']][square['col']][0] != color:
            print("hhhhhh")
            return []

        moves_piece = []

        piece_type = self.board[square['row']][square['col']][1]
        
        if piece_type == 'p':
            moves_piece = self.pawn_moves(square, color)
        elif piece_type == 'r':
            moves_piece = self.rook_moves(square, color)
        elif piece_type == 'n':
            moves_piece = self.knight_moves(square, color)
        elif piece_type == 'b':
            moves_piece = self.bishop_moves(square, color)
        elif piece_type == 'q':
            moves_piece = self.queen_moves(square, color)
        elif piece_type == 'k':
            moves_piece = self.king_moves(square, color)
            # Add castle moves
            moves_piece.extend(self.get_castle_moves(square, color))

        # Filter moves leaving king safe
        return self.get_safe_moves(moves_piece, color)

    def get_all_moves(self, color):
        all_moves = [] 
        for i in range(8):
            for j in range(8):
                if self.board[i][j] != '.' and self.board[i][j][0] == color :
                    all_moves.extend(self.get_moves({'row': i , 'col': j},color))
        
        return all_moves

    # Pawn movement rules
    def pawn_moves(self, square, color):
        possible_moves = []
        direction = -1 if color == 'w' else 1
        new_row = square['row'] + direction

        # Normal move forward
        if 0 <= new_row <= 7 and self.board[new_row][square['col']] == '.':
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
                if self.board[new_row + direction][square['col']] == '.':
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
                if self.board[p['row']][p['col']] != '.' and self.board[p['row']][p['col']][0] != color:
                    possible_moves.append({
                        'piece': 'p',
                        'from': {'row': square['row'], 'col': square['col']},
                        'to':   {'row': p['row'], 'col': p['col']},
                        'type': 'capture'
                    })
                    if p['row'] == 0 or p['row'] == 7:
                        possible_moves[-1]['type'] = 'promotion'

                # En passant capture
                if self.enpassant and self.enpassant['row'] == square['row'] and self.enpassant['col'] == p['col']:
                    possible_moves.append({
                        'piece': 'p',
                        'from': {'row': square['row'], 'col': square['col']},
                        'to':   {'row': p['row'], 'col': p['col']},
                        'type': 'enpassant'
                    })

        return possible_moves

    # Knight moves (L-shape)
    def knight_moves(self, square, color):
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
                if self.board[new_row][new_col] == '.' or self.board[new_row][new_col][0] != color:
                    possible_moves.append({
                        'piece': 'n',
                        'from': {'row': square['row'], 'col': square['col']},
                        'to':   {'row': new_row, 'col': new_col},
                        'type': 'capture' if self.board[new_row][new_col] != '.' else 'normal'
                    })

        return possible_moves

    # Bishop moves (diagonal)
    def bishop_moves(self, square, color):
        bishop_dirs = [
            {'row': 1, 'col': 1},
            {'row': 1, 'col': -1},
            {'row': -1, 'col': 1},
            {'row': -1, 'col': -1}
        ]
        return self.generate_moves_in_direction('b', square, bishop_dirs, color)

    # Rook moves (straight lines)
    def rook_moves(self, square, color):
        rook_dirs = [
            {'row': 1, 'col': 0},
            {'row': -1, 'col': 0},
            {'row': 0, 'col': 1},
            {'row': 0, 'col': -1}
        ]
        return self.generate_moves_in_direction('r', square, rook_dirs, color)

    # Queen moves (rook + bishop combined)
    def queen_moves(self, square, color):
        queen_dirs = [
            {'row': 1, 'col': 0}, {'row': -1, 'col': 0},
            {'row': 0, 'col': 1}, {'row': 0, 'col': -1},
            {'row': 1, 'col': 1}, {'row': 1, 'col': -1},
            {'row': -1, 'col': 1}, {'row': -1, 'col': -1}
        ]
        return self.generate_moves_in_direction('q', square, queen_dirs, color)

    # Generate moves in straight lines until blocked (used by rook, bishop, queen)
    def generate_moves_in_direction(self, piece, square, directions, color):
        possible_moves = []

        for dir in directions:
            i = 1
            while True:
                new_row = square['row'] + dir['row'] * i
                new_col = square['col'] + dir['col'] * i

                if new_row < 0 or new_row > 7 or new_col < 0 or new_col > 7:
                    break

                target = self.board[new_row][new_col]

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
    def king_moves(self, square, color):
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

            target = self.board[new_row][new_col]

            if target == '.' or target[0] != color:
                possible_moves.append({
                    'piece': 'k',
                    'from': {'row': square['row'], 'col': square['col']},
                    'to': {'row': new_row, 'col': new_col},
                    'type': "capture" if target != '.' else "normal"
                })
        return possible_moves

    # Castle logic
    def get_castle_moves(self, square, color):
        possible_moves = []
        enemy = 'b' if color == 'w' else 'w'
        row = square['row']
        i=0 if color == 'w' else 2  # indice in self.castle tuple

        # King must still have castling rights
        if not ((self.castle[i] or self.castle[i+1])):
            return possible_moves
        
        # King must not be in check currently
        if self.is_in_check(color):
            return possible_moves

        # King-side castle (K)
        if self.castle[i]:
            path_clear = True
            for col in [5, 6]:
                if self.board[row][col] != '.' or self.is_square_attacked((row,col), enemy):
                    path_clear = False
                    break

            if path_clear:
                possible_moves.append({
                    'piece': 'k',
                    'from': square,
                    'to': {'row': row, 'col': 6},
                    'type': 'castleK'
                })

        # Queen-side castle (Q)
        if self.castle[i+1]:
            path_clear = True
            # King only needs d/c squares to be safe; b-file does not matter.
            for col in [2, 3]:
                if self.board[row][col] != '.' or self.is_square_attacked((row,col), enemy):
                    path_clear = False
                    break
            if path_clear and self.board[row][1] == '.':
                possible_moves.append({
                    'piece': 'k',
                    'from': square,
                    'to': {'row': row, 'col': 2},
                    'type': 'castleQ'
                })

        return possible_moves
    
     # Check if king is in check
    def is_in_check(self, color=None):
        if color is None:
            color = self.turn

        king_pos = self.find_king(color)
        if not king_pos:
            return False

        enemy = 'b' if color == 'w' else 'w'
        return self.is_square_attacked(king_pos, enemy)

    # Check if a square is safe from enemy attacks

    def is_square_attacked(self, square, enemy):

        r, c = square

        board = self.board

        # pawn attacks
        if enemy == "b":
            dirs = [(-1,-1), (-1,1)]
        else:
            dirs = [(1,-1), (1,1)]

        for dr,dc in dirs:
            nr, nc = r+dr, c+dc
            if 0<=nr<8 and 0<=nc<8:
                if board[nr][nc] == enemy+"p":
                    return True

        # knight attacks
        knight_moves = [(2,1),(2,-1),(-2,1),(-2,-1),(1,2),(1,-2),(-1,2),(-1,-2)]
        for dr,dc in knight_moves:
            nr, nc = r+dr, c+dc
            if 0<=nr<8 and 0<=nc<8:
                if board[nr][nc] == enemy+"n":
                    return True

        # bishop / queen diagonals
        diag_dirs = [(1,1),(1,-1),(-1,1),(-1,-1)]
        for dr,dc in diag_dirs:
            nr, nc = r+dr, c+dc
            while 0<=nr<8 and 0<=nc<8:
                piece = board[nr][nc]
                if piece != ".":
                    if piece[0]==enemy and piece[1] in ("b","q"):
                        return True
                    break
                nr += dr
                nc += dc

        # rook / queen lines
        line_dirs = [(1,0),(-1,0),(0,1),(0,-1)]
        for dr,dc in line_dirs:
            nr, nc = r+dr, c+dc
            while 0<=nr<8 and 0<=nc<8:
                piece = board[nr][nc]
                if piece != ".":
                    if piece[0]==enemy and piece[1] in ("r","q"):
                        return True
                    break
                nr += dr
                nc += dc

        # king
        king_dirs = [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
        for dr,dc in king_dirs:
            nr, nc = r+dr, c+dc
            if 0<=nr<8 and 0<=nc<8:
                if board[nr][nc] == enemy+"k":
                    return True

        return False
    
    # Filter moves that leave king safe
    def get_safe_moves(self, moves, color):
        safe_moves = []
        for move in moves:
            captured = self.apply_move(move,color)
            if not self.is_in_check(color):
                safe_moves.append(move)
            self.remove_move(move, captured, color)
        return safe_moves

    # Find king's position
    def find_king(self, color):
        return self.white_king if color == 'w' else self.black_king


    # Check the game status for the given color
    def check_game_status(self, color):
        # Get all possible moves for the given color
        moves = self.get_all_moves(color)
        # If there are no legal moves
        if not moves:
            if self.is_in_check(color):
                # If yes, it's checkmate. The opponent wins.
                return "checkmate"
            else:
                # If not, it's a stalemate (no legal moves but not in check)
                return "stalemate"
        # If not enough pieces to checkmate
        if self.is_insufficient_material():
            return "drawn"
        # Game is still ongoing
        return "ongoing"

        
    def is_insufficient_material(self):
        pieces = []      # list to store non-king pieces
        bishop_positions = []   # list to store coordinates of bishops

        for row in range(8):
            for col in range(8):
                p = self.board[row][col]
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
    
    def  apply_move(self, move,color):
        move_state = {
            'captured': self.board[move['to']['row']][move['to']['col']],
            'enpassant_capture': None
        }
        # Handle special move types
        if move['type'] == 'enpassant':
            capture_row = move['from']['row']
            capture_col = move['to']['col']
            captured_piece = self.board[capture_row][capture_col]
            move_state['enpassant_capture'] = {
                'row': capture_row,
                'col': capture_col,
                'piece': captured_piece
            }
            self.board[capture_row][capture_col] = '.'

        elif move['type'] == 'castleK':
            self.board[move['from']['row']][5] = f"{color}r"  # Move rook during right castle
            self.board[move['from']['row']][7] = '.'        # Remove rook from original square

        elif move['type'] == 'castleQ':
            self.board[move['from']['row']][3] = f"{color}r"  # Move rook during left castle
            self.board[move['from']['row']][0] = '.'         # Remove rook from original square
        
        if move['piece'] == 'k':
            if color == 'w':
                self.white_king = (move['to']['row'], move['to']['col'])
            else:
                self.black_king = (move['to']['row'], move['to']['col'])
             
        # Move piece on board
        self.board[move['to']['row']][move['to']['col']] = f"{color}{move['piece']}"
        self.board[move['from']['row']][move['from']['col']] = '.'

        return move_state
    def remove_move(self, move, move_state, color): 
            # Undo special moves
            if move['type'] == 'enpassant':
                enp = move_state['enpassant_capture']
                if enp:
                    self.board[enp['row']][enp['col']] = enp['piece']

            elif move['type'] == 'castleK':
                self.board[move['from']['row']][5] = '.'  # Remove rook from castle position
                self.board[move['from']['row']][7] = f"{color}r"        # Restore rook to original square

            elif move['type'] == 'castleQ':
                self.board[move['from']['row']][3] = '.'  # Remove rook from castle position
                self.board[move['from']['row']][0] = f"{color}r"         # Restore rook to original square

            if move['piece'] == 'k':
                if color == 'w':
                    self.white_king = (move['from']['row'], move['from']['col'])
                else:
                    self.black_king = (move['from']['row'], move['from']['col'])

            # Undo piece movement on board
            self.board[move['from']['row']][move['from']['col']] = f"{color}{move['piece']}"
            self.board[move['to']['row']][move['to']['col']] = move_state['captured']
