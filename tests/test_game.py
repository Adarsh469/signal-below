import json
import unittest
import webbrowser
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from signal_below.drones import sees_player
from signal_below.engine import Game, MAX_HEALTH
from signal_below.generation import generate_level
from signal_below.levels import LEVELS, load_level, parse_level
from signal_below.storage import load_game, save_game
from signal_below.terminal import LOSE_URL, open_lose_redirect, run


class FakeScreen:
    def __init__(self, keys):
        self._keys = iter(keys)

    def keypad(self, enabled):
        pass

    def erase(self):
        pass

    def getmaxyx(self):
        return 30, 80

    def addstr(self, *args):
        pass

    def addnstr(self, *args):
        pass

    def refresh(self):
        pass

    def getch(self):
        return next(self._keys)


FAKE_CURSES = SimpleNamespace(
    A_BOLD=0,
    A_NORMAL=0,
    A_DIM=0,
    KEY_UP=259,
    KEY_DOWN=258,
    KEY_LEFT=260,
    KEY_RIGHT=261,
    error=RuntimeError,
    curs_set=lambda _: None,
)


class GameTests(unittest.TestCase):
    def test_seeds_replay_layout_and_change_spawn_positions(self):
        for sector in LEVELS:
            with self.subTest(sector=sector):
                first = generate_level(sector, 42)
                self.assertEqual(first, generate_level(sector, 42))
                self.assertEqual(len(first.batteries), 4)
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

    def test_battery_records_safe_mock_restart_without_host_action(self):
        level = parse_level("test", "#######\n#@BC.E#\n#######")
        game = Game(level)
        game.move((1, 0))
        self.assertEqual(game.restart_events, [
            {"action": "mock_restart", "reason": "battery pickup", "executed": "false"}
        ])
        self.assertIn("Mock restart requested", game.message)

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

    def test_losing_redirects_to_youtube_once_per_loss(self):
        level = parse_level("cargo", "#######\n#@D.CE#\n#######")
        game = Game(level)
        game.health = 1
        # Wait into drone -> loses game; extra wait shouldn't re-open; 'n' starts fresh; 'q' quits
        screen = FakeScreen([ord(" "), ord(" "), ord("n"), ord("q")])
        with patch("signal_below.terminal.webbrowser.open", return_value=True) as mock_open:
            run(screen, FAKE_CURSES, game, Path("unused.json"))
        mock_open.assert_called_once_with(LOSE_URL)
        self.assertEqual(LOSE_URL, "https://www.youtube.com/watch?v=xvFZjo5PgG0")

    def test_losing_by_power_triggers_redirect_and_new_game_allows_retrigger(self):
        level = parse_level("cargo", "#######\n#@..CE#\n#....D#\n#######")
        game = Game(level)
        game.power = 1
        second_level = parse_level("cargo", "#######\n#@D.CE#\n#######")
        keys = [ord(" "), ord("n")] + [ord(" ")] * MAX_HEALTH + [ord("q")]
        screen = FakeScreen(keys)
        with patch("signal_below.terminal.webbrowser.open", return_value=True) as mock_open, \
             patch("signal_below.terminal.generate_level", return_value=second_level):
            run(screen, FAKE_CURSES, game, Path("unused.json"))
        self.assertEqual(mock_open.call_count, 2)
        mock_open.assert_called_with(LOSE_URL)

    def test_open_lose_redirect_handles_browser_errors(self):
        with patch("signal_below.terminal.webbrowser.open", side_effect=webbrowser.Error("no browser")):
            self.assertFalse(open_lose_redirect())


if __name__ == "__main__":
    unittest.main()
