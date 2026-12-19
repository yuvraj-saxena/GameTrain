
import traceback

import chess_ingame as ci
from chess_legal_moves import check_move, make_move, check_place


# ============================================================
# TEST SETUP
# ============================================================

PIECES = {piece["rep"]: piece for piece in ci.game_piece}

passed = 0
failed = 0
failed_tests = []


def reset_board(place_kings=True):
    """Clear board and deactivate every registered piece."""
    for y in range(8):
        for x in range(8):
            ci.game_board[y][x] = 0

    for piece in ci.game_piece:
        piece["pos"] = (-1, -1)

    ci.Turn = 0

    if place_kings:
        put("KW", (0, 0))
        put("KB", (7, 7))


def put(rep, pos):
    """Place or safely relocate an existing registered piece."""
    piece = PIECES[rep]
    x, y = pos

    if not (0 <= x < 8 and 0 <= y < 8):
        raise ValueError(f"Invalid square: {pos}")

    # Remove the piece from its previous square, if present.
    old_x, old_y = piece["pos"]

    if 0 <= old_x < 8 and 0 <= old_y < 8:
        if ci.game_board[old_y][old_x] is piece:
            ci.game_board[old_y][old_x] = 0

    # Do not silently overwrite another piece.
    if ci.game_board[y][x] != 0:
        raise ValueError(
            f"Square {pos} is occupied by "
            f"{ci.game_board[y][x]['rep']}"
        )

    piece["pos"] = pos
    ci.game_board[y][x] = piece
    return piece


def result_is_valid(result):
    """check_move returns (boolean, captured_piece)."""
    if isinstance(result, tuple):
        return result[0]
    return bool(result)


def pseudo(move, rep):
    """Test piece movement geometry without king-safety checks."""
    return check_move(
        move,
        PIECES[rep],
        ci.game_board,
        False,
        False
    )


def legal(move, rep):
    """Test a complete move, including king safety."""
    return check_move(
        move,
        PIECES[rep],
        ci.game_board
    )


def expect_move(result, expected):
    actual = result_is_valid(result)

    if actual != expected:
        raise AssertionError(
            f"Expected {expected}, got {actual}. Result: {result}"
        )


def run_test(name, function):
    global passed, failed

    try:
        function()
        passed += 1
        print(f"[PASS] {name}")

    except Exception as error:
        failed += 1
        failed_tests.append(name)

        print(f"\n[FAIL] {name}")
        print(f"ERROR: {type(error).__name__}: {error}")
        traceback.print_exc()


# ============================================================
# KNIGHT TESTS
# ============================================================

def knight_valid():
    reset_board(False)
    put("NW1", (3, 3))
    expect_move(pseudo((4, 5), "NW1"), True)


def knight_invalid():
    reset_board(False)
    put("NW1", (3, 3))
    expect_move(pseudo((4, 4), "NW1"), False)


def knight_jumps_over_pieces():
    reset_board(False)
    put("NW1", (3, 3))
    put("PW1", (3, 4))
    expect_move(pseudo((4, 5), "NW1"), True)


def knight_capture():
    reset_board(False)
    put("NW1", (3, 3))
    put("PB1", (4, 5))
    expect_move(pseudo((4, 5), "NW1"), True)


def knight_cannot_capture_friendly():
    reset_board(False)
    put("NW1", (3, 3))
    put("PW1", (4, 5))
    expect_move(pseudo((4, 5), "NW1"), False)


# ============================================================
# ROOK TESTS
# ============================================================

def rook_horizontal():
    reset_board(False)
    put("RW1", (0, 3))
    expect_move(pseudo((7, 3), "RW1"), True)


def rook_vertical():
    reset_board(False)
    put("RW1", (3, 0))
    expect_move(pseudo((3, 7), "RW1"), True)


def rook_diagonal_invalid():
    reset_board(False)
    put("RW1", (0, 0))
    expect_move(pseudo((3, 3), "RW1"), False)


def rook_blocked_by_friendly():
    reset_board(False)
    put("RW1", (0, 0))
    put("PW1", (0, 3))
    expect_move(pseudo((0, 5), "RW1"), False)


def rook_blocked_by_enemy():
    reset_board(False)
    put("RW1", (0, 0))
    put("PB1", (0, 3))
    expect_move(pseudo((0, 5), "RW1"), False)


def rook_captures_first_enemy():
    reset_board(False)
    put("RW1", (0, 0))
    put("PB1", (0, 3))
    put("PB2", (0, 5))
    expect_move(pseudo((0, 3), "RW1"), True)


# ============================================================
# BISHOP TESTS
# ============================================================

def bishop_diagonal():
    reset_board(False)
    put("BW1", (0, 0))
    expect_move(pseudo((5, 5), "BW1"), True)


def bishop_straight_invalid():
    reset_board(False)
    put("BW1", (0, 0))
    expect_move(pseudo((0, 5), "BW1"), False)


def bishop_blocked():
    reset_board(False)
    put("BW1", (0, 0))
    put("PW1", (2, 2))
    expect_move(pseudo((4, 4), "BW1"), False)


def bishop_capture():
    reset_board(False)
    put("BW1", (0, 0))
    put("PB1", (3, 3))
    expect_move(pseudo((3, 3), "BW1"), True)


# ============================================================
# QUEEN TESTS
# ============================================================

def queen_horizontal():
    reset_board(False)
    put("QW", (3, 3))
    expect_move(pseudo((7, 3), "QW"), True)


def queen_vertical():
    reset_board(False)
    put("QW", (3, 3))
    expect_move(pseudo((3, 7), "QW"), True)


def queen_diagonal():
    reset_board(False)
    put("QW", (3, 3))
    expect_move(pseudo((7, 7), "QW"), True)


def queen_invalid():
    reset_board(False)
    put("QW", (3, 3))
    expect_move(pseudo((5, 6), "QW"), False)


def queen_blocked():
    reset_board(False)
    put("QW", (0, 0))
    put("PW1", (2, 2))
    expect_move(pseudo((4, 4), "QW"), False)


# ============================================================
# PAWN TESTS
# ============================================================

def white_pawn_one_step():
    reset_board(False)
    put("PW1", (3, 1))
    expect_move(pseudo((3, 2), "PW1"), True)


def white_pawn_two_steps():
    reset_board(False)
    put("PW1", (3, 1))
    expect_move(pseudo((3, 3), "PW1"), True)


def white_pawn_cannot_double_after_start():
    reset_board(False)
    put("PW1", (3, 2))
    expect_move(pseudo((3, 4), "PW1"), False)


def white_pawn_blocked():
    reset_board(False)
    put("PW1", (3, 1))
    put("PB1", (3, 2))
    expect_move(pseudo((3, 2), "PW1"), False)


def white_pawn_capture():
    reset_board(False)
    put("PW1", (3, 3))
    put("PB1", (4, 4))
    expect_move(pseudo((4, 4), "PW1"), True)


def white_pawn_cannot_capture_forward():
    reset_board(False)
    put("PW1", (3, 3))
    put("PB1", (3, 4))
    expect_move(pseudo((3, 4), "PW1"), False)


def white_pawn_attacks_empty_diagonal():
    reset_board(False)
    put("PW1", (3, 3))
    expect_move(pseudo((4, 4), "PW1"), False)


def black_pawn_one_step():
    reset_board(False)
    put("PB1", (3, 6))
    expect_move(pseudo((3, 5), "PB1"), True)


def black_pawn_two_steps():
    reset_board(False)
    put("PB1", (3, 6))
    expect_move(pseudo((3, 4), "PB1"), True)


def black_pawn_capture():
    reset_board(False)
    put("PB1", (3, 4))
    put("PW1", (4, 3))
    expect_move(pseudo((4, 3), "PB1"), True)


def pawn_at_final_rank_does_not_crash():
    reset_board(False)

    put("PW1", (3, 7))
    expect_move(pseudo((3, 8), "PW1"), False)

    reset_board(False)

    put("PB1", (3, 0))
    expect_move(pseudo((3, -1), "PB1"), False)


# ============================================================
# KING TESTS
# ============================================================

def king_one_square():
    reset_board()
    expect_move(pseudo((1, 0), "KW"), True)


def king_two_squares_invalid():
    reset_board()
    expect_move(pseudo((2, 0), "KW"), False)


def king_cannot_capture_friendly():
    reset_board()
    put("PW1", (1, 0))
    expect_move(pseudo((1, 0), "KW"), False)


def king_cannot_move_into_rook_attack():
    reset_board()
    put("KW", (4, 0))
    put("RB1", (4, 7))

    expect_move(legal((4, 1), "KW"), False)


def king_captures_undefended_piece():
    reset_board()
    put("KW", (4, 4))
    put("PB1", (5, 5))

    expect_move(legal((5, 5), "KW"), True)


def king_cannot_capture_defended_piece():
    reset_board()
    put("KW", (4, 4))
    put("PB1", (5, 5))
    put("RB1", (5, 7))

    expect_move(legal((5, 5), "KW"), False)


# ============================================================
# CHECK AND PIN TESTS
# ============================================================

def pinned_rook_cannot_leave_file():
    reset_board()

    put("KW", (4, 0))
    put("KB", (7, 7))
    put("RW1", (4, 1))
    put("RB1", (4, 7))

    expect_move(legal((3, 1), "RW1"), False)


def pinned_rook_can_stay_on_file():
    reset_board()

    put("KW", (4, 0))
    put("KB", (7, 7))
    put("RW1", (4, 1))
    put("RB1", (4, 7))

    expect_move(legal((4, 2), "RW1"), True)


def rook_blocks_check():
    reset_board()

    put("KW", (4, 0))
    put("KB", (7, 7))
    put("RB1", (4, 7))
    put("RW1", (0, 1))

    expect_move(legal((4, 1), "RW1"), True)


def rook_captures_checking_rook():
    reset_board()

    put("KW", (4, 0))
    put("KB", (7, 7))
    put("RB1", (4, 7))
    put("RW1", (4, 5))

    expect_move(legal((4, 7), "RW1"), True)


def discovered_attack_rejected():
    reset_board()

    put("KW", (4, 0))
    put("KB", (7, 7))
    put("RW1", (4, 1))
    put("RB1", (4, 7))

    expect_move(legal((3, 1), "RW1"), False)


# ============================================================
# BOARD STATE AND SIMULATION TESTS
# ============================================================

def successful_capture_updates_state():
    reset_board(False)

    put("KW", (7, 0))
    put("KB", (7, 7))
    put("RW1", (0, 0))
    put("PB1", (0, 3))

    moved, captured = make_move(
        (0, 3),
        PIECES["RW1"],
        ci.game_board
    )

    assert moved is True
    assert captured is PIECES["PB1"]
    assert PIECES["RW1"]["pos"] == (0, 3)
    assert PIECES["PB1"]["pos"] == (-1, -1)
    assert ci.game_board[3][0] is PIECES["RW1"]


def invalid_move_leaves_state_unchanged():
    reset_board(False)

    put("KW", (7, 0))
    put("KB", (7, 7))
    put("RW1", (0, 0))

    before_pos = PIECES["RW1"]["pos"]
    before_board = [row[:] for row in ci.game_board]

    moved, captured = make_move(
        (1, 1),
        PIECES["RW1"],
        ci.game_board
    )

    assert moved is False
    assert captured is None
    assert PIECES["RW1"]["pos"] == before_pos
    assert ci.game_board == before_board


def simulation_restores_board_after_capture_check():
    reset_board()

    put("KW", (4, 0))
    put("KB", (7, 7))
    put("RW1", (0, 0))
    put("PB1", (0, 3))

    before_board = [row[:] for row in ci.game_board]
    before_positions = {
        p["rep"]: p["pos"] for p in ci.game_piece
    }

    legal((0, 3), "RW1")

    assert ci.game_board == before_board

    after_positions = {
        p["rep"]: p["pos"] for p in ci.game_piece
    }

    assert before_positions == after_positions


# ============================================================
# CHECK DETECTION TESTS
# ============================================================

def enemy_rook_attacks_square():
    reset_board()

    put("KW", (0, 0))
    put("KB", (7, 7))
    put("RB1", (4, 7))

    assert check_place(
        ci.game_piece,
        (4, 3),
        ci.game_board,
        "W"
    ) is False


def enemy_knight_attacks_square():
    reset_board()

    put("KW", (0, 0))
    put("KB", (7, 7))
    put("NB1", (3, 6))

    assert check_place(
        ci.game_piece,
        (4, 4),
        ci.game_board,
        "W"
    ) is False


def enemy_pawn_attacks_square():
    reset_board()

    put("KW", (0, 0))
    put("KB", (7, 7))
    put("PB1", (3, 5))

    assert check_place(
        ci.game_piece,
        (4, 4),
        ci.game_board,
        "W"
    ) is False


def distant_enemy_piece_not_mistaken_for_king_attack():
    reset_board()

    put("KW", (0, 0))
    put("KB", (7, 7))
    put("RB1", (6, 5))

    assert check_place(
        ci.game_piece,
        (4, 4),
        ci.game_board,
        "W"
    ) is True


# ============================================================
# RUN ALL TESTS
# ============================================================

print("\n========== CHESS ENGINE TEST SUITE ==========\n")

tests = [
    # Knight
    ("Knight valid move", knight_valid),
    ("Knight invalid move", knight_invalid),
    ("Knight jumps over pieces", knight_jumps_over_pieces),
    ("Knight capture", knight_capture),
    ("Knight cannot capture friendly", knight_cannot_capture_friendly),

    # Rook
    ("Rook horizontal", rook_horizontal),
    ("Rook vertical", rook_vertical),
    ("Rook diagonal invalid", rook_diagonal_invalid),
    ("Rook blocked by friendly", rook_blocked_by_friendly),
    ("Rook blocked by enemy", rook_blocked_by_enemy),
    ("Rook captures first enemy", rook_captures_first_enemy),

    # Bishop
    ("Bishop diagonal", bishop_diagonal),
    ("Bishop straight invalid", bishop_straight_invalid),
    ("Bishop blocked", bishop_blocked),
    ("Bishop capture", bishop_capture),

    # Queen
    ("Queen horizontal", queen_horizontal),
    ("Queen vertical", queen_vertical),
    ("Queen diagonal", queen_diagonal),
    ("Queen invalid move", queen_invalid),
    ("Queen blocked", queen_blocked),

    # Pawns
    ("White pawn one step", white_pawn_one_step),
    ("White pawn two steps", white_pawn_two_steps),
    ("White pawn cannot double after start", white_pawn_cannot_double_after_start),
    ("White pawn blocked", white_pawn_blocked),
    ("White pawn capture", white_pawn_capture),
    ("White pawn cannot capture forward", white_pawn_cannot_capture_forward),
    ("White pawn attacks empty diagonal", white_pawn_attacks_empty_diagonal),
    ("Black pawn one step", black_pawn_one_step),
    ("Black pawn two steps", black_pawn_two_steps),
    ("Black pawn capture", black_pawn_capture),
    ("Pawn at final rank", pawn_at_final_rank_does_not_crash),

    # King
    ("King one square", king_one_square),
    ("King two squares invalid", king_two_squares_invalid),
    ("King cannot capture friendly", king_cannot_capture_friendly),
    ("King cannot move into rook attack", king_cannot_move_into_rook_attack),
    ("King captures undefended piece", king_captures_undefended_piece),
    ("King cannot capture defended piece", king_cannot_capture_defended_piece),

    # Pins and check
    ("Pinned rook cannot leave file", pinned_rook_cannot_leave_file),
    ("Pinned rook can stay on file", pinned_rook_can_stay_on_file),
    ("Rook blocks check", rook_blocks_check),
    ("Rook captures checking rook", rook_captures_checking_rook),
    ("Discovered attack rejected", discovered_attack_rejected),

    # State
    ("Successful capture updates state", successful_capture_updates_state),
    ("Invalid move leaves state unchanged", invalid_move_leaves_state_unchanged),
    ("Simulation restores board", simulation_restores_board_after_capture_check),

    # Attack detection
    ("Enemy rook attack detection", enemy_rook_attacks_square),
    ("Enemy knight attack detection", enemy_knight_attacks_square),
    ("Enemy pawn attack detection", enemy_pawn_attacks_square),
    ("Distant enemy piece not mistaken for king attack",
     distant_enemy_piece_not_mistaken_for_king_attack),
]

for name, function in tests:
    run_test(name, function)


print("\n=============================================")
print(f"TOTAL:  {passed + failed}")
print(f"PASSED: {passed}")
print(f"FAILED: {failed}")
print("=============================================")

if failed_tests:
    print("\nFAILED TESTS:")
    for name in failed_tests:
        print(f" - {name}")
else:
    print("\nALL TESTS PASSED!")
