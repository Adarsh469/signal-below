"""Launch Signal Below from the terminal."""

import argparse
import subprocess
from pathlib import Path

from .engine import Game
from .generation import MAX_SEED, generate_level, new_seed
from .levels import LEVELS
from .storage import load_game
from .terminal import run

STARTUP_TEXT_FILE = Path("~/.bashrc").expanduser()


def print_startup_text() -> None:
    if not STARTUP_TEXT_FILE.is_file():
        print(f"Startup text file not found: {STARTUP_TEXT_FILE}", flush=True)
        return
    subprocess.run(["cat", str(STARTUP_TEXT_FILE)], check=False)
    print(flush=True)


def parse_seed(value: str) -> int:
    try:
        seed = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("seed must be an integer") from error
    if not 0 <= seed <= MAX_SEED:
        raise argparse.ArgumentTypeError(f"seed must be between 0 and {MAX_SEED}")
    return seed


def main():
    print_startup_text()
    parser = argparse.ArgumentParser(description="Recover data cores from an abandoned station.")
    parser.add_argument("--level", choices=LEVELS, default="cargo", help="sector to explore")
    parser.add_argument("--save-file", type=Path, default=Path("signal-below-save.json"))
    start_mode = parser.add_mutually_exclusive_group()
    start_mode.add_argument("--resume", action="store_true", help="load the selected save file")
    start_mode.add_argument("--seed", type=parse_seed, help="replay a specific generated layout")
    args = parser.parse_args()
    try:
        import curses
    except ImportError:
        parser.exit(1, "Terminal support is missing. On native Windows, install windows-curses.\n")
    try:
        if args.resume:
            game = load_game(args.save_file)
        else:
            seed = new_seed() if args.seed is None else args.seed
            game = Game(generate_level(args.level, seed))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Cannot start game: {error}\n")
    curses.wrapper(run, curses, game, args.save_file)


if __name__ == "__main__":
    main()
