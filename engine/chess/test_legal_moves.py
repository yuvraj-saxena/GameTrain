
import chess_ingame as ci
from chess_legal_moves import check_move

# Save original state so we can restore it after testing
original_board = [row[:] for row in ci.game_board]
original_positions = {p["rep"]: p["pos"] for p in ci.game_piece}


# TEST 1: Knight movement
for row in ci.game_board:
    row[:] = [0] * 8

ci.NW1["pos"] = (3, 3)
ci.game_board[3][3] = ci.NW1

print("Knight valid move:", check_move((4, 5), ci.NW1, ci.game_board, False, False))
print("Knight invalid move:", check_move((5, 5), ci.NW1, ci.game_board, False, False))


# TEST 2: Rook movement blocked by a friendly piece
for row in ci.game_board:
    row[:] = [0] * 8

ci.RW1["pos"] = (3, 3)
ci.PW1["pos"] = (3, 5)
ci.game_board[3][3] = ci.RW1
ci.game_board[5][3] = ci.PW1

print("Rook blocked by friendly piece:", check_move((3, 6), ci.RW1, ci.game_board, False, False))


# TEST 3: Rook captures an enemy piece
ci.PB1["pos"] = (3, 6)
ci.game_board[6][3] = ci.PB1

print("Rook captures enemy:", check_move((3, 6), ci.RW1, ci.game_board, False, False))


# TEST 4: Bishop diagonal movement
for row in ci.game_board:
    row[:] = [0] * 8

ci.BW1["pos"] = (2, 2)
ci.game_board[2][2] = ci.BW1

print("Bishop valid diagonal:", check_move((5, 5), ci.BW1, ci.game_board, False, False))
print("Bishop invalid straight:", check_move((2, 5), ci.BW1, ci.game_board, False, False))


# TEST 5: Queen movement
for row in ci.game_board:
    row[:] = [0] * 8

ci.QW["pos"] = (3, 3)
ci.game_board[3][3] = ci.QW

print("Queen horizontal:", check_move((7, 3), ci.QW, ci.game_board, False, False))
print("Queen diagonal:", check_move((6, 6), ci.QW, ci.game_board, False, False))


# TEST 6: Pawn movement
for row in ci.game_board:
    row[:] = [0] * 8

ci.PW1["pos"] = (3, 1)
ci.game_board[1][3] = ci.PW1

print("White pawn one step:", check_move((3, 2), ci.PW1, ci.game_board, False, False))
print("White pawn two steps:", check_move((3, 3), ci.PW1, ci.game_board, False, False))
print("White pawn sideways:", check_move((4, 1), ci.PW1, ci.game_board, False, False))


print("Pawn two-step:", check_move((3, 3), ci.PW1, ci.game_board, False, False))
print("Pawn position:", ci.PW1["pos"])
print("Intermediate square:", ci.game_board[2][3])
print("Destination square:", ci.game_board[3][3])


print("\n--- PAWN DEBUG ---")
print("Position:", ci.PW1["pos"])
print("Board position:", ci.game_board[1][3])
print("Intermediate:", ci.game_board[2][3])
print("Destination:", ci.game_board[3][3])

print("One step:", check_move((3, 2), ci.PW1, ci.game_board, False, False))
print("Two steps:", check_move((3, 3), ci.PW1, ci.game_board, False, False))

for row in ci.game_board:
    row[:] = [0] * 8

ci.RW1["pos"] = (3, 3)
ci.PB1["pos"] = (3, 5)

ci.game_board[3][3] = ci.RW1
ci.game_board[5][3] = ci.PB1

print("Rook captures enemy:", check_move((3, 5), ci.RW1, ci.game_board, False, False))

# Restore original board and piece positions
for y in range(8):
    ci.game_board[y][:] = original_board[y]

for piece in ci.game_piece:
    piece["pos"] = original_positions[piece["rep"]]

print("\nAll test scenarios completed. Original board restored.")
