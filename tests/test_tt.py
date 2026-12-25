"""Tests + comparaison de la table de transposition, sans serveur ni dépendance.

Déposer ce fichier à côté de app.py.
    python test_tt.py
    python test_tt.py --bench --depth 4 --runs 3
    python test_tt.py --bench --depth 4 --runs 3 --moves "e2e4 e7e5 g1f3"
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import platform
from statistics import median
from time import perf_counter
import unittest

from backend.core.game import GameState
from backend.engine.engine import Engine, TranspositionTable, EXACT, LOWER, UPPER, move_key

INF = float("inf")
CASES = (
    ("1.e4", "e2e4"),
    ("Gambit dame", "d2d4 d7d5 c2c4"),
    ("Espagnole", "e2e4 e7e5 g1f3 b8c6 f1b5"),
)


def uci(move):
    if move is None:
        return "-"
    source, target = move["from"], move["to"]
    def name(square):
        return "abcdefgh"[square["col"]] + str(8 - square["row"])
    return name(source) + name(target) + (move["piece"] if move["type"] == "promotion" else "")


def legal(g):
    return Engine(g, g.turn, verbose=False).order_moves(g.get_all_moves(g.turn))


def position(line=""):
    g = GameState()
    for token in line.split():
        choices = {uci(m): m for m in legal(g)}
        if token not in choices or g.status != "ongoing":
            raise ValueError(f"Coup illégal ou partie terminée : {token}")
        g.make_move(choices[token])
    return g


def run_one(line, depth, enabled, capacity=65_536):
    g = position(line)
    before = deepcopy(vars(g))
    e = Engine(g, g.turn, use_tt=enabled, tt_size=capacity, verbose=False)
    start = perf_counter()
    best = e.get_best_move_iterative(depth)
    elapsed = perf_counter() - start
    if vars(g) != before:
        raise AssertionError("La recherche a modifié la partie.")
    if best not in legal(g):
        raise AssertionError("Pas de meilleur coup légal.")
    return elapsed, uci(best), e


class Transpositions(unittest.TestCase):
    def test_exact_returns_without_expanding(self):
        e = Engine(position("e2e4"), "b", verbose=False)
        first = e.search(1, -INF, INF)
        self.assertEqual(e.tt.probe(e._tt_key(1)).flag, EXACT)
        old_nodes = e.nodes
        self.assertEqual(e.search(1, -INF, INF), first)
        self.assertEqual(e.nodes, old_nodes + 1)
        self.assertEqual(e.tt_returns, 1)

    def test_bounds_are_not_treated_as_exact(self):
        ref = Engine(position(), "w", use_tt=False, verbose=False).search(1, -INF, INF)
        for alpha, beta, flag in ((ref - 3, ref - 2, LOWER), (ref + 2, ref + 3, UPPER)):
            with self.subTest(bound=flag):
                e = Engine(position(), "w", verbose=False)
                e.search(1, alpha, beta)
                self.assertEqual(e.tt.probe(e._tt_key(1)).flag, flag)
                before = e.nodes
                e.search(1, alpha, beta)
                self.assertEqual(e.nodes - before, 1)
                before = e.nodes
                self.assertEqual(e.search(1, -INF, INF), ref)
                self.assertGreater(e.nodes - before, 1)
                self.assertEqual(e.tt.probe(e._tt_key(1)).flag, EXACT)

    def test_transposed_moves_use_same_score(self):
        g1 = position("g1f3 g8f6 b1c3 b8c6")
        g2 = position("b1c3 b8c6 g1f3 g8f6")
        self.assertEqual(g1.board, g2.board)
        self.assertEqual(g1.hash, g2.hash)
        e = Engine(g1, "w", verbose=False)
        value = e.search(1, -INF, INF)
        before = e.nodes
        e.game_state = g2
        self.assertEqual(e.search(1, -INF, INF), value)
        self.assertEqual(e.nodes - before, 1)

    def test_history_and_clock(self):
        g = position("g1f3 g8f6 f3g1 f6g8")
        e = Engine(g, "w", verbose=False)
        key = e._tt_key(2)
        g.halfmove_clock = 149
        self.assertNotEqual(key, e._tt_key(2))
        g.halfmove_clock = 4
        g.position_counts[g.repetition_key()] += 1
        self.assertNotEqual(key, e._tt_key(2))

    def test_terminal_has_priority(self):
        g = position("g1f3 g8f6 f3g1 f6g8 " * 4)
        self.assertEqual(g.status, "drawn")
        e = Engine(g, g.turn, verbose=False)
        e.tt.store(e._tt_key(1), 1, 250, EXACT, None)
        self.assertEqual(e.search(1, -INF, INF), 0)
        self.assertEqual(e.tt_probes, 0)

    def test_collision_and_capacity(self):
        table = TranspositionTable(1)
        a, b = (7, 0, ()), (8, 0, ())
        table.store(a, 3, 21, EXACT, None)
        self.assertIsNone(table.probe(b))
        table.store(b, 2, 12, LOWER, None)
        self.assertIsNotNone(table.probe(a))
        table.store(b, 4, 88, EXACT, None)
        self.assertIsNone(table.probe(a))
        self.assertEqual(len(table), 1)
        self.assertEqual(table.probe(b).score, 88)

    def test_shallow_entry_only_orders_moves(self):
        g = position()
        e = Engine(g, "w", verbose=False)
        candidate = legal(g)[-1]
        e.tt.store(e._tt_key(1), 1, 99999, EXACT, candidate)
        self.assertEqual(e.order_moves(legal(g), 2, move_key(candidate))[0], candidate)
        self.assertNotEqual(e.search(2, -INF, INF), 99999)
        self.assertEqual(e.tt.probe(e._tt_key(2)).depth, 2)

    def test_promotion_hint(self):
        g = position("a2a4 h7h5 a4a5 h5h4 a5a6 h4h3 a6b7 h3g2")
        e = Engine(g, g.turn, verbose=False)
        knight = next(m for m in legal(g) if uci(m) == "b7a8n")
        ordered = e.order_moves(g.get_all_moves("w"), 1, move_key(knight))
        self.assertEqual(ordered[0], knight)
        self.assertEqual(sum(uci(m).startswith("b7a8") for m in ordered), 4)

    def test_enabled_and_disabled_match(self):
        line = "e2e4"
        _, m0, off = run_one(line, 3, False)
        _, m1, on = run_one(line, 3, True)
        _, _, small = run_one(line, 3, True, capacity=1)
        self.assertEqual(off.last_score, on.last_score)
        self.assertEqual(off.last_score, small.last_score)
        self.assertEqual(m0, m1)
        self.assertGreater(on.tt_returns, 0)
        self.assertEqual(off.tt_probes, 0)
        self.assertLessEqual(len(small.tt), 1)


def benchmark(depth, runs, moves):
    print(f"{platform.python_implementation()} {platform.python_version()} | "
          f"{platform.system()} | profondeur {depth} | {runs} essais par mode")
    cases = CASES if moves is None else (("Position choisie", moves),)
    for name, line in cases:
        print(f"\n{name}  {line}", flush=True)
        results = {False: [], True: []}
        for i in range(runs + 1):
            pair = {}
            for mode in ((False, True) if i % 2 else (True, False)):
                seconds, best, e = run_one(line, depth, mode)
                pair[mode] = e.last_score
                if i:  # La première paire sert à l'échauffement.
                    results[mode].append((seconds, best, e.last_score, e.nodes,
                                          e.tt_hits, e.tt_probes, e.tt_returns, len(e.tt)))
            if pair[True] != pair[False]:
                raise AssertionError(f"Scores incompatibles : {pair}")
        for mode, samples in results.items():
            values = list(zip(*samples))
            print(f"TT {'ON ' if mode else 'OFF'} | médiane {median(values[0]):.4f}s "
                  f"| coups {sorted(set(values[1]))} | scores {sorted(set(values[2]))} "
                  f"| noeuds {median(values[3]):.0f} | hits {median(values[4]):.0f}/"
                  f"{median(values[5]):.0f} | retours {median(values[6]):.0f} "
                  f"| entrées {median(values[7]):.0f}")
            print("  Mesures (s)", ", ".join(f"{v:.4f}" for v in values[0]))
        t0, t1 = (median(r[0] for r in results[mode]) for mode in (False, True))
        print(f"Réduction du temps {100 * (1 - t1 / t0):+.1f} %", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bench", action="store_true")
    parser.add_argument("--depth", type=int, default=4)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--moves", help="Suite de coups UCI depuis la position initiale")
    args = parser.parse_args()
    if args.depth <= 0 or args.runs <= 0:
        parser.error("La profondeur et le nombre de mesures doivent être positifs.")
    if args.bench:
        benchmark(args.depth, args.runs, args.moves)
    else:
        unittest.main(argv=["test_tt.py"], verbosity=2)
