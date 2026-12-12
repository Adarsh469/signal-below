"""Patrol drones chase targets they can reach within a few steps."""

from collections import deque

from .levels import Level, Point, neighbors

CHASE_DISTANCE = 6


def chase_step(level: Level, origin: Point, target: Point, blocked: set[Point]) -> Point:
    if origin == target:
        return origin
    queue = deque([(origin, origin, 0)])
    seen = {origin}
    while queue:
        point, first, distance = queue.popleft()
        if distance == CHASE_DISTANCE:
            continue
        for step in neighbors(point):
            if step in seen or step in blocked or not level.walkable(step):
                continue
            first_step = step if distance == 0 else first
            if step == target:
                return first_step
            seen.add(step)
            queue.append((step, first_step, distance + 1))
    return origin


def sees_player(level: Level, origin: Point, target: Point) -> bool:
    """Drones can spot a player in the same unobstructed corridor."""
    dx, dy = target[0] - origin[0], target[1] - origin[1]
    distance = abs(dx) + abs(dy)
    if (dx and dy) or not 0 < distance <= CHASE_DISTANCE:
        return False
    step_x = (dx > 0) - (dx < 0)
    step_y = (dy > 0) - (dy < 0)
    return all(level.walkable((origin[0] + step_x * step, origin[1] + step_y * step))
               for step in range(1, distance + 1))


def patrol_step(level: Level, origin: Point, blocked: set[Point], turn: int) -> Point:
    if turn % 2:
        return origin
    steps = tuple(neighbors(origin))
    offset = (turn // 2) % len(steps)
    for point in steps[offset:] + steps[:offset]:
        if point not in blocked and level.walkable(point):
            return point
    return origin
