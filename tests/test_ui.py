"""Atlas02 — tests de l'interface Flask. Utiliser python test_ui.py."""
import unittest
from unittest.mock import patch
from threading import Event, Thread
from app import app
from backend import atlas_view
from backend.engine.engine import Engine
from tests.test_search import options, position


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.initial = self.client.get('/api/board').get_json()

    def play(self, line):
        game = position('')
        for code in line.split():
            atlas_view.play(game, options(game)[code])
        return atlas_view.snapshot(game)['frames'][-1]

    def test_san(self):
        self.assertEqual(self.play('e2e4 e7e5 g1f3 g8f6 f1e2 f8e7 e1g1')['san'], 'O-O')
        self.assertEqual(self.play('f2f3 e7e5 g2g4 d8h4')['san'], 'Qh4#')
        self.assertEqual(self.play('g1f3 g8f6 d2d3 e7e6 b1d2')['san'], 'Nbd2')
        self.assertEqual(self.play('a2a4 h7h5 a4a5 h5h4 a5a6 h4h3 a6b7 h3g2 b7a8n')['san'], 'bxa8=N')
        ep = self.play('e2e4 a7a6 e4e5 d7d5 e5d6')
        self.assertEqual((ep['san'], ep['taken']), ('exd6', 'bp'))

    def test_reload_and_snapshots(self):
        self.assertIn(b'atlas.js', self.client.get('/').data)
        move = options(position(''))['e2e4']
        reply = self.client.post('/api/move', json={'move': move}).get_json()
        self.assertEqual(reply['frames'][0], self.initial['frames'][0])
        self.assertEqual(reply['frames'][1]['san'], 'e4')
        self.assertEqual(reply['frames'], self.client.get('/api/board').get_json()['frames'])
        self.assertGreaterEqual(reply['clocks']['w'], self.initial['clocks']['w'])

    def test_stale_move_and_restart(self):
        token = self.initial['match'] + '/0'
        self.client.post('/api/restart')
        for route in ('move', 'restart', 'engine_move'):
            r = self.client.post('/api/' + route, json={'move': options(position(''))['e2e4']},
                                 headers={'X-Atlas-State': token})
            self.assertEqual(r.status_code, 409)
        self.assertEqual(len(self.client.get('/api/board').get_json()['frames']), 1)

    def test_restart_during_search(self):
        self.client.post('/api/move', json={'move': options(position(''))['e2e4']})
        started, resume = Event(), Event()
        replies = []

        def paused(engine, level):
            started.set()
            resume.wait(5)
            return options(engine.game_state)['b8c6']

        with patch.object(Engine, 'get_level_move', paused):
            thread = Thread(target=lambda: replies.append(self.client.post('/api/engine_move')))
            thread.start()
            try:
                self.assertTrue(started.wait(5))
                self.client.post('/api/restart')
            finally:
                resume.set()
                thread.join(6)
        self.assertEqual(replies[0].status_code, 409)
        self.assertEqual(self.client.get('/api/board').get_json()['history'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
