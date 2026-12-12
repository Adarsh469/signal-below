"""Save and restore a versioned JSON snapshot."""

import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from .engine import MAX_HEALTH, MAX_POWER, Game
from .generation import generate_level
from .levels import Level, Point, load_level

SAVE_VERSION = 2


def save_game(game: Game, path: Path):
    payload = {
        "version": SAVE_VERSION,
        "level": game.level.name,
        "seed": game.level.seed,
        "position": game.position,
        "health": game.health,
        "power": game.power,
        "turn": game.turn,
        "cores": sorted(game.cores),
        "batteries": sorted(game.batteries),
        "drones": sorted(game.drones),
        "seen": sorted(game.seen),
    }
    # Write in the same directory so the completed file can replace the old save.
    temporary = None
    try:
        with NamedTemporaryFile(
            dir=path.parent, prefix=f".{path.name}.", delete=False, mode="w", encoding="utf-8"
        ) as stream:
            temporary = Path(stream.name)
            json.dump(payload, stream, indent=2)
            stream.write("\n")
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def read_point(value, level: Level, label: str, walkable=True) -> Point:
    if not isinstance(value, list) or len(value) != 2 or any(type(n) is not int for n in value):
        raise ValueError(f"Save has an invalid {label} coordinate")
    point = value[0], value[1]
    valid = level.walkable(point) if walkable else level.inside(point)
    if not valid:
        raise ValueError(f"Save has an out-of-bounds {label} coordinate")
    return point


def read_points(data: dict, level: Level, label: str, walkable=True) -> set[Point]:
    values = data.get(label)
    if not isinstance(values, list):
        raise ValueError(f"Save has invalid {label}")
    points = {read_point(value, level, label, walkable) for value in values}
    if len(points) != len(values):
        raise ValueError(f"Save has duplicate {label} coordinates")
    return points


def read_counter(data: dict, label: str, maximum=None) -> int:
    value = data.get(label)
    if type(value) is not int or value < 0 or (maximum is not None and value > maximum):
        raise ValueError(f"Save has an invalid {label} value")
    return value


def load_game(path: Path) -> Game:
    with path.open(encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] not in (1, SAVE_VERSION):
        raise ValueError("Unsupported save version")
    name = data.get("level")
    seed = data.get("seed") if data["version"] == SAVE_VERSION else None
    if seed is not None and type(seed) is not int:
        raise ValueError("Save has an invalid level seed")
    level = load_level(name) if seed is None else generate_level(name, seed)
    game = Game(level)
    game.position = read_point(data.get("position"), level, "player")
    game.health = read_counter(data, "health", MAX_HEALTH)
    game.power = read_counter(data, "power", MAX_POWER)
    game.turn = read_counter(data, "turn")
    game.cores = read_points(data, level, "cores")
    game.batteries = read_points(data, level, "batteries")
    game.drones = read_points(data, level, "drones")
    game.seen = read_points(data, level, "seen", walkable=False)
    if not game.cores <= level.cores or not game.batteries <= level.batteries:
        raise ValueError("Save has pickups that do not belong to this sector")
    if game.position in game.drones or len(game.drones) > len(level.drones):
        raise ValueError("Save has an invalid drone layout")
    game.seen.update(game.visible())
    game.message = "Saved game loaded."
    return game
