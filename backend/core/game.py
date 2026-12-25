from backend.evaluation import incremental_eval as ev
from backend.core.geometry import JUMPS, LINES, PAWN_SOURCES, rays
from backend.core.zobrist import (
    ZOBRIST_CASTLING, ZOBRIST_ENPASSANT, ZOBRIST_PIECES, ZOBRIST_TURN,
)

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
        self.pieces_pos = {
            color: {piece: set() for piece in "pnbrqk"}
            for color in "wb"
        }

        for r, row in enumerate(self.board):
            for c, piece in enumerate(row):
                if piece != ".":
                    self.pieces_pos[piece[0]][piece[1]].add((r, c))

        self.turn = 'w'
        self.enpassant = None
        self.castle = (True, True, True, True) # (white K, white Q, black K, black Q)
        self.white_king = (7,4)
        self.black_king = (0,4)
        self.hash = self.compute_hash()
        self._eval_cache = ev.rebuild(self)
        self.halfmove_clock = 0
        self.position_counts = {self.repetition_key(): 1}
        self.status ="ongoing"
        self.moves_log=[]

    def debug_sync(self):
        for r in range(8):
            for c in range(8):
                p = self.board[r][c]
                if p != '.':
                    color, piece = p[0], p[1]
                    if (r,c) not in self.pieces_pos[color][piece]:
                        print("MISSING IN SET:", p, (r,c))
    # Apply a move and update board state
    def make_move(self, move):

        enemy = 'b' if self.turn == 'w' else 'w'
        old_enpassant = self.enpassant
        old_hash = self.hash
        previous_clock = self.halfmove_clock
        moving = 'p' if move['type'] == 'promotion' else move['piece']
        old_castle = self.castle
        old_status = self.status
        old_white_king = self.white_king
        old_black_king = self.black_king

        from_r, from_c = move['from']['row'], move['from']['col']
        to_r, to_c = move['to']['row'], move['to']['col']
        captured = self.board[to_r][to_c]
        placed = self.turn + move['piece']

        # Material plus piece-square scores, always from White's perspective.
        old_eval = self._eval_cache
        _, score, total = ev.current(self)
        score -= ev.VALUE[self.board[from_r][from_c]][from_r][from_c]
        score += ev.VALUE[placed][to_r][to_c]
        if captured != '.':
            score -= ev.VALUE[captured][to_r][to_c]
            total -= ev.MATERIAL[captured[1]]
        if move['type'] == 'promotion':
            total += ev.MATERIAL[move['piece']] - ev.MATERIAL['p']

        # A double push creates a new en passant file for one ply only.
        # The raw hash keeps the file even if repetition_key() filters it.
        if old_enpassant is not None:
            self.xor_enpassant(old_enpassant)
        self.enpassant = None

        if move['type'] == 'enpassant':
            # The captured pawn is beside the moving pawn, not on its target.
            r, c = old_enpassant['row'], old_enpassant['col']
            score -= ev.VALUE[self.board[r][c]][r][c]
            total -= ev.MATERIAL['p']
            self.xor_piece(self.board[r][c], r, c)
            self.board[r][c] = '.'
            self.pieces_pos[enemy]['p'].discard((r, c))

        elif move['type'] in ('castleK', 'castleQ'):
            rook_from, rook_to = (7, 5) if move['type'] == 'castleK' else (0, 3)
            rook = self.turn + 'r'
            rook_values = ev.VALUE[rook][from_r]
            score += rook_values[rook_to] - rook_values[rook_from]
            self.xor_piece(rook, from_r, rook_from)
            self.xor_piece(rook, from_r, rook_to)
            self.board[from_r][rook_from] = '.'
            self.board[from_r][rook_to] = rook
            self.pieces_pos[self.turn]['r'].discard((from_r, rook_from))
            self.pieces_pos[self.turn]['r'].add((from_r, rook_to))

        elif move['type'] == 'double':
            self.enpassant = {'row': to_r, 'col': to_c}
            self.xor_enpassant(self.enpassant)

        # Read the original piece before overwriting the board. On promotion
        # we remove a pawn and add the selected piece, even on a capture.
        self.xor_piece(self.board[from_r][from_c], from_r, from_c)
        if captured != '.':
            self.xor_piece(captured, to_r, to_c)
        self.xor_piece(placed, to_r, to_c)
        self.board[to_r][to_c] = placed
        self.board[from_r][from_c] = '.'

        self.pieces_pos[self.turn][moving].discard((from_r, from_c))
        self.pieces_pos[self.turn][move['piece']].add((to_r, to_c))
        if captured != '.':
            self.pieces_pos[captured[0]][captured[1]].discard((to_r, to_c))

        # Update castling rights if king or rook moves
        wK, wQ, bK, bQ = self.castle
        if move['piece'] == 'k':
            if self.turn == 'w':
                wK = wQ = False
                self.white_king= (move['to']['row'],move['to']['col'])

            else:
                bK = bQ = False
                self.black_king= (move['to']['row'],move['to']['col'])

        # Only the original rook squares affect castling rights.
        if moving == 'r':
            if self.turn == 'w' and (from_r, from_c) == (7, 0):
                wQ = False
            if self.turn == 'w' and (from_r, from_c) == (7, 7):
                wK = False
            if self.turn == 'b' and (from_r, from_c) == (0, 0):
                bQ = False
            if self.turn == 'b' and (from_r, from_c) == (0, 7):
                bK = False
        if captured == 'wr' and (to_r, to_c) == (7, 0):
            wQ = False
        if captured == 'wr' and (to_r, to_c) == (7, 7):
            wK = False
        if captured == 'br' and (to_r, to_c) == (0, 0):
            bQ = False
        if captured == 'br' and (to_r, to_c) == (0, 7):
            bK = False

        self.castle = (wK, wQ, bK, bQ)

        if self.castle != old_castle:
            # Rights present in both masks cancel out under XOR.
            self.xor_castling(old_castle)
            self.xor_castling(self.castle)

        self.turn = enemy
        self.xor_turn()
        self._eval_cache = self.hash, score, total
        self.moves_log.append(move)
        self.halfmove_clock = 0 if moving == 'p' or captured != '.' else previous_clock + 1
        key = self.repetition_key()
        self.position_counts[key] = self.position_counts.get(key, 0) + 1
        self.status = self.check_game_status(self.turn)
        return {
            'moving': moving,
            'hash': old_hash,
            'eval_cache': old_eval,
            'counted_key': key,
            'halfmove_clock': previous_clock,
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
        key = move_info['counted_key']
        self.position_counts[key] -= 1
        if not self.position_counts[key]:
            del self.position_counts[key]
        self.halfmove_clock = move_info['halfmove_clock']
        enemy = self.turn
        self.turn = 'b' if self.turn == 'w' else 'w'  #

        from_r = move['from']['row']
        from_c = move['from']['col']
        to_r = move['to']['row']
        to_c = move['to']['col']

        self.board[from_r][from_c] = self.turn + move_info['moving']
        self.hash = move_info['hash']
        self._eval_cache = move_info['eval_cache']
        self.board[to_r][to_c] = move_info['captured']

        self.pieces_pos[self.turn][move['piece']].discard((to_r,to_c))
        self.pieces_pos[self.turn][move_info['moving']].add((from_r,from_c))
        if move_info['captured'] != '.':
            self.pieces_pos[move_info['captured'][0]][move_info['captured'][1]].add((to_r, to_c))

        # Undo special moves
        if move['type'] == 'enpassant':
            self.board[move['from']['row']][move['to']['col']] = f'{enemy}p'
            self.pieces_pos[enemy]['p'].add((move['from']['row'], move['to']['col']))


        elif move['type'] == 'castleK':
            row = move['from']['row']
            self.board[row][7] = self.board[row][5]  # move rook back
            self.board[row][5] = '.'
            self.pieces_pos[self.turn]['r'].discard((row,5))
            self.pieces_pos[self.turn]['r'].add((row,7))

        elif move['type'] == 'castleQ':
            row = move['from']['row']
            self.board[row][0] = self.board[row][3]  # move rook back
            self.board[row][3] = '.'
            self.pieces_pos[self.turn]['r'].discard((row,3))
            self.pieces_pos[self.turn]['r'].add((row,0))

        # Restore en passant, castle rights, and status
        self.enpassant = move_info['enpassant']
        self.castle = move_info['castle']
        self.status = move_info['status']
        self.white_king= move_info['white_king']
        self.black_king= move_info['black_king']



    def get_moves(self, square, color, tactical=False):
        """The single-piece API always checks legality independently."""
        r, c = square['row'], square['col']
        piece = self.board[r][c]
        if piece[0] != color:
            return []
        moves = self._pseudo_moves(piece[1], r, c, color, tactical)
        return self.get_safe_moves(moves, color)

    def _pseudo_moves(self, kind, r, c, color, tactical):
        if kind == 'p':
            return self._pawns(r, c, color, tactical)
        if kind in ('n', 'k'):
            moves = self._jumps(kind, r, c, color, tactical)
            if kind == 'k' and not tactical:
                moves.extend(self.get_castle_moves({'row': r, 'col': c}, color))
            return moves
        return self._slides(kind, r, c, LINES[kind][r, c], color, tactical)

    def _pinned(self, color):
        """At most one friendly blocker between our king and an enemy slider."""
        king = self.find_king(color)
        pinned = set()
        for kind in ('r', 'b'):
            for path in LINES[kind][king]:
                blocker = None
                for r, c in path:
                    piece = self.board[r][c]
                    if piece == '.':
                        continue
                    if piece[0] == color and blocker is None:
                        blocker = (r, c)
                        continue
                    if blocker and piece[0] != color and piece[1] in (kind, 'q'):
                        pinned.add(blocker)
                    break
        return pinned

    def get_all_moves(self, color, tactical=False):
        # Out of check an ordinary move can expose our king only by lifting
        # an absolute pin. En passant clears a second square: always simulate it.
        # Tactical lists are short, so just check every tactical move.
        pins = None if tactical or self.is_in_check(color) else self._pinned(color)
        result = []
        for kind, positions in self.pieces_pos[color].items():
            for r, c in positions:
                moves = self._pseudo_moves(kind, r, c, color, tactical)
                if not moves:
                    continue
                if (pins is None or kind == 'k' or (r, c) in pins
                        or (kind == 'p' and self.enpassant is not None)):
                    moves = self.get_safe_moves(moves, color)
                result.extend(moves)
        return result

    @staticmethod
    def _move(kind, r, c, tr, tc, move_type):
        return {'piece': kind, 'from': {'row': r, 'col': c},
                'to': {'row': tr, 'col': tc}, 'type': move_type}

    def _pawns(self, r, c, color, tactical):
        direction = -1 if color == 'w' else 1
        tr = r + direction
        if not 0 <= tr < 8:
            return []
        board = self.board
        moves = []
        promotes = tr == 0 or tr == 7
        if (not tactical or promotes) and board[tr][c] == '.':
            moves.append(self._move('p', r, c, tr, c, 'promotion' if promotes else 'normal'))
            if r == (6 if color == 'w' else 1) and board[tr + direction][c] == '.':
                moves.append(self._move('p', r, c, tr + direction, c, 'double'))
        ep = self.enpassant
        for tc in (c - 1, c + 1):
            if 0 <= tc < 8:
                dest = board[tr][tc]
                if dest != '.' and dest[0] != color:
                    moves.append(self._move('p', r, c, tr, tc, 'promotion' if promotes else 'capture'))
                elif (ep and r == ep['row'] and tc == ep['col'] and dest == '.'
                      and board[r][tc] == ('bp' if color == 'w' else 'wp')):
                    moves.append(self._move('p', r, c, tr, tc, 'enpassant'))
        return moves

    def _jumps(self, kind, r, c, color, tactical):
        moves = []
        board = self.board
        for tr, tc in JUMPS[kind][r, c]:
            dest = board[tr][tc]
            if dest == '.':
                if not tactical:
                    moves.append(self._move(kind, r, c, tr, tc, 'normal'))
            elif dest[0] != color:
                moves.append(self._move(kind, r, c, tr, tc, 'capture'))
        return moves

    def _slides(self, kind, r, c, paths, color, tactical):
        moves = []
        board = self.board
        for path in paths:
            for tr, tc in path:
                dest = board[tr][tc]
                if dest != '.':
                    if dest[0] != color:
                        moves.append(self._move(kind, r, c, tr, tc, 'capture'))
                    break
                if not tactical:
                    moves.append(self._move(kind, r, c, tr, tc, 'normal'))
        return moves

    # Preserve the public piece helpers used by the original project.
    def pawn_moves(self, square, color):
        return self._pawns(square['row'], square['col'], color, False)

    def knight_moves(self, square, color):
        return self._jumps('n', square['row'], square['col'], color, False)

    def king_moves(self, square, color):
        return self._jumps('k', square['row'], square['col'], color, False)

    def bishop_moves(self, square, color):
        return self._pseudo_moves('b', square['row'], square['col'], color, False)

    def rook_moves(self, square, color):
        return self._pseudo_moves('r', square['row'], square['col'], color, False)

    def queen_moves(self, square, color):
        return self._pseudo_moves('q', square['row'], square['col'], color, False)

    def generate_moves_in_direction(self, piece, square, directions, color):
        r, c = square['row'], square['col']
        paths = rays(r, c, ((d['row'], d['col']) for d in directions))
        return self._slides(piece, r, c, paths, color, False)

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

    def is_square_attacked(self, square, enemy):
        board = self.board
        square = tuple(square)
        pawn, knight, king = ('bp', 'bn', 'bk') if enemy == 'b' else ('wp', 'wn', 'wk')
        for r, c in PAWN_SOURCES[enemy][square]:
            if board[r][c] == pawn:
                return True
        for r, c in JUMPS['n'][square]:
            if board[r][c] == knight:
                return True
        for r, c in JUMPS['k'][square]:
            if board[r][c] == king:
                return True
        for kind in ('b', 'r'):
            for path in LINES[kind][square]:
                for r, c in path:
                    piece = board[r][c]
                    if piece != '.':
                        if piece[0] == enemy and piece[1] in (kind, 'q'):
                            return True
                        break
        return False

    def _is_safe(self, move, color):
        previous = self.apply_move(move, color)
        try:
            return not self.is_in_check(color)
        finally:
            self.remove_move(move, previous, color)

    def get_safe_moves(self, moves, color):
        return [move for move in moves if self._is_safe(move, color)]

    # Find king's position
    def find_king(self, color):
        return self.white_king if color == 'w' else self.black_king


    # Check the game status for the given color
    def check_game_status(self, color):
        # A full move list is unnecessary for this question.
        for kind, positions in self.pieces_pos[color].items():
            for r, c in positions:
                for move in self._pseudo_moves(kind, r, c, color, False):
                    if self._is_safe(move, color):
                        return 'drawn' if self.draw_reason() else 'ongoing'
        return 'checkmate' if self.is_in_check(color) else 'stalemate'

    def repetition_key(self):
        # An en passant field differentiates positions only if the capture is legal.
        if self.enpassant is None:
            return self.hash
        row, col = self.enpassant['row'], self.enpassant['col']
        for c in (col - 1, col + 1):
            if (0 <= c < 8 and self.board[row][c] == self.turn + 'p'
                    and any(m['type'] == 'enpassant'
                            for m in self.get_moves({'row': row, 'col': c}, self.turn))):
                return self.hash
        return self.hash ^ ZOBRIST_ENPASSANT[col]

    def draw_reason(self):
        if self.is_insufficient_material():
            return 'insufficient material'
        if self.halfmove_clock >= 150:
            return '75-move rule'
        if self.position_counts.get(self.repetition_key(), 0) >= 5:
            return 'fivefold repetition'
        return None

    def is_insufficient_material(self):
        # Conservative material cases. This does not implement all draw rules.
        knights = 0
        bishops = set()
        for side in self.pieces_pos.values():
            if side['p'] or side['q'] or side['r']:
                return False
            knights += len(side['n'])
            bishops.update((row + col) % 2 for row, col in side['b'])
        if knights:
            return knights == 1 and not bishops
        return len(bishops) <= 1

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

    def compute_hash(self):
        hash_key = 0

        # Pieces
        for color in ("w", "b"):
            for piece in self.pieces_pos[color]:
                for r, c in self.pieces_pos[color][piece]:
                    hash_key ^= ZOBRIST_PIECES[color + piece][r][c]

        # Side to move
        if self.turn == "b":
            hash_key ^= ZOBRIST_TURN

        # Castling rights
        for i, right in enumerate(self.castle):
            if right:
                hash_key ^= ZOBRIST_CASTLING[i]

        # En passant file
        if self.enpassant is not None:
            hash_key ^= ZOBRIST_ENPASSANT[self.enpassant["col"]]

        return hash_key

    # Toggle a piece on/off the hash
    def xor_piece(self, piece, row, col):
        self.hash ^= ZOBRIST_PIECES[piece][row][col]


    # Toggle side to move
    def xor_turn(self):
        self.hash ^= ZOBRIST_TURN


    # Toggle castling rights
    def xor_castling(self, castle):
        for i, right in enumerate(castle):
            if right:
                self.hash ^= ZOBRIST_CASTLING[i]


    # Toggle en passant file
    def xor_enpassant(self, enpassant):
        if enpassant is not None:
            self.hash ^= ZOBRIST_ENPASSANT[enpassant["col"]]
