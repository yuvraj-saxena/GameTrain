"""Regression tests for the current chess_legal_moves.py implementation.

Place this file in the same directory as chess_ingame.py and
chess_legal_moves.py, then run:
    python test_legal_moves_revised.py

Piece geometry tests call check_move(..., pawn_check=False, recursion=False)
so they test movement rules independently from king-safety validation.
Full legal-move tests use the normal recursive path.
"""

import sys
import traceback
from pathlib import Path

# Make imports work when this test file is placed beside the engine files.
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import chess_ingame as ci
import chess_legal_moves as lm

PIECES = {piece["rep"]: piece for piece in ci.game_piece}

passed = 0
failed = 0
failed_tests = []


def put(rep, pos):
    """Move a known piece to pos; refuse to overwrite another piece."""
    piece = PIECES[rep]
    old_x, old_y = piece["pos"]

    if 0 <= old_x < 8 and 0 <= old_y < 8:
        if ci.game_board[old_y][old_x] is piece:
            ci.game_board[old_y][old_x] = 0

    x, y = pos
    if not (0 <= x < 8 and 0 <= y < 8):
        raise AssertionError(f"Invalid test square: {pos}")

    occupant = ci.game_board[y][x]
    if occupant != 0 and occupant is not piece:
        raise AssertionError(
            f"Cannot put {rep} at {pos}: occupied by {occupant['rep']}"
        )

    piece["pos"] = pos
    ci.game_board[y][x] = piece
    return piece


def reset_board():
    """Clear the board and place both kings on safe, non-conflicting squares."""
    for row in ci.game_board:
        for x in range(8):
            row[x] = 0

    for piece in ci.game_piece:
        piece["pos"] = (-1, -1)

    if hasattr(ci, "Turn"):
        ci.Turn = 0

    # Deliberately avoid (0,0), so rook/bishop test setup cannot collide
    # with the default white king square. Tests may relocate either king.
    put("KW", (4, 0))
    put("KB", (0, 7))


def pseudo(move, rep):
    """Test piece movement only; do not run king-safety recursion."""
    return lm.check_move(move, PIECES[rep], ci.game_board, False, False)


def legal(move, rep):
    """Test the complete move path, including pawn_check_king/check_place."""
    return lm.check_move(move, PIECES[rep], ci.game_board)


def expect(result, wanted):
    actual = result[0] if isinstance(result, tuple) else bool(result)
    assert actual == wanted, (
        f"expected {wanted}, got {actual}; result={result}"
    )


def snapshot():
    return (
        [row[:] for row in ci.game_board],
        {piece["rep"]: piece["pos"] for piece in ci.game_piece},
    )


def assert_snapshot(before):
    board_before, positions_before = before
    for y in range(8):
        for x in range(8):
            assert ci.game_board[y][x] is board_before[y][x], (
                f"board cell {(x, y)} changed during validation"
            )
    positions_now = {piece["rep"]: piece["pos"] for piece in ci.game_piece}
    assert positions_now == positions_before, (
        "one or more piece positions changed during validation"
    )


def test(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"[PASS] {name}")
    except Exception as exc:
        failed += 1
        failed_tests.append(name)
        print(f"[FAIL] {name}: {type(exc).__name__}: {exc}")
        traceback.print_exc()


# ---------------------------------------------------------------------------
# Piece movement geometry (recursion=False)
# ---------------------------------------------------------------------------

def knight_movement_geometry():
    reset_board()
    put("NW1", (3, 3))
    expect(pseudo((4, 5), "NW1"), True)
    expect(pseudo((5, 5), "NW1"), False)


def knight_jumps_and_captures():
    reset_board()
    put("NW1", (3, 3))
    put("PW1", (3, 4))       # occupied square does not block a knight
    put("PB1", (4, 5))       # enemy piece can be captured
    expect(pseudo((4, 5), "NW1"), True)


def knight_cannot_capture_friendly():
    reset_board()
    put("NW1", (3, 3))
    put("PW1", (4, 5))
    expect(pseudo((4, 5), "NW1"), False)


def rook_movement_and_blocking():
    reset_board()
    put("RW1", (0, 0))
    expect(pseudo((0, 6), "RW1"), True)
    put("PW1", (0, 3))
    expect(pseudo((0, 2), "RW1"), True)
    expect(pseudo((0, 5), "RW1"), False)
    expect(pseudo((3, 3), "RW1"), False)


def rook_captures_first_enemy_only():
    reset_board()
    put("RW1", (0, 0))
    put("PB1", (0, 3))
    put("PB2", (0, 5))
    expect(pseudo((0, 3), "RW1"), True)
    expect(pseudo((0, 5), "RW1"), False)


def bishop_movement_and_blocking():
    reset_board()
    put("BW1", (0, 0))
    expect(pseudo((5, 5), "BW1"), True)
    expect(pseudo((0, 5), "BW1"), False)
    put("PW1", (2, 2))
    expect(pseudo((4, 4), "BW1"), False)


def queen_movement():
    reset_board()
    put("QW", (3, 3))
    expect(pseudo((7, 3), "QW"), True)
    expect(pseudo((3, 7), "QW"), True)
    expect(pseudo((7, 7), "QW"), True)
    expect(pseudo((5, 6), "QW"), False)


def white_pawn_movement_and_capture():
    reset_board()
    put("PW1", (3, 1))
    expect(pseudo((3, 2), "PW1"), True)
    expect(pseudo((3, 3), "PW1"), True)
    put("PB1", (4, 2))
    expect(pseudo((4, 2), "PW1"), True)
    expect(pseudo((2, 2), "PW1"), False)


def black_pawn_movement_and_capture():
    reset_board()
    put("PB1", (3, 6))
    expect(pseudo((3, 5), "PB1"), True)
    expect(pseudo((3, 4), "PB1"), True)
    put("PW1", (4, 5))
    expect(pseudo((4, 5), "PB1"), True)


def pawn_blocked_by_piece():
    reset_board()
    put("PW1", (3, 1))
    put("PB1", (3, 2))
    expect(pseudo((3, 2), "PW1"), False)
    expect(pseudo((3, 3), "PW1"), False)


def king_one_square_and_bounds():
    reset_board()
    expect(pseudo((5, 0), "KW"), True)
    expect(pseudo((6, 0), "KW"), False)


# ---------------------------------------------------------------------------
# Verify pawn_check_king passes the friendly king's OLD square as piece_pos.
# These tests stub check_place only to inspect its arguments and avoid mixing
# coordinate-flow verification with the attack-detection tests below.
# ---------------------------------------------------------------------------

def pawn_check_king_passes_stationary_king_origin_for_rook_move():
    reset_board()
    put("RW1", (0, 2))
    observed = []
    real_check_place = lm.check_place

    def recording_check_place(game_pieces, move, board, color, piece_pos):
        observed.append((move, color, piece_pos))
        return True

    lm.check_place = recording_check_place
    try:
        result = lm.pawn_check_king((0, 3), PIECES["RW1"], ci.game_board)
    finally:
        lm.check_place = real_check_place

    assert result is True
    assert observed == [((4, 0), "W", (4, 0))], observed
    assert PIECES["RW1"]["pos"] == (0, 2)
    assert ci.game_board[2][0] is PIECES["RW1"]
    assert ci.game_board[3][0] == 0


def pawn_check_king_passes_king_old_square_for_king_move():
    reset_board()
    observed = []
    real_check_place = lm.check_place

    def recording_check_place(game_pieces, move, board, color, piece_pos):
        observed.append((move, color, piece_pos))
        return True

    lm.check_place = recording_check_place
    try:
        result = lm.pawn_check_king((5, 1), PIECES["KW"], ci.game_board)
    finally:
        lm.check_place = real_check_place

    assert result is True
    assert observed == [((5, 1), "W", (4, 0))], observed
    assert PIECES["KW"]["pos"] == (4, 0)
    assert ci.game_board[0][4] is PIECES["KW"]
    assert ci.game_board[1][5] == 0


# ---------------------------------------------------------------------------
# Full king-safety checks
# ---------------------------------------------------------------------------

def king_cannot_move_into_rook_attack():
    reset_board()
    put("RB1", (4, 7))
    expect(legal((4, 1), "KW"), False)


def king_captures_undefended_piece():
    reset_board()
    put("KW", (4, 4))
    put("PB1", (5, 5))
    expect(legal((5, 5), "KW"), True)


def king_cannot_capture_defended_piece():
    reset_board()
    put("KW", (4, 4))
    put("PB1", (5, 5))
    put("RB1", (5, 7))
    expect(legal((5, 5), "KW"), False)


def check_place_detects_rook_attack():
    reset_board()
    put("KW", (3, 3))
    put("RB1", (4, 7))
    assert lm.check_place(
        ci.game_piece, (4, 3), ci.game_board, "W", (3, 3)
    ) is False


def check_place_detects_knight_attack():
    reset_board()
    put("KW", (3, 4))
    put("NB1", (3, 6))
    assert lm.check_place(
        ci.game_piece, (4, 4), ci.game_board, "W", (3, 4)
    ) is False


def check_place_detects_pawn_attack():
    reset_board()
    put("KW", (3, 4))
    put("PB1", (3, 5))
    assert lm.check_place(
        ci.game_piece, (4, 4), ci.game_board, "W", (3, 4)
    ) is False


def check_place_does_not_report_distant_rook_as_attack():
    reset_board()
    put("KW", (3, 4))
    put("RB1", (6, 5))
    assert lm.check_place(
        ci.game_piece, (4, 4), ci.game_board, "W", (3, 4)
    ) is True


def non_king_move_with_stationary_king_does_not_raise():
    """A normal non-king move leaves king_pos == piece_pos.

    This is a regression test for check_place's opposing-king branch. The
    current check_place always calls check_penultimate, whose check_l lookup
    has no (0, 0) entry. The test should pass once that dispatch is corrected;
    it is intentionally not worked around by adding a (0, 0) dictionary key.
    """
    reset_board()
    put("RW1", (0, 2))
    result = legal((0, 3), "RW1")
    expect(result, True)


# ---------------------------------------------------------------------------
# Pins, state restoration, and make_move
# ---------------------------------------------------------------------------

def pinned_rook_cannot_leave_file():
    reset_board()
    put("RW1", (4, 1))
    put("RB1", (4, 7))
    expect(legal((3, 1), "RW1"), False)


def pinned_rook_can_stay_on_file():
    reset_board()
    put("RW1", (4, 1))
    put("RB1", (4, 7))
    expect(legal((4, 2), "RW1"), True)


def rook_blocks_check():
    reset_board()
    put("RB1", (4, 7))
    put("RW1", (0, 1))
    expect(legal((4, 1), "RW1"), True)


def rook_captures_checking_rook():
    reset_board()
    put("RB1", (4, 7))
    put("RW1", (4, 5))
    expect(legal((4, 7), "RW1"), True)


def validation_restores_board_and_positions():
    reset_board()
    put("RW1", (0, 0))
    put("PB1", (0, 3))
    before = snapshot()
    try:
        legal((0, 3), "RW1")
    finally:
        # This also checks restoration if validation raises partway through.
        assert_snapshot(before)


def successful_capture_updates_state():
    reset_board()
    put("KW", (7, 0))
    put("RW1", (0, 0))
    put("PB1", (0, 3))
    moved, captured = lm.make_move((0, 3), PIECES["RW1"], ci.game_board)
    assert moved is True
    assert captured is PIECES["PB1"]
    assert PIECES["RW1"]["pos"] == (0, 3)
    assert PIECES["PB1"]["pos"] == (-1, -1)
    assert ci.game_board[3][0] is PIECES["RW1"]


def invalid_move_preserves_state():
    reset_board()
    put("RW1", (0, 0))
    before = snapshot()
    moved, captured = lm.make_move((1, 1), PIECES["RW1"], ci.game_board)
    assert moved is False and captured is None
    assert_snapshot(before)


TESTS = [
    ("Knight movement geometry", knight_movement_geometry),
    ("Knight jumps and captures", knight_jumps_and_captures),
    ("Knight cannot capture friendly", knight_cannot_capture_friendly),
    ("Rook movement and blocking", rook_movement_and_blocking),
    ("Rook captures first enemy only", rook_captures_first_enemy_only),
    ("Bishop movement and blocking", bishop_movement_and_blocking),
    ("Queen movement", queen_movement),
    ("White pawn movement and capture", white_pawn_movement_and_capture),
    ("Black pawn movement and capture", black_pawn_movement_and_capture),
    ("Pawn blocked by piece", pawn_blocked_by_piece),
    ("King one square and bounds", king_one_square_and_bounds),
    ("pawn_check_king passes stationary king origin", pawn_check_king_passes_stationary_king_origin_for_rook_move),
    ("pawn_check_king passes king old square", pawn_check_king_passes_king_old_square_for_king_move),
    ("King cannot move into rook attack", king_cannot_move_into_rook_attack),
    ("King captures undefended piece", king_captures_undefended_piece),
    ("King cannot capture defended piece", king_cannot_capture_defended_piece),
    ("check_place detects rook attack (5 args)", check_place_detects_rook_attack),
    ("check_place detects knight attack (5 args)", check_place_detects_knight_attack),
    ("check_place detects pawn attack (5 args)", check_place_detects_pawn_attack),
    ("check_place ignores distant rook attack", check_place_does_not_report_distant_rook_as_attack),
    ("Non-king move with stationary king does not raise", non_king_move_with_stationary_king_does_not_raise),
    ("Pinned rook cannot leave file", pinned_rook_cannot_leave_file),
    ("Pinned rook can stay on file", pinned_rook_can_stay_on_file),
    ("Rook blocks check", rook_blocks_check),
    ("Rook captures checking rook", rook_captures_checking_rook),
    ("Validation restores board and positions", validation_restores_board_and_positions),
    ("Successful capture updates state", successful_capture_updates_state),
    ("Invalid move preserves state", invalid_move_preserves_state),
]


if __name__ == "__main__":
    print("\n========== CHESS ENGINE TEST SUITE (5-ARG check_place) ==========\n")
    for name, fn in TESTS:
        test(name, fn)

    print("\n===============================================================")
    print(f"TOTAL:  {passed + failed}")
    print(f"PASSED: {passed}")
    print(f"FAILED: {failed}")
    if failed_tests:
        print("\nFAILED TESTS:")
        for name in failed_tests:
            print(" -", name)
    else:
        print("\nALL TESTS PASSED!")
