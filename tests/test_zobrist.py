"""Atlas02 — lancer « python test_zobrist.py » à côté de app.py, sans serveur."""

from copy import deepcopy
from random import Random
import unittest
from unittest.mock import patch

from backend.core.game import GameState
from backend.core.zobrist import ZOBRIST_ENPASSANT


def legal_moves(game):
    """Coups du jeu, avec les quatre choix de promotion du moteur."""
    moves = {}
    for move in game.get_all_moves(game.turn):
        squares = "".join("abcdefgh"[move[k]["col"]] + str(8 - move[k]["row"])
                          for k in ("from", "to"))
        if move["type"] == "promotion":
            for piece in "qrbn":
                moves[squares + piece] = dict(move, piece=piece)
        else:
            moves[squares] = move
    return moves


class IncrementalZobrist(unittest.TestCase):
    def check_hash(self, game, context):
        self.assertEqual(game.hash, game.compute_hash(), context)
        self.assertGreater(game.position_counts.get(game.repetition_key(), 0), 0, context)

    def play_and_undo(self, line):
        game = GameState()
        original = deepcopy(vars(game))
        stack = []
        for token in line.split():
            move = legal_moves(game)[token]
            info = game.make_move(move)
            self.check_hash(game, token)
            self.assertEqual(info["counted_key"], game.repetition_key())
            stack.append((token, info))
        for token, info in reversed(stack):
            game.undo_move(info)
            self.check_hash(game, "undo " + token)
        self.assertEqual(vars(game), original)

    def test_no_full_recomputation(self):
        # Une version qui recalcule tout pourrait aussi réussir les tests d'égalité.
        game = GameState()
        move = legal_moves(game)["e2e4"]
        with patch.object(GameState, "compute_hash", side_effect=AssertionError(
                "Recalcul complet détecté dans make_move ou undo_move")):
            info = game.make_move(move)
            game.undo_move(info)
        self.check_hash(game, "undo e2e4")

    def test_capture_and_double_push(self):
        self.play_and_undo("e2e4 d7d5 e4d5 d8d5 b1c3 d5d8")

    def test_en_passant_both_colors(self):
        self.play_and_undo("e2e4 a7a6 e4e5 d7d5 e5d6")
        self.play_and_undo("a2a3 e7e5 a3a4 e5e4 d2d4 e4d3")

    def test_en_passant_file_and_repetition_key(self):
        game = GameState()
        game.make_move(legal_moves(game)["e2e4"])
        self.assertEqual(game.hash ^ ZOBRIST_ENPASSANT[4], game.repetition_key())
        for token in ("a7a6", "e4e5", "d7d5"):
            game.make_move(legal_moves(game)[token])
            self.check_hash(game, token)
        self.assertIn("e5d6", legal_moves(game))
        self.assertEqual(game.hash, game.repetition_key())
        game.make_move(legal_moves(game)["g1f3"])
        self.assertIsNone(game.enpassant)
        self.check_hash(game, "expiration")

    def test_short_castles(self):
        self.play_and_undo("e2e4 e7e5 g1f3 g8f6 f1e2 f8e7 e1g1 e8g8")

    def test_long_castles(self):
        self.play_and_undo("d2d4 d7d5 b1c3 b8c6 c1f4 c8f5 d1d2 d8d7 e1c1 e8c8")

    def test_rooks_return_without_castling_rights(self):
        self.play_and_undo("h2h4 a7a5 h1h3 a8a6 h3h1 a6a8")

    def test_promotions_and_corner_rook_captures(self):
        opening = "a2a4 h7h5 a4a5 h5h4 a5a6 h4h3 a6b7 h3g2"
        for piece in "qrbn":
            with self.subTest(piece=piece, capture=True):
                self.play_and_undo(opening + f" b7a8{piece} g2h1{piece}")
            with self.subTest(piece=piece, capture=False):
                self.play_and_undo(opening + f" g1f3 b8c6 b7b8{piece} g2g1{piece}")

    def test_transpositions(self):
        def position(line):
            game = GameState()
            for token in line.split():
                game.make_move(legal_moves(game)[token])
            return game
        a = position("g1f3 g8f6 b1c3 b8c6")
        b = position("b1c3 b8c6 g1f3 g8f6")
        self.assertEqual(a.board, b.board)
        self.assertEqual(a.hash, b.hash)

    def test_repetitions(self):
        self.play_and_undo("g1f3 g8f6 f3g1 f6g8 " * 4)

    def test_random_games_and_full_undo(self):
        rng = Random(20261225)
        for trial in range(12):
            game = GameState()
            initial = deepcopy(vars(game))
            stack = []
            for ply in range(80):
                if game.status != "ongoing":
                    break
                moves = legal_moves(game)
                token = rng.choice(sorted(moves))
                stack.append(game.make_move(moves[token]))
                self.check_hash(game, (trial, ply, token))
            while stack:
                game.undo_move(stack.pop())
                self.check_hash(game, (trial, "undo", len(stack)))
            self.assertEqual(vars(game), initial)


if __name__ == "__main__":
    unittest.main(verbosity=2)
