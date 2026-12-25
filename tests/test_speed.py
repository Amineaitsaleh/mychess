"""Atlas02 — tests locaux pour les coups légaux et l'évaluation incrémentale."""

from copy import deepcopy
from random import Random
import unittest
from unittest.mock import patch

from backend.evaluation import incremental_eval as ev
from backend.engine.engine import Engine
from backend.evaluation.evaluation_utils import piece_value, position_evaluation
from backend.core.game import GameState


def uci(move):
    text = ''.join('abcdefgh'[move[k]['col']] + str(8 - move[k]['row'])
                   for k in ('from', 'to'))
    return text + (move['piece'] if move['type'] == 'promotion' else '')


def options(g):
    moves = Engine(g, g.turn, verbose=False).order_moves(g.get_all_moves(g.turn))
    return {uci(m): m for m in moves}


def setup_board(layout, ep=None):
    """Small custom positions, loaded like the audit's FEN fixtures."""
    g = GameState()
    g.board = [['.'] * 8 for _ in range(8)]
    g.pieces_pos = {s: {k: set() for k in 'pnbrqk'} for s in 'wb'}
    for name, piece in layout.items():
        r, c = 8 - int(name[1]), ord(name[0]) - ord('a')
        g.board[r][c] = piece
        g.pieces_pos[piece[0]][piece[1]].add((r, c))
    g.white_king, = g.pieces_pos['w']['k']
    g.black_king, = g.pieces_pos['b']['k']
    g.castle = (False,) * 4
    g.enpassant = ep
    g.hash = g.compute_hash()
    g.position_counts = {g.repetition_key(): 1}
    g.status = g.check_game_status(g.turn)
    return g


class SpeedTests(unittest.TestCase):
    def compare(self, g):
        engine = Engine(g, g.turn, verbose=False)
        material = sum((1 if side == 'w' else -1) * piece_value(p) * len(squares)
                       for side in 'wb' for p, squares in g.pieces_pos[side].items())
        expected = material + position_evaluation(g, 'w')
        self.assertEqual(engine.evaluation('w'), expected)
        self.assertEqual(engine.evaluation('b'), -expected)
        self.assertEqual(g.hash, g.compute_hash())
        self.assertEqual(ev.current(g), ev.rebuild(g))

    def line(self, sequence, g=None):
        if g is None:
            g = GameState()
        before = deepcopy(vars(g))
        stack = []
        self.compare(g)
        for code in sequence.split():
            stack.append(g.make_move(options(g)[code]))
            self.assertEqual(g._eval_cache[0], g.hash)
            self.compare(g)
        for undo in reversed(stack):
            g.undo_move(undo)
            self.compare(g)
        self.assertEqual(vars(g), before)

    def test_castling_and_ep(self):
        self.line('e2e4 e7e5 g1f3 g8f6 f1e2 f8e7 e1g1 e8g8')
        self.line('d2d4 d7d5 b1c3 b8c6 c1f4 c8f5 d1d2 d8d7 e1c1 e8c8')
        self.line('e2e4 a7a6 e4e5 d7d5 e5d6')
        self.line('a2a3 e7e5 a3a4 e5e4 d2d4 e4d3')

    def test_promotions(self):
        base = 'a2a4 h7h5 a4a5 h5h4 a5a6 h4h3 a6b7 h3g2'
        for p in 'qrbn':
            self.line(base + f' b7a8{p} g2h1{p}')
            self.line(base + f' g1f3 b8c6 b7b8{p} g2g1{p}')

    def test_endgame_boundary(self):
        # Both king tables must switch when a capture goes from 1400 to 1300.
        g = setup_board({'g1': 'wk', 'd8': 'bk', 'f1': 'wr', 'f8': 'br',
                         'a2': 'wp', 'b2': 'wp', 'f7': 'bp', 'h7': 'bp'})
        self.assertEqual(ev.current(g)[2], 1400)
        self.line('f1f7', g)
        # Crossing the threshold in the other direction on promotion.
        g = setup_board({'g1': 'wk', 'd8': 'bk', 'f8': 'br', 'b7': 'wp', 'a3': 'wp'})
        self.assertEqual(ev.current(g)[2], 700)
        self.line('b7b8q', g)

    def test_absolute_pin(self):
        g = setup_board({'e1': 'wk', 'e2': 'wn', 'e8': 'br', 'a8': 'bk'})
        self.assertFalse(any(m.startswith('e2') for m in options(g)))
        g = setup_board({'c1': 'wk', 'd2': 'wb', 'h6': 'bq', 'a8': 'bk'})
        self.assertIn('d2h6', options(g))
        self.assertNotIn('d2c3', options(g))

    def test_en_passant_opens_rank(self):
        g = setup_board({'h5': 'wk', 'g5': 'wp', 'f5': 'bp', 'a5': 'br', 'a8': 'bk'},
                        ep={'row': 3, 'col': 5})
        self.assertNotIn('g5f6', options(g))
        self.assertIn('g5g6', options(g))

    def test_check_evasions(self):
        g = setup_board({'e1': 'wk', 'b5': 'wb', 'e8': 'br', 'a8': 'bk'})
        self.assertTrue(g.is_in_check())
        self.assertIn('b5e2', options(g))
        self.assertNotIn('b5c4', options(g))

    def test_no_rebuilding_during_search(self):
        g = GameState()
        before = deepcopy(vars(g))
        with patch.object(ev, 'rebuild', side_effect=AssertionError("Recalcul complet")):
            Engine(g, 'w', verbose=False).get_best_move_iterative(3)
        self.assertEqual(vars(g), before)

    def test_random_moves_and_undo(self):
        rng = Random(902)
        for _ in range(8):
            g = GameState()
            before = deepcopy(vars(g))
            stack = []
            for _ in range(60):
                if g.status != 'ongoing':
                    break
                # Test the fast path against simulating every candidate.
                slow = [move for cells in g.pieces_pos[g.turn].values()
                        for r, c in cells
                        for move in g.get_moves({'row': r, 'col': c}, g.turn)]
                self.assertEqual(g.get_all_moves(g.turn), slow)
                self.assertEqual(g.get_all_moves(g.turn, tactical=True),
                                 [m for m in slow if m['type'] in ('capture', 'promotion', 'enpassant')])
                choices = options(g)
                stack.append(g.make_move(choices[rng.choice(sorted(choices))]))
                self.compare(g)
            while stack:
                g.undo_move(stack.pop())
                self.compare(g)
            self.assertEqual(vars(g), before)


def benchmark(depth=4, repeats=3):
    """Mesure le moteur seul, hors chargement, affichage et génération initiale."""
    import platform
    from statistics import median
    from time import perf_counter

    print(f"Python {platform.python_version()} | Depth {depth} | TT ON | {repeats} essais")
    for name, line in [('1.e4', 'e2e4'), ('Gambit dame', 'd2d4 d7d5 c2c4'),
                       ('Espagnole', 'e2e4 e7e5 g1f3 b8c6 f1b5')]:
        times = []
        for run in range(repeats + 1):
            g = GameState()
            for code in line.split():
                g.make_move(options(g)[code])
            before = deepcopy(vars(g))
            e = Engine(g, g.turn, verbose=False)
            start = perf_counter()
            best = e.get_best_move_iterative(depth if run else min(2, depth))
            seconds = perf_counter() - start
            if vars(g) != before or best not in options(g).values():
                raise AssertionError("État modifié ou coup illégal")
            if run:
                times.append(seconds)
        elapsed = median(times)
        print(f"{name} | {uci(best)} | score {e.last_score} | {e.nodes} noeuds | "
              f"{elapsed:.4f} s (médiane) | {round(e.nodes / elapsed)} noeuds/s", flush=True)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bench', action='store_true', help='Mesurer la vitesse après les tests')
    parser.add_argument('--depth', type=int, default=4)
    parser.add_argument('--runs', type=int, default=3)
    args = parser.parse_args()
    if args.depth < 1 or args.runs < 1:
        parser.error("Profondeur et nombre d'essais strictement positifs")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SpeedTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    if args.bench:
        benchmark(args.depth, args.runs)
