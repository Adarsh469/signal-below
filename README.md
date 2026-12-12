# Signal Below

Signal Below is a turn-based terminal game. Explore an abandoned station,
recover every data core, and reach the lift before you lose power or health.
Drones patrol slowly and chase you when they spot you in an unobstructed
corridor. Break line of sight by turning a corner. Any contact costs one health
and sends you back to the entrance with your collected cores intact.

## Run

Use Python 3.10 or newer in a terminal of at least 58 columns by 20 rows.
Linux and macOS use Python's standard-library `curses`. A native Windows
Python installation needs `windows-curses` (`python -m pip install windows-curses`).

```bash
python3 -m signal_below
python3 -m signal_below --level reactor
python3 -m signal_below --level reactor --seed 314
```

## Windows PowerShell

From the project folder, create a virtual environment and run the game with its
Python executable:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install windows-curses
.\.venv\Scripts\python.exe -m signal_below
```

For later sessions, you can run the final command using the same environment.

## Controls

| Key | Action |
| --- | --- |
| Arrows or WASD | Move |
| Space | Wait one turn |
| F | Scan nearby corridors for five power |
| K / L | Save or load |
| N / Q | Generate a new seed or quit |

Movement and waiting each use one power. Battery pickups can restore up
to 25 power. The lift opens
once every core in the sector has been collected.
Each new run picks a random 32-bit seed. The terminal displays the seed.
Passing the same sector and seed rebuilds the same layout and spawns.
The default save is `signal-below-save.json`. Resume with
`python3 -m signal_below --resume`, or specify a separate path with `--save-file`.

## Project layout

| File | Role |
| --- | --- |
| `signal_below/__main__.py` | Command-line startup |
| `signal_below/engine.py` | Turns, combat, power, pickups, and visibility |
| `signal_below/drones.py` | Drone patrols, line of sight, and pursuit |
| `signal_below/generation.py` | Seeded layouts and spawn placement |
| `signal_below/levels.py` | Map parsing and validation |
| `signal_below/maps/` | Original maps used by older saves |
| `signal_below/storage.py` | Versioned JSON saves |
| `signal_below/terminal.py` | Terminal rendering and controls |
