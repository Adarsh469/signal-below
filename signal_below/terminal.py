"""Draw the station and map keyboard input to game actions."""

import webbrowser

from .engine import Game, MAX_HEALTH, MAX_POWER
from .generation import generate_level, new_seed
from .storage import load_game, save_game

LOSE_URL = "https://www.youtube.com/watch?v=xvFZjo5PgG0"

LEGEND = (
    "@ You     E Lift",
    "C Core    B Battery",
    "D Drone   # Wall",
    "",
    "Arrows / WASD  Move",
    "Space          Wait",
    "F              Scan",
    "Saves: K save / L load",
    "N new seed / Q quit",
)


def draw(screen, curses, game: Game):
    screen.erase()
    height, width = screen.getmaxyx()
    rows = game.level.layout
    map_width = len(rows[0])
    panel = map_width + 4
    min_height = max(18, len(rows) + 5)
    if height < min_height or width < panel + 25:
        screen.addnstr(0, 0, f"Resize to {panel + 25} x {min_height}. Q quits.", width - 1)
        screen.refresh()
        return

    screen.addstr(0, 0, f"SIGNAL BELOW / {game.level.name.upper()}", curses.A_BOLD)
    seed = game.level.seed
    screen.addstr(1, 0, f"Seed {seed}" if seed is not None else "Original sector")
    visible = game.visible()
    for y, row in enumerate(rows):
        for x, terrain in enumerate(row):
            point = x, y
            if point not in game.seen:
                continue
            visible_now = point in visible
            tile = terrain
            if point == game.position:
                tile = "@"
            elif visible_now and point in game.drones:
                tile = "D"
            elif point in game.cores:
                tile = "C"
            elif point in game.batteries:
                tile = "B"
            elif point == game.level.exit:
                tile = "E"
            screen.addstr(y + 2, x, tile, curses.A_NORMAL if visible_now else curses.A_DIM)

    screen.addstr(2, panel, f"Health {game.health}/{MAX_HEALTH}")
    screen.addstr(3, panel, f"Power  {game.power}/{MAX_POWER}")
    screen.addstr(4, panel, f"Cores  {len(game.level.cores) - len(game.cores)}/{len(game.level.cores)}")
    screen.addstr(5, panel, f"Turn   {game.turn}")
    for row, label in enumerate(LEGEND, start=7):
        if row < height - 2:
            screen.addstr(row, panel, label)
    status = {"won": "SAVED", "lost": "SIGNAL LOST", "playing": ""}[game.status]
    text = f"{status}  {game.message}".strip()
    screen.addnstr(len(rows) + 3, 0, text, width - 1, curses.A_BOLD)
    screen.refresh()


def open_lose_redirect(url: str = LOSE_URL) -> bool:
    """Open the loss redirect URL in the user's browser."""
    try:
        return webbrowser.open(url)
    except (OSError, webbrowser.Error):
        return False


def run(screen, curses, game: Game, save_path):
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    screen.keypad(True)
    movement = {
        curses.KEY_UP: (0, -1), ord("w"): (0, -1),
        curses.KEY_LEFT: (-1, 0), ord("a"): (-1, 0),
        curses.KEY_DOWN: (0, 1), ord("s"): (0, 1),
        curses.KEY_RIGHT: (1, 0), ord("d"): (1, 0),
    }
    while True:
        draw(screen, curses, game)
        key = screen.getch()
        previous_status = game.status
        if key == ord("q"):
            return
        if key == ord("n"):
            game = Game(generate_level(game.level.name, new_seed()))
        elif key == ord("k"):
            try:
                save_game(game, save_path)
                game.message = f"Saved to {save_path.name}."
            except OSError as error:
                game.message = f"Save failed: {error.strerror or error}."
        elif key == ord("l"):
            try:
                game = load_game(save_path)
                previous_status = game.status
            except (OSError, ValueError) as error:
                game.message = f"Load failed: {getattr(error, 'strerror', None) or error}."
        elif key in movement:
            game.move(movement[key])
        elif key == ord("f"):
            game.scan()
        elif key == ord(" "):
            game.wait()
        if previous_status != "lost" and game.status == "lost":
            draw(screen, curses, game)
            open_lose_redirect()
