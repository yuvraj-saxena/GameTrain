
import chess_ingame as ci
from chess_legal_moves import check_move, make_move


# ==========================================
# SAVE ORIGINAL STATE
# ==========================================

original_board = [row[:] for row in ci.game_board]
original_positions = {
    p["rep"]: p["pos"] for p in ci.game_piece
}


# ==========================================
# TEST HELPERS
# ==========================================

def clear_board():
    for row in ci.game_board:
        row[:] = [0] * 8

    for piece in ci.game_piece:
        piece["pos"] = (-1, -1)


# ==========================================
# TEST 1: KNIGHT MOVEMENT
# ==========================================

clear_board()

ci.NW1["pos"] = (3, 3)
ci.game_board[3][3] = ci.NW1

print("\n--- KNIGHT ---")
print("Knight valid move:",
      check_move((4, 5), ci.NW1, ci.game_board, False, False))

print("Knight invalid move:",
      check_move((5, 5), ci.NW1, ci.game_board, False, False))


# ==========================================
# TEST 2: ROOK BLOCKED BY FRIENDLY PIECE
# ==========================================

clear_board()

ci.RW1["pos"] = (3, 3)
ci.PW1["pos"] = (3, 5)

ci.game_board[3][3] = ci.RW1
ci.game_board[5][3] = ci.PW1

print("\n--- ROOK BLOCKING ---")
print("Rook blocked by friendly piece:",
      check_move((3, 6), ci.RW1, ci.game_board, False, False))


# ==========================================
# TEST 3: ROOK CAPTURE
# ==========================================

clear_board()

ci.RW1["pos"] = (3, 3)
ci.PB1["pos"] = (3, 5)

ci.game_board[3][3] = ci.RW1
ci.game_board[5][3] = ci.PB1

print("\n--- ROOK CAPTURE ---")
print("Rook captures enemy:",
      make_move((3, 5), ci.RW1, ci.game_board))

print("Captured pawn position:", ci.PB1["pos"])
print("Rook new position:", ci.RW1["pos"])
print("Destination contains rook:",
      ci.game_board[5][3] is ci.RW1)


# ==========================================
# TEST 4: BISHOP MOVEMENT
# ==========================================

clear_board()

ci.BW1["pos"] = (2, 2)
ci.game_board[2][2] = ci.BW1

print("\n--- BISHOP ---")
print("Bishop valid diagonal:",
      check_move((5, 5), ci.BW1, ci.game_board, False, False))

print("Bishop invalid straight:",
      check_move((2, 5), ci.BW1, ci.game_board, False, False))


# ==========================================
# TEST 5: QUEEN MOVEMENT
# ==========================================

clear_board()

ci.QW["pos"] = (3, 3)
ci.game_board[3][3] = ci.QW

print("\n--- QUEEN ---")
print("Queen horizontal:",
      check_move((7, 3), ci.QW, ci.game_board, False, False))

print("Queen diagonal:",
      check_move((6, 6), ci.QW, ci.game_board, False, False))


# ==========================================
# TEST 6: PAWN MOVEMENT
# ==========================================

clear_board()

ci.PW1["pos"] = (3, 1)
ci.game_board[1][3] = ci.PW1

print("\n--- PAWN ---")
print("White pawn one step:",
      check_move((3, 2), ci.PW1, ci.game_board, False, False))

print("White pawn two steps:",
      check_move((3, 3), ci.PW1, ci.game_board, False, False))

print("White pawn sideways:",
      check_move((4, 1), ci.PW1, ci.game_board, False, False))


# ==========================================
# TEST 7: PINNED ROOK
# ==========================================

clear_board()

ci.KW["pos"] = (4, 0)
ci.RW1["pos"] = (4, 1)
ci.RB1["pos"] = (4, 7)

ci.game_board[0][4] = ci.KW
ci.game_board[1][4] = ci.RW1
ci.game_board[7][4] = ci.RB1

print("\n--- PINNED ROOK ---")
print("Pinned rook moves sideways:",
      check_move((5, 1), ci.RW1, ci.game_board))

print("Pinned rook stays on file:",
      check_move((4, 2), ci.RW1, ci.game_board))


# ==========================================
# TEST 8: MOVING PINNED ROOK EXPOSES KING
# ==========================================

clear_board()

ci.KW["pos"] = (4, 0)
ci.RW1["pos"] = (4, 1)
ci.RB1["pos"] = (4, 7)

ci.game_board[0][4] = ci.KW
ci.game_board[1][4] = ci.RW1
ci.game_board[7][4] = ci.RB1

print("\n--- KING EXPOSURE ---")
print("King exposed:",
      check_move((5, 1), ci.RW1, ci.game_board))


# ==========================================
# TEST 9: KING MOVES INTO ROOK ATTACK
# ==========================================

clear_board()

ci.KW["pos"] = (4, 0)
ci.KB["pos"] = (0, 7)
ci.RB1["pos"] = (4, 7)

ci.game_board[0][4] = ci.KW
ci.game_board[7][0] = ci.KB
ci.game_board[7][4] = ci.RB1

print("\n--- KING SAFETY ---")
print("King moves into rook attack:",
      check_move((4, 1), ci.KW, ci.game_board))


# ==========================================
# TEST 10: KING CAPTURES UNDEFENDED PAWN
# ==========================================

clear_board()

ci.KW["pos"] = (4, 3)
ci.KB["pos"] = (0, 7)
ci.PB1["pos"] = (5, 4)

ci.game_board[3][4] = ci.KW
ci.game_board[7][0] = ci.KB
ci.game_board[4][5] = ci.PB1

print("\n--- KING CAPTURE ---")
print("King captures undefended pawn:",
      make_move((5, 4), ci.KW, ci.game_board))

print("Captured pawn position:", ci.PB1["pos"])


# ==========================================
# TEST 11: KING CANNOT CAPTURE DEFENDED PAWN
# ==========================================

clear_board()

ci.KW["pos"] = (4, 3)
ci.KB["pos"] = (0, 7)
ci.PB1["pos"] = (5, 4)
ci.RB1["pos"] = (5, 7)

ci.game_board[3][4] = ci.KW
ci.game_board[7][0] = ci.KB
ci.game_board[4][5] = ci.PB1
ci.game_board[7][5] = ci.RB1

print("\n--- DEFENDED KING CAPTURE ---")
print("King captures defended pawn:",
      check_move((5, 4), ci.KW, ci.game_board))


# ==========================================
# TEST 12: ROOK BLOCKS ROOK CHECK
# ==========================================

clear_board()

ci.KW["pos"] = (4, 0)
ci.KB["pos"] = (0, 7)
ci.RB1["pos"] = (4, 7)
ci.RW1["pos"] = (0, 2)

ci.game_board[0][4] = ci.KW
ci.game_board[7][0] = ci.KB
ci.game_board[7][4] = ci.RB1
ci.game_board[2][0] = ci.RW1

print("\n--- BLOCK CHECK ---")
print("Rook blocks rook check:",
      make_move((4, 2), ci.RW1, ci.game_board))


# ==========================================
# TEST 13: ROOK CAPTURES CHECKING ROOK
# ==========================================

clear_board()

ci.KW["pos"] = (4, 0)
ci.KB["pos"] = (0, 7)
ci.RB1["pos"] = (4, 7)
ci.RW1["pos"] = (4, 5)

ci.game_board[0][4] = ci.KW
ci.game_board[7][0] = ci.KB
ci.game_board[7][4] = ci.RB1
ci.game_board[5][4] = ci.RW1

print("\n--- CAPTURE CHECKER ---")
print("Rook captures checking rook:",
      make_move((4, 7), ci.RW1, ci.game_board))

print("Captured rook position:", ci.RB1["pos"])
print("White rook new position:", ci.RW1["pos"])
print("Destination contains white rook:",
      ci.game_board[7][4] is ci.RW1)


# ==========================================
# RESTORE ORIGINAL STATE
# ==========================================

for y in range(8):
    ci.game_board[y][:] = original_board[y]

for piece in ci.game_piece:
    piece["pos"] = original_positions[piece["rep"]]

print("\nAll test scenarios completed. Original board restored.")
