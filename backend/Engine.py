from backend.evaluation_utils import *

class Engine:
    
    # Constructor: initialize with game state and engine color
    def __init__(self, game_state, color):
        self.game_state = game_state
        self.color = color
        self.pv_move = None
        self.killers = {}   # depth -> [move1, move2]
        self.g=0

    def get_best_move_iterative(self, max_depth):
        best_move = None
        self.pv_move = None

        for depth in range(1, max_depth + 1):
            move = self.get_best_move(depth)
            if move is not None:
                best_move = move
            # print(f"Depth {depth} -> {best_move}")
        return best_move
    
    # Get the best move for the engine using Negamax + Alpha-Beta
    def get_best_move(self, depth):
        alpha = -float('inf')
        beta = float('inf')

        if self.game_state.turn != self.color:
            return None

        moves = self.game_state.get_all_moves(self.color)
        if not moves:
            return None
        moves = self.order_moves(moves, depth)
        best_mov = moves[0]

        # Loop over all moves for engine's color
        for move in moves:
            mov_info = self.game_state.make_move(move)  # Apply move
            eval = -self.search(depth-1, -beta, -alpha) # Negamax recursion
            self.game_state.undo_move(mov_info)   # Undo move
            # print(pd.DataFrame(self.game_state.board))
            # Update best move and alpha
            if eval > alpha:
                alpha = eval
                best_mov = move
            if beta <= alpha:
                break
        self.pv_move = best_mov
        return best_mov

    # Negamax search with Alpha-Beta pruning
    def search(self, depth, alpha, beta):
        if depth == 0:
            return self.quiescence(alpha, beta)  # Evaluate board for current player

        best = -float('inf')
        moves = self.game_state.get_all_moves(self.game_state.turn)

        for move in self.order_moves(moves, depth):
           
            move_info = self.game_state.make_move(move)  # Apply move
            

            # Terminal positions
            if self.game_state.status == "checkmate":
                eval = 9999
            elif self.game_state.status in ["stalemate", "drawn"]:
                eval = 0
            else:
                # print("depth",depth,"move",pd.DataFrame(self.game_state.board))
                # Recursive Negamax call with swapped alpha/beta
                eval = -self.search(depth-1, -beta, -alpha)
                # print("depth:", depth, "eval:", eval)
            self.game_state.undo_move( move_info)  # Undo move
            
            # print("depth",depth,"#undo move",pd.DataFrame(self.game_state.board),move,move_info)

            best = max(best, eval)   # Update best value
            alpha = max(alpha, eval) # Update alpha

            if beta <= alpha:        # Beta cutoff
                if move["type"] == "normal":
                    if depth not in self.killers:
                        self.killers[depth] = [move]
                    elif move not in self.killers[depth]:
                        self.killers[depth].insert(0, move)
                        self.killers[depth] = self.killers[depth][:2]
                break

        return best

    # Sort moves by priority to improve pruning efficiency
    def order_moves(self, moves, depth=None):

        scores = []

        for m in moves:

            score = 0

            if m["type"] == "promotion":
                score += 400
                for promo_piece in ['q','r','b','n']:
                    new_move = m.copy()
                    new_move['piece'] = promo_piece
                    if depth in self.killers and m in self.killers[depth]:
                        score += 200
                    if m == self.pv_move:
                        score += 1000
                    scores.append((score, new_move))
                continue

            elif m["type"] == "capture":
                score += 300

            elif m["type"] in ("castleK","castleQ","enpassant"):
                score += 250

            elif m["type"] == "double":
                score += 100

            if depth in self.killers and m in self.killers[depth]:
                score += 200

            if m == self.pv_move:
                score += 1000

            scores.append((score, m))

        scores.sort(key=lambda x: x[0], reverse=True)

        return [m for _,m in scores]
    
    def quiescence(self, alpha, beta, depth=0):

        if self.game_state.status == "checkmate":
            return -9999

        if self.game_state.status in ["stalemate","drawn"]:
            return 0

        stand_pat = self.evaluation(self.game_state.turn)

        if stand_pat >= beta:
            return beta
        if depth >= 3:
            return stand_pat

        if alpha < stand_pat:
            alpha = stand_pat

        moves = self.game_state.get_all_moves(self.game_state.turn)

        capture_moves = [m for m in moves if m["type"] in ("capture","promotion","enpassant")]

        capture_moves = self.order_moves(capture_moves)

        for move in capture_moves:

            move_info = self.game_state.make_move(move)

            score = -self.quiescence(-beta, -alpha, depth+1)

            self.game_state.undo_move(move_info)

            if score >= beta:
                return beta

            if score > alpha:
                alpha = score

        return alpha
    # Board evaluation function
    def evaluation(self, color):
        # Material evaluation: sum of piece values
        material = 0
        for row in self.game_state.board:
            for piece in row:
                if piece != ".":
                    if piece[0] == color:
                        material += piece_value(piece[1])
                    else:
                        material -= piece_value(piece[1])

        # # Mobility: difference in number of legal moves
        # mobility = (len(self.game_state.get_all_moves(color)) - 
        #             len(self.game_state.get_all_moves("w" if color == "b" else "b"))) * 5

        # # Positional evaluation (from evaluation_utils)
        position = position_evaluation(self.game_state.board, color)

        return material + position


