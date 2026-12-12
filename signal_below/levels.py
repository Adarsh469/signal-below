"""Read and validate the station maps."""

from dataclasses import dataclass
from pathlib import Path

Point = tuple[int, int]
DIRECTIONS = ((0, -1), (-1, 0), (0, 1), (1, 0))
LEVELS = ("cargo", "reactor")
MARKERS = "#.@ECBD"


def neighbors(point: Point):
    x, y = point
    for dx, dy in DIRECTIONS:
        yield x + dx, y + dy


@dataclass(frozen=True)
class Level:
    name: str
    layout: tuple[str, ...]
    start: Point
    exit: Point
    cores: frozenset[Point]
    batteries: frozenset[Point]
    drones: tuple[Point, ...]
    seed: int | None = None

    def inside(self, point: Point) -> bool:
        x, y = point
        return 0 <= y < len(self.layout) and 0 <= x < len(self.layout[0])

    def walkable(self, point: Point) -> bool:
        x, y = point
        return self.inside(point) and self.layout[y][x] != "#"


def parse_level(name: str, text: str, seed: int | None = None) -> Level:
    rows = tuple(text.splitlines())
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError(f"{name}: map must be a nonempty rectangle")
    marks = {marker: [] for marker in MARKERS}
    for y, row in enumerate(rows):
        for x, marker in enumerate(row):
            if marker not in marks:
                raise ValueError(f"{name}: unknown map symbol {marker!r}")
            if (x in (0, len(row) - 1) or y in (0, len(rows) - 1)) and marker != "#":
                raise ValueError(f"{name}: map needs a walled boundary")
            marks[marker].append((x, y))
    if len(marks["@"]) != 1 or len(marks["E"]) != 1 or not marks["C"]:
        raise ValueError(f"{name}: map needs one start, one exit and at least one core")
    layout = tuple("".join("#" if cell == "#" else "." for cell in row) for row in rows)
    level = Level(name, layout, marks["@"][0], marks["E"][0], frozenset(marks["C"]),
                  frozenset(marks["B"]), tuple(marks["D"]), seed)
    reached = {level.start}
    frontier = [level.start]
    while frontier:
        for point in neighbors(frontier.pop()):
            if level.walkable(point) and point not in reached:
                reached.add(point)
                frontier.append(point)
    if not ({level.exit} | level.cores | level.batteries | set(level.drones)) <= reached:
        raise ValueError(f"{name}: a map marker is unreachable")
    return level


def load_level(name: str) -> Level:
    if name not in LEVELS:
        raise ValueError(f"Unknown sector: {name}")
    path = Path(__file__).with_name("maps") / f"{name}.txt"
    return parse_level(name, path.read_text(encoding="utf-8"))
