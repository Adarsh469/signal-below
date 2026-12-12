"""Generate reproducible station layouts and spawn positions."""

from collections import deque
from random import Random
from secrets import randbits

from .levels import LEVELS, Point, neighbors, parse_level

WIDTH = 29
HEIGHT = 15
MAX_SEED = 2**32 - 1
# Reserve some of the starting power for detours around drones.
MAX_CLEAR_ROUTE = 67
BATTERY_COUNT = 4


def new_seed() -> int:
    return randbits(32)


def distances(floor: set[Point], origin: Point) -> dict[Point, int]:
    distance = {origin: 0}
    queue = deque([origin])
    while queue:
        tile = queue.popleft()
        for point in neighbors(tile):
            if point in floor and point not in distance:
                distance[point] = distance[tile] + 1
                queue.append(point)
    return distance


def cut_bulkheads(floor: set[Point], rng: Random, count: int):
    for _ in range(count):
        x, y = rng.randrange(2, WIDTH - 2), rng.randrange(2, HEIGHT - 2)
        dx, dy = rng.choice(((1, 0), (0, 1)))
        length = rng.randrange(2, 7)
        gap = rng.randrange(length)
        for step in range(length):
            if step == gap:
                continue
            tile = x + step * dx, y + step * dy
            if tile[0] < WIDTH - 2 and tile[1] < HEIGHT - 2:
                floor.discard(tile)


def choose_spawns(floor: set[Point], rng: Random, drone_count: int):
    start = rng.choice(sorted(p for p in floor if p[0] <= 4))
    reachable = distances(floor, start)
    if len(reachable) < 0.85 * len(floor):
        return None

    bands = [
        sorted(p for p in reachable if left <= p[0] <= right)
        for left, right in ((6, 11), (12, 17), (18, 23), (24, WIDTH - 2))
    ]
    if not all(bands):
        return None
    cores = [rng.choice(band) for band in bands[:3]]
    exit_point = rng.choice(bands[3])
    route = [start, *cores, exit_point]
    length = sum(distances(floor, first)[second] for first, second in zip(route, route[1:]))
    if length > MAX_CLEAR_ROUTE:
        return None

    available = set(reachable) - set(route)
    batteries = rng.sample(sorted(available), BATTERY_COUNT)
    available.difference_update(batteries)
    candidates = sorted(point for point in available if reachable[point] >= 10)
    if len(candidates) < drone_count:
        return None
    drones = rng.sample(candidates, drone_count)
    return set(reachable), {
        start: "@",
        exit_point: "E",
        **dict.fromkeys(cores, "C"),
        **dict.fromkeys(batteries, "B"),
        **dict.fromkeys(drones, "D"),
    }


def generate_level(name: str, seed: int):
    if name not in LEVELS:
        raise ValueError(f"Unknown sector: {name}")
    if not 0 <= seed <= MAX_SEED:
        raise ValueError(f"Seed must be between 0 and {MAX_SEED}")
    rng = Random(seed + LEVELS.index(name) * (MAX_SEED + 1))
    bulkheads, drone_count = (30, 2) if name == "cargo" else (43, 3)
    for _ in range(64):
        floor = {(x, y) for x in range(1, WIDTH - 1) for y in range(1, HEIGHT - 1)}
        cut_bulkheads(floor, rng, bulkheads)
        result = choose_spawns(floor, rng, drone_count)
        if result is not None:
            reachable, marks = result
            rows = [
                "".join(marks.get((x, y), ".") if (x, y) in reachable else "#" for x in range(WIDTH))
                for y in range(HEIGHT)
            ]
            return parse_level(name, "\n".join(rows), seed)
    raise ValueError(f"Could not build sector {name} with seed {seed}")
