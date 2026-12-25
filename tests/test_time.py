"""Atlas02 — python test_time.py [--bench]."""
from copy import deepcopy
import sys
import unittest
from unittest.mock import patch

from backend.engine.engine import Engine, LEVELS
from tests.test_search import position, options, uci


class ClockTests(unittest.TestCase):
    def setUp(self):
        self.game = position("e2e4")
        self.before = deepcopy(vars(self.game))
        self.engine = Engine(self.game, "b", verbose=False)

    def tearDown(self):
        self.assertEqual(vars(self.game), self.before)
        self.assertIsNone(self.engine._deadline)

    def test_zero_budget(self):
        e = self.engine
        move = e.get_best_move_iterative(7, time_limit=0)
        self.assertIn(move, options(self.game).values())
        self.assertTrue(e.timed_out)
        self.assertEqual(e.completed_depth, 0)
        self.assertIsNone(e.last_score)
        self.assertFalse(e.iterations)
        self.assertIsNone(Engine(self.game, "w").get_best_move_iterative(3, time_limit=0))

    def test_nested_timeout_preserves_completed_result(self):
        e = self.engine
        ref = e.get_best_move_iterative(1)
        score = e.last_score
        def clock():
            return 10.0 if e.completed_depth and len(self.game.moves_log) >= 3 else 0.0
        with patch("backend.engine.engine.perf_counter", side_effect=clock):
            self.assertEqual(e.get_best_move_iterative(7, time_limit=5), ref)
        self.assertTrue(e.timed_out)
        self.assertEqual(e.completed_depth, 1)
        self.assertEqual(len(e.iterations), 1)
        self.assertEqual((e.pv_move, e.last_score), (ref, score))
        self.assertEqual(vars(self.game), self.before)
        e.get_best_move_iterative(2)
        self.assertFalse(e.timed_out)
        self.assertEqual(e.completed_depth, 2)

    def test_quiescence_timeout(self):
        g = position("e2e4 d7d5")
        before = deepcopy(vars(g))
        e = Engine(g, "w", verbose=False)
        with patch("backend.engine.engine.perf_counter", side_effect=lambda: 10 if e.qnodes else 0):
            self.assertIn(e.get_best_move_iterative(3, time_limit=1), options(g).values())
        self.assertTrue(e.timed_out)
        self.assertEqual(vars(g), before)

    def test_invalid_budget(self):
        for val in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                self.engine.get_best_move_iterative(3, time_limit=val)

    def test_levels(self):
        with patch.object(self.engine, "get_best_move_iterative") as search:
            for level, (depth, seconds) in LEVELS.items():
                self.engine.get_level_move(level)
                search.assert_called_with(depth, time_limit=seconds)
            self.engine.get_level_move()
            search.assert_called_with(7, time_limit=5.0)

    def test_server(self):
        from app import app
        client = app.test_client()
        self.assertIn(b'atlas-level', client.get('/').data)
        self.assertEqual(client.post('/api/engine_move?level=bogus').status_code, 400)
        move = options(position(""))["e2e4"]
        for level in ("easy", "medium", None, "expert"):
            client.post('/api/restart')
            self.assertEqual(client.post('/api/move', json={"move": move}).status_code, 200)
            url = '/api/engine_move' + ('?level=' + level if level else '')
            with patch.object(Engine, "get_level_move", return_value=options(self.game)["b8c6"]) as f:
                self.assertEqual(client.post(url).status_code, 200)
                f.assert_called_once_with(level or "hard")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ClockTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    if "--bench" in sys.argv:
        for level, (depth, seconds) in LEVELS.items():
            g = position("e2e4 e7e5 g1f3 b8c6 f1b5")
            before = deepcopy(vars(g))
            e = Engine(g, g.turn, verbose=False)
            move = e.get_level_move(level)
            if vars(g) != before or move not in options(g).values():
                raise AssertionError("Coup invalide ou position modifiée")
            print(f"{level} | {uci(move)} | depth {e.completed_depth}/{depth} | "
                  f"{e.elapsed:.3f}s / {seconds}s | timeout {e.timed_out}", flush=True)
