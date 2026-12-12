import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from signal_below.drones import sees_player
from signal_below.engine import Game, MAX_HEALTH
from signal_below.generation import generate_level
from signal_below.levels import LEVELS, load_level, parse_level
from signal_below.storage import load_game, save_game


class GameTests(unittest.TestCase):
    def test_seeds_replay_layout_and_change_spawn_positions(self):
        for sector in LEVELS:
            with self.subTest(sector=sector):
                first = generate_level(sector, 42)
                self.assertEqual(first, generate_level(sector, 42))
                other = generate_level(sector, 314)
                self.assertNotEqual(first.layout, other.layout)
                self.assertNotEqual(first.drones, other.drones)
                self.assertNotEqual(first.cores, other.cores)

    def test_drone_chases_at_first_sight_and_wall_breaks_sight(self):
        level = parse_level("test", "##########\n#@...D.CE#\n#........#\n##########")
        game = Game(level)
        game.wait()
        self.assertEqual(game.drones, {(4, 1)})
        game.move((0, 1))
        self.assertFalse(sees_player(level, (4, 1), game.position))
        behind_wall = parse_level("test", "##########\n#@.#.D.CE#\n#........#\n##########")
        self.assertFalse(sees_player(behind_wall, behind_wall.drones[0], behind_wall.start))

    def test_contact_costs_health_and_does_not_remove_drone(self):
        level = parse_level("test", "#######\n#@D.CE#\n#######")
        for action in (lambda game: game.move((1, 0)), lambda game: game.wait()):
            game = Game(level)
            action(game)
            self.assertEqual(game.drones, set(level.drones))
            self.assertEqual(game.position, level.start)
            self.assertEqual(game.health, MAX_HEALTH - 1)

    def test_seeded_save_and_legacy_save(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "save.json"
            game = Game(generate_level("reactor", 314))
            game.scan()
            save_game(game, path)
            loaded = load_game(path)
            self.assertEqual(loaded.level, game.level)
            self.assertEqual((loaded.turn, loaded.seen, loaded.drones), (game.turn, game.seen, game.drones))

            original = Game(load_level("cargo"))
            save_game(original, path)
            old = json.loads(path.read_text(encoding="utf-8"))
            old["version"] = 1
            del old["seed"]
            path.write_text(json.dumps(old), encoding="utf-8")
            self.assertEqual(load_game(path).level, original.level)


if __name__ == "__main__":
    unittest.main()
