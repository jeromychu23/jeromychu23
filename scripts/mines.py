#!/usr/bin/env python3
"""Small, deterministic, issue-driven Minesweeper for the profile README."""

from __future__ import annotations

import argparse
import json
import os
import random
import re
from pathlib import Path

ROWS = "ABCDEFGHI"
COLS = range(1, 10)
MOVE_RE = re.compile(r"^mine:\s*([A-I])([1-9])$", re.IGNORECASE)
DEFAULT_MINES = {"A9", "B3", "C7", "D1", "E5", "F8", "G2", "H6", "I4"}
START = "<!-- BOARD:START -->"
END = "<!-- BOARD:END -->"


def parse_move(title: str) -> str:
    match = MOVE_RE.fullmatch(title.strip())
    if not match:
        raise ValueError("Issue title must be exactly: mine: A1")
    return f"{match.group(1).upper()}{match.group(2)}"


def neighbours(cell: str) -> set[str]:
    row, col = ROWS.index(cell[0]), int(cell[1]) - 1
    return {
        f"{ROWS[r]}{c + 1}"
        for r in range(max(0, row - 1), min(9, row + 2))
        for c in range(max(0, col - 1), min(9, col + 2))
        if (r, c) != (row, col)
    }


def reveal(state: dict, cell: str) -> dict:
    if state["status"] != "playing":
        return state
    mines = set(state["mines"])
    revealed = set(state["revealed"])
    if cell in revealed:
        return state
    if cell in mines:
        state["status"] = "lost"
        revealed |= mines
    else:
        pending = [cell]
        while pending:
            current = pending.pop()
            if current in revealed or current in mines:
                continue
            revealed.add(current)
            if not (neighbours(current) & mines):
                pending.extend(neighbours(current) - revealed)
        if len(revealed) == 81 - len(mines):
            state["status"] = "won"
    state["revealed"] = sorted(revealed)
    state["moves"] = int(state.get("moves", 0)) + 1
    return state


def new_game(first_cell: str, rng=None) -> dict:
    """Create a fresh board while guaranteeing that the restart move is safe."""
    rng = rng or random.SystemRandom()
    candidates = [f"{row}{col}" for row in ROWS for col in COLS if f"{row}{col}" != first_cell]
    return {"mines": sorted(rng.sample(candidates, 9)), "revealed": [], "status": "playing", "moves": 0}


def cell_link(cell: str, username: str) -> str:
    title = f"mine%3A%20{cell}"
    return f"https://github.com/{username}/{username}/issues/new?title={title}"


def render(state: dict, username: str) -> str:
    mines, shown = set(state["mines"]), set(state["revealed"])
    header = "| |" + "|".join(str(col) for col in COLS) + "|"
    divider = "|-|" + "|".join("-" for _ in COLS) + "|"
    lines = [header, divider]
    for row in ROWS:
        cells = []
        for col in COLS:
            cell = f"{row}{col}"
            if cell not in shown:
                cells.append(f"[⬜]({cell_link(cell, username)})")
            elif cell in mines:
                cells.append("💥")
            else:
                count = len(neighbours(cell) & mines)
                cells.append("⬛" if count == 0 else f"{count}️⃣")
        lines.append(f"|{row}|" + "|".join(cells) + "|")
    result = {"playing": "Game in progress", "won": "You cleared the board! 🎉", "lost": "Mine hit! Pick a white square to restart."}[state["status"]]
    return f"**{result}** · Moves: {state.get('moves', 0)}\n\n" + "\n".join(lines)


def update_readme(text: str, board: str) -> str:
    if START not in text or END not in text:
        raise ValueError("README is missing BOARD markers")
    before, rest = text.split(START, 1)
    _, after = rest.split(END, 1)
    return f"{before}{START}\n{board}\n{END}{after}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", default="data/mines.json")
    parser.add_argument("--readme", default="README.md")
    parser.add_argument("--username", default=os.getenv("GITHUB_REPOSITORY_OWNER", "jeromychu23"))
    parser.add_argument("--title", default=os.getenv("ISSUE_TITLE"))
    args = parser.parse_args()

    state_path, readme_path = Path(args.state), Path(args.readme)
    state = json.loads(state_path.read_text())
    if args.title:
        cell = parse_move(args.title)
        if state["status"] != "playing" or not state["moves"]:
            state = new_game(cell)
        reveal(state, cell)
        state_path.write_text(json.dumps(state, indent=2) + "\n")
    board = render(state, args.username)
    readme_path.write_text(update_readme(readme_path.read_text(), board))
    print(board)


if __name__ == "__main__":
    main()
