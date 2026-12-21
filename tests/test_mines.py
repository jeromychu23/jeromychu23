import copy
import unittest

from scripts.mines import DEFAULT_MINES, new_game, parse_move, reveal, render, update_readme


class MinesTest(unittest.TestCase):
    def state(self):
        return {"mines": sorted(DEFAULT_MINES), "revealed": [], "status": "playing", "moves": 0}

    def test_strict_move_parser(self):
        self.assertEqual(parse_move("mine: a1"), "A1")
        for bad in ("mine: A0", "please mine: A1", "mine: A1; echo nope"):
            with self.assertRaises(ValueError):
                parse_move(bad)

    def test_mine_loses_and_reveals_mines(self):
        state = reveal(self.state(), "B3")
        self.assertEqual(state["status"], "lost")
        self.assertEqual(set(state["revealed"]), DEFAULT_MINES)

    def test_safe_cell_reveals(self):
        state = reveal(self.state(), "A1")
        self.assertIn("A1", state["revealed"])
        self.assertEqual(state["moves"], 1)

    def test_finished_game_ignores_moves(self):
        state = self.state()
        state["status"] = "won"
        self.assertEqual(reveal(copy.deepcopy(state), "A1"), state)

    def test_repeat_move_is_ignored(self):
        state = reveal(self.state(), "A1")
        moves = state["moves"]
        reveal(state, "A1")
        self.assertEqual(state["moves"], moves)

    def test_new_game_makes_restart_move_safe(self):
        game = new_game("A1", __import__("random").Random(7))
        self.assertNotIn("A1", game["mines"])
        self.assertEqual(len(game["mines"]), 9)

    def test_render_has_safe_prefilled_issue_link(self):
        board = render(self.state(), "someone")
        self.assertIn("someone/someone/issues/new?title=mine%3A%20A1", board)

    def test_update_readme_only_replaces_marker_body(self):
        source = "before\n<!-- BOARD:START -->\nold\n<!-- BOARD:END -->\nafter\n"
        self.assertEqual(
            update_readme(source, "new"),
            "before\n<!-- BOARD:START -->\nnew\n<!-- BOARD:END -->\nafter\n",
        )


if __name__ == "__main__":
    unittest.main()
