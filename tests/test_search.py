"""Tests et comparaison Atlas02 après Atlas02_Speed.patch.

    python test_search.py
    python test_search.py --bench --depth 5
    python test_search.py --bench --depth 5 --ablation
"""

import argparse
from copy import deepcopy
import platform
from statistics import median
from time import perf_counter
import unittest

from backend.engine.engine import Engine, HISTORY_LIMIT, MATE, history_key, move_key
from backend.core.game import GameState
from tests.test_speed import options, setup_board, uci


CASES = (
    ("1.e4", "e2e4"),
    ("Gambit dame", "d2d4 d7d5 c2c4"),
    ("Espagnole", "e2e4 e7e5 g1f3 b8c6 f1b5"),
)
# Partie 7, après 19...Bxc6. Le cavalier peut prendre en c6 puis aller en d8.
MATE_LINE = (
    "c2c4 e7e5 b1c3 g8f6 g2g3 d7d5 c4d5 h7h6 g1f3 e5e4 f3e5 f6d5 "
    "d1a4 c7c6 a4e4 c8e6 f1h3 e6h3 e5c6 d8e7 c6e7 d5c3 e4b7 c3e2 "
    "b7a8 e2c1 a8b8 e8d7 a1c1 d7e6 e7c6 h3g2 c6d4 e6e7 b8a7 e7d6 c1c5 g2c6"
)
BASE = dict(use_history=False, use_mvv_lva=False)


def position(line):
    game = GameState()
    for code in line.split():
        game.make_move(options(game)[code])
    return game


def run_one(line, depth, **settings):
    game = position(line)
    before = deepcopy(vars(game))
    engine = Engine(game, game.turn, verbose=False, **settings)
    start = perf_counter()
    best = engine.get_best_move_iterative(depth)
    seconds = perf_counter() - start
    if vars(game) != before or game.hash != game.compute_hash():
        raise AssertionError("État modifié pendant la recherche")
    if best not in options(game).values():
        raise AssertionError("Coup illégal")
    return uci(best), engine.last_score, engine.nodes, seconds


class SearchTests(unittest.TestCase):
    def test_capture_order(self):
        game = setup_board({"a1": "wk", "h8": "bk", "d1": "wr", "e4": "wp",
                            "d5": "bq", "f5": "bp"})
        moves = options(game)
        captures = [moves[k] for k in ("e4f5", "d1d5", "e4d5")]
        engine = Engine(game, "w", verbose=False)
        self.assertEqual([uci(m) for m in engine.order_moves(captures)],
                         ["e4d5", "d1d5", "e4f5"])
        self.assertEqual(engine.order_moves(captures, 2, root=True), captures)

    def test_history_killer_and_tt_priority(self):
        game = GameState()
        choices = options(game)
        moves = [choices[k] for k in ("b1c3", "g1f3", "a2a4")]
        engine = Engine(game, "w", verbose=False)
        engine.history[history_key("b", moves[0])] = HISTORY_LIMIT
        engine.history[history_key("w", moves[1])] = 10
        self.assertEqual(engine.order_moves(moves, 2)[0], moves[1])
        self.assertEqual(engine.order_moves(moves, 2, root=True)[0], moves[2])
        engine.killers[2] = [moves[0]]
        self.assertEqual(engine.order_moves(moves, 2)[0], moves[0])
        self.assertEqual(engine.order_moves(moves, 2, move_key(moves[2]))[0], moves[2])

    def test_reset_between_decisions(self):
        engine = Engine(GameState(), "w", verbose=False)
        engine.get_best_move_iterative(3)
        self.assertTrue(engine.history)
        self.assertTrue(all(0 < n <= HISTORY_LIMIT for n in engine.history.values()))
        engine.get_best_move_iterative(1)
        self.assertEqual(engine.history, {})

    def test_full_depth_matches_reference(self):
        for name, line in CASES:
            with self.subTest(position=name):
                expected = run_one(line, 3, **BASE)[:2]
                self.assertEqual(run_one(line, 3)[:2], expected)
                self.assertEqual(run_one(line, 3, use_tt=False)[:2], expected)

    def test_mate_in_three(self):
        # 20.Nxc6! garde le mat en trois. 20.Rxc6+ Ke5 le laisse échapper.
        self.assertEqual(run_one(MATE_LINE, 5)[:2], ("d4c6", MATE))


def benchmark(depth, runs, ablation):
    modes = {"Avant": BASE}
    if ablation:
        modes["History seul"] = dict(use_mvv_lva=False)
        modes["MVV-LVA seul"] = dict(use_history=False)
    modes["Après"] = {}
    print(f"Python {platform.python_version()} | Depth {depth} | TT ON | "
          f"{runs} essais par mode, médianes en secondes", flush=True)
    sums = dict.fromkeys(modes, 0.0)
    for name, line in CASES:
        print(name, flush=True)
        samples = {label: [] for label in modes}
        for config in modes.values():
            run_one(line, min(depth, 2), **config)
        for i in range(runs):
            for label in (modes if i % 2 == 0 else reversed(modes)):
                samples[label].append(run_one(line, depth, **modes[label]))
        ref = samples["Avant"][0][:2]
        for label, results in samples.items():
            if any(row[:2] != ref for row in results):
                raise AssertionError(f"{name} | {label} | attendu {ref}, obtenu {results}")
            move, score, nodes, _ = results[0]
            elapsed = median(row[-1] for row in results)
            sums[label] += elapsed
            print(f"  {label:13} | {move} | score {score} | {nodes} noeuds | "
                  f"{elapsed:.4f} s", flush=True)
    gain = 100 * (1 - sums["Après"] / sums["Avant"])
    print(f"Somme des médianes | {sums['Avant']:.4f} s -> {sums['Après']:.4f} s "
          f"| temps économisé {gain:.1f} %")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", action="store_true")
    parser.add_argument("--depth", type=int, default=4)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--ablation", action="store_true", help="Mesurer aussi chaque tri séparément")
    args = parser.parse_args()
    if args.depth < 1 or args.runs < 1:
        parser.error("Profondeur et nombre d'essais strictement positifs")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SearchTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    if args.bench:
        benchmark(args.depth, args.runs, args.ablation)
