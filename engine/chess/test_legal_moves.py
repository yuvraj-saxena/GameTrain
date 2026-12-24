"""End-to-end test suite for chess_legal_moves.py

Put this file next to chess_ingame.py and chess_legal_moves.py, then run:

    pip install chess            # optional, but enables the differential tests
    python test_engine_e2e.py                 # everything
    python test_engine_e2e.py -k bishop       # only tests whose name contains "bishop"
    python test_engine_e2e.py -v              # show tracebacks
    python test_engine_e2e.py --depth 4 --games 200 --seed 7

Layers (cheapest/most-specific first, so failures point at the real cause):

  1. LAYOUT     board / piece-list invariants the engine silently relies on
  2. GEOMETRY   how each piece moves, with king-safety switched off
  3. SAFETY     king safety, pins, checks, king adjacency (hand-computed answers)
  4. STATE      validation must never leave the board modified, even on errors
  5. MAKE_MOVE  captures, illegal moves, state updates
  6. ORACLE     differential tests against python-chess:
                  - FEN corpus (checkmate, stalemate, pins, double check, ...)
                  - walk of the whole move tree to a given depth (+ perft count)
                  - random playouts
  7. GAPS       features the engine does not implement yet (castling, en passant,
                promotion). Reported as GAP, they never fail the run.

Coordinates: (x, y) with x = file (a=0 .. h=7), y = rank-1 (rank 1 = 0), so white
starts at y = 0/1. Board is game_board[y][x].
"""

import argparse
import random
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import chess_ingame as ci
import chess_legal_moves as lm

try:
    import chess  # python-chess, used only as an oracle
except ImportError:  # pragma: no cover
    chess = None

# --------------------------------------------------------------------------
# Test infrastructure
# --------------------------------------------------------------------------

TESTS = []  # (name, kind, fn)   kind: "core" | "oracle" | "gap"


class Skip(Exception):
    pass


class EngineCrash(Exception):
    """Engine raised while we were enumerating moves."""


def case(name, kind="core"):
    def deco(fn):
        TESTS.append((name, kind, fn))
        return fn
    return deco


def need_oracle():
    if chess is None:
        raise Skip("python-chess not installed (pip install chess)")


FILES = "abcdefgh"


def sq(x, y):
    return f"{FILES[x]}{y + 1}"


def parse_sq(s):
    return FILES.index(s[0]), int(s[1]) - 1


def mv(text):
    """'e2e4 g1f3' -> {((4,1),(4,3)), ((6,0),(5,2))}"""
    return {(parse_sq(t[:2]), parse_sq(t[2:4])) for t in text.split()}


def fmt(moves):
    return " ".join(sorted(sq(*a) + sq(*b) for a, b in moves)) or "(none)"


def fmt_sqs(squares):
    return " ".join(sorted(sq(*s) for s in squares)) or "(none)"


# --------------------------------------------------------------------------
# Engine-state helpers
# --------------------------------------------------------------------------

PIECES = {p["rep"]: p for p in ci.game_piece}
INITIAL = {p["rep"]: tuple(p["pos"]) for p in ci.game_piece}


def in_bounds(pos):
    return 0 <= pos[0] < 8 and 0 <= pos[1] < 8


def clear():
    # promotion renames pieces: undo that between tests (Turn is handled by load_fen / main)
    for rep, p in PIECES.items():
        p["rep"] = rep
    for row in ci.game_board:
        for x in range(8):
            row[x] = 0
    for p in ci.game_piece:
        p["pos"] = (-1, -1)
    lm.reset_state()   # en passant target + castling rights belong to the position being set up


def put(rep, pos):
    piece = PIECES[rep]
    if not in_bounds(pos):
        raise AssertionError(f"bad square {pos}")
    occ = ci.game_board[pos[1]][pos[0]]
    if occ != 0 and occ is not piece:
        raise AssertionError(f"{rep} -> {sq(*pos)} occupied by {occ['rep']}")
    piece["pos"] = pos
    ci.game_board[pos[1]][pos[0]] = piece
    return piece


def restore(positions):
    clear()
    for rep, pos in positions.items():
        if in_bounds(pos):
            put(rep, pos)


def rep_at(square):
    c = ci.game_board[parse_sq(square)[1]][parse_sq(square)[0]]
    assert c != 0, f"nothing on {square}"
    return c["rep"]


def play(frm, to, respect_turn=False):
    """Play a move through make_move using whichever piece stands on `frm`.

    By default Turn is set to the mover's colour first, so mechanics tests don't
    have to alternate sides. Pass respect_turn=True to test Turn handling itself."""
    x, y = parse_sq(frm)
    piece = ci.game_board[y][x]
    assert piece != 0, f"nothing on {frm}"
    if not respect_turn:
        ci.Turn = 0 if piece["rep"][1] == "W" else 1
    return lm.make_move(parse_sq(to), piece, ci.game_board)


def positions():
    # keyed by the ORIGINAL rep so restore() still works after a promotion renames a piece
    return {rep: tuple(p["pos"]) for rep, p in PIECES.items()}


def full_state():
    board = tuple(
        tuple(c["rep"] if c != 0 else 0 for c in row) for row in ci.game_board
    )
    return board, tuple(sorted(positions().items()))


class FenError(Exception):
    pass


def load_fen(fen):
    """Load a FEN placement into the engine. Returns the side to move ('w'/'b').

    Pieces are taken from the engine's own piece list in order, so FENs with
    more pieces of a kind than the engine has (e.g. promoted queens) fail.
    """
    parts = fen.split()
    rows = parts[0].split("/")
    if len(rows) != 8:
        raise FenError(f"bad FEN: {fen}")
    pools = {}
    for rep in sorted(PIECES):
        pools.setdefault((rep[0], rep[1]), []).append(rep)
    clear()
    for r, row in enumerate(rows):
        y, x = 7 - r, 0
        for ch in row:
            if ch.isdigit():
                x += int(ch)
                continue
            key = (ch.upper(), "W" if ch.isupper() else "B")
            if not pools.get(key):
                raise FenError(f"engine has no spare piece for {ch!r} in {fen}")
            put(pools[key].pop(0), (x, y))
            x += 1
    side = parts[1] if len(parts) > 1 else "w"
    ci.Turn = 0 if side == "w" else 1   # make_move enforces Turn, so mirror the FEN
    return side


def placement_fen():
    rows = []
    for y in range(7, -1, -1):
        out, empty = "", 0
        for x in range(8):
            c = ci.game_board[y][x]
            if c == 0:
                empty += 1
                continue
            if empty:
                out += str(empty)
                empty = 0
            out += c["rep"][0] if c["rep"][1] == "W" else c["rep"][0].lower()
        rows.append(out + (str(empty) if empty else ""))
    return "/".join(rows)


def invariant_problems():
    """Cross-check game_board against the pieces' own 'pos' fields."""
    problems = []
    seen = {}
    for p in ci.game_piece:
        pos = tuple(p["pos"])
        if in_bounds(pos):
            if ci.game_board[pos[1]][pos[0]] is not p:
                problems.append(f"{p['rep']} claims {sq(*pos)} but board disagrees")
            if pos in seen:
                problems.append(f"{p['rep']} and {seen[pos]} both at {sq(*pos)}")
            seen[pos] = p["rep"]
        elif pos != (-1, -1):
            problems.append(f"{p['rep']} has weird off-board pos {pos}")
    for y in range(8):
        for x in range(8):
            c = ci.game_board[y][x]
            if c != 0 and tuple(c["pos"]) != (x, y):
                problems.append(
                    f"board has {c['rep']} at {sq(x, y)} but its pos is {c['pos']}"
                )
    return problems


# --------------------------------------------------------------------------
# Engine move enumeration
# --------------------------------------------------------------------------

def pseudo_targets(rep):
    """Squares reachable by one piece ignoring king safety (recursion=False)."""
    piece = PIECES[rep] if isinstance(rep, str) else rep
    out = set()
    for a in range(8):
        for b in range(8):
            if (a, b) == tuple(piece["pos"]):
                continue
            flag, _ = lm.check_move((a, b), piece, ci.game_board, False, False)
            if flag:
                out.add((a, b))
    return out


def _enumerate(color):
    out = set()
    for piece in ci.game_piece:
        if piece["rep"][1] != color:
            continue
        x, y = piece["pos"]
        if not in_bounds((x, y)):
            continue
        for a in range(8):
            for b in range(8):
                if (a, b) == (x, y):
                    continue
                flag, _ = lm.check_move((a, b), piece, ci.game_board)
                if flag:
                    out.add(((x, y), (a, b)))
    return out


def engine_moves(color):
    """All fully-legal moves for `color` ('W'/'B'), as per the engine.

    If the engine raises, the board is restored and EngineCrash is raised,
    noting whether the engine had left the board corrupted.
    """
    before = full_state()
    try:
        return _enumerate(color)
    except Exception as exc:  # noqa: BLE001
        corrupted = full_state() != before
        restore(dict(before[1]))
        note = " (and left the board CORRUPTED)" if corrupted else ""
        raise EngineCrash(f"{type(exc).__name__}: {exc}{note}") from exc


def assert_moves(fen, expected_text, why=""):
    side = load_fen(fen)
    got = engine_moves("W" if side == "w" else "B")
    want = mv(expected_text) if expected_text.strip() else set()
    if got != want:
        raise AssertionError(
            f"{why}\n    FEN:      {fen}"
            f"\n    expected: {fmt(want)}"
            f"\n    got:      {fmt(got)}"
            f"\n    missing:  {fmt(want - got)}"
            f"\n    extra:    {fmt(got - want)}"
        )


# --------------------------------------------------------------------------
# Oracle helpers (python-chess)
# --------------------------------------------------------------------------

def oracle_moves(board):
    """(moves, n_special). Castling and en passant are included;
    promotions are collapsed to (from, to). n_special counts castling + en passant moves."""
    out, special = set(), 0
    for m in board.legal_moves:
        if board.is_castling(m) or board.is_en_passant(m):
            special += 1
        out.add((
            (chess.square_file(m.from_square), chess.square_rank(m.from_square)),
            (chess.square_file(m.to_square), chess.square_rank(m.to_square)),
        ))
    return out, special


def oracle_status(board):
    if board.is_checkmate():
        return "checkmate"
    if board.is_stalemate():
        return "stalemate"
    return "check" if board.is_check() else "ongoing"


def playable_moves(board):
    return [
        m for m in board.legal_moves
        if m.promotion is None   # the engine auto-queens; promotions are covered by the promotion tests
    ]


def describe_diff(board, eng, ora):
    return (
        f"FEN: {board.fen()}\n"
        f"      line: {' '.join(m.uci() for m in board.move_stack) or '(start)'}\n"
        f"      engine only (illegal moves accepted): {fmt(eng - ora)}\n"
        f"      oracle only (legal moves rejected):   {fmt(ora - eng)}"
    )


def compare_position(board, problems, limit):
    """Compare legal-move sets for the side to move. Returns True if equal."""
    color = "W" if board.turn else "B"
    ora, _ = oracle_moves(board)
    try:
        eng = engine_moves(color)
    except EngineCrash as exc:
        problems.append(f"CRASH {exc}\n      FEN: {board.fen()}")
        return False
    if eng != ora:
        problems.append(describe_diff(board, eng, ora))
        return False
    return True


def apply_move_both(board, move, problems):
    """Play `move` in the engine and in the oracle; verify they agree."""
    fx, fy = chess.square_file(move.from_square), chess.square_rank(move.from_square)
    tx, ty = chess.square_file(move.to_square), chess.square_rank(move.to_square)
    expected_victim = board.piece_at(move.to_square)
    if board.is_en_passant(move):
        expected_victim = chess.Piece(chess.PAWN, not board.turn)
    piece = ci.game_board[fy][fx]
    line = " ".join(m.uci() for m in board.move_stack)
    if piece == 0:
        problems.append(f"engine has no piece on {sq(fx, fy)} before {move.uci()}\n"
                        f"      line: {line}")
        return False
    try:
        ok, cap = lm.make_move((tx, ty), piece, ci.game_board)
    except Exception as exc:  # noqa: BLE001
        problems.append(f"CRASH in make_move {move.uci()}: {type(exc).__name__}: {exc}\n"
                        f"      line: {line}")
        return False
    if not ok:
        problems.append(f"make_move rejected oracle-legal {move.uci()}\n      line: {line}")
        return False
    if (cap is None) != (expected_victim is None) or (
        cap is not None
        and cap["rep"][0] != expected_victim.symbol().upper()
    ):
        problems.append(f"wrong captured piece for {move.uci()}: got {cap and cap['rep']}, "
                        f"expected {expected_victim}\n      line: {line}")
        return False
    board.push(move)
    if placement_fen() != board.board_fen():
        problems.append(f"board diverged after {move.uci()}\n"
                        f"      engine: {placement_fen()}\n"
                        f"      oracle: {board.board_fen()}")
        board.pop()
        return False
    bad = invariant_problems()
    if bad:
        problems.append(f"inconsistent state after {move.uci()}: {bad[:3]}")
        board.pop()
        return False
    board.pop()
    return True


def walk(board, depth, stats, problems, limit=8):
    """Differential walk: compare move sets at every node down to `depth`.
    stats['leaves'] = number of engine moves at depth-1 nodes (= perft(depth))."""
    if len(problems) >= limit:
        return
    stats["nodes"] += 1
    ok = compare_position(board, problems, limit)
    if depth == 1:
        ora, _ = oracle_moves(board)
        stats["leaves"] += len(ora)
        return
    if not ok:
        return  # don't descend through a broken node
    for move in playable_moves(board):
        snap, turn, st = positions(), ci.Turn, lm.get_state()
        if apply_move_both(board, move, problems):
            board.push(move)
            walk(board, depth - 1, stats, problems, limit)
            board.pop()
        restore(snap)
        ci.Turn = turn
        lm.set_state(st)
        if len(problems) >= limit:
            return


def report(problems, header):
    if problems:
        raise AssertionError(
            f"{header}: {len(problems)} problem(s) (showing up to 8)\n    - "
            + "\n    - ".join(problems[:8])
        )


# ==========================================================================
# 1. LAYOUT
# ==========================================================================

@case("layout: initial position is the standard chess start")
def _():
    restore(INITIAL)
    assert placement_fen() == "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR", placement_fen()
    assert not invariant_problems(), invariant_problems()


@case("layout: 32 pieces, unique reps, ci.KW / ci.KB are the real kings")
def _():
    assert len(ci.game_piece) == 32
    assert len({p["rep"] for p in ci.game_piece}) == 32
    assert ci.KW is PIECES["KW"] and ci.KB is PIECES["KB"], \
        "ci.KW / ci.KB must be the same dict objects stored in game_piece"


@case("layout: check_place's index ranges hold the ENEMY pieces")
def _():
    # check_place hard-codes game_piece[16:32] as the enemy of White and
    # game_piece[0:16] as the enemy of Black. Anything that reorders game_piece
    # silently breaks king safety.
    assert all(p["rep"][1] == "B" for p in ci.game_piece[16:32]), \
        "game_piece[16:32] must all be black (used when color == 'W')"
    assert all(p["rep"][1] == "W" for p in ci.game_piece[0:16]), \
        "game_piece[0:16] must all be white (used when color == 'B')"


@case("layout: out-of-board destinations never crash or succeed")
def _():
    load_fen("k7/8/8/3N4/8/8/8/R3K2R w")
    for rep in ["NW1", "RW1", "RW2", "KW", "KB"]:
        for dest in [(8, 0), (-1, 0), (0, 8), (0, -1), (9, 9), (-3, -3)]:
            flag, _ = lm.check_move(dest, PIECES[rep], ci.game_board)
            assert flag is False, f"{rep} accepted off-board {dest}"


# ==========================================================================
# 2. GEOMETRY (recursion=False -> king safety off)
# ==========================================================================

def geometry(fen, rep, expected_text):
    load_fen(fen)
    got = pseudo_targets(rep)
    want = {parse_sq(t) for t in expected_text.split()}
    assert got == want, (
        f"\n    FEN: {fen}\n    expected: {fmt_sqs(want)}\n    got:      {fmt_sqs(got)}"
        f"\n    missing: {fmt_sqs(want - got)}\n    extra:   {fmt_sqs(got - want)}"
    )


@case("geometry: knight in the centre has 8 targets")
def _():
    geometry("k7/8/8/3N4/8/8/8/7K w", "NW1", "b4 b6 c3 c7 e3 e7 f4 f6")


@case("geometry: knight in the corner has 2 targets")
def _():
    geometry("k7/8/8/8/8/8/8/N6K w", "NW1", "b3 c2")


@case("geometry: knight jumps over pieces, captures enemy, not friendly")
def _():
    geometry("k7/8/8/8/8/2pP4/PPP5/1N5K w", "NW1", "a3 c3 d2".replace(" d2", " d2"))
    geometry("k7/8/8/8/8/2P5/8/1N5K w", "NW1", "a3 d2")


@case("geometry: rook on open board has 14 targets")
def _():
    load_fen("k7/8/8/8/3R4/8/8/7K w")
    t = pseudo_targets("RW1")
    assert len(t) == 14, fmt_sqs(t)
    assert all(a == 3 or b == 3 for a, b in t)


@case("geometry: rook is blocked by friend, captures first enemy only")
def _():
    geometry("k7/8/8/8/8/8/8/R2pp2K w", "RW1", "a2 a3 a4 a5 a6 a7 a8 b1 c1 d1")
    load_fen("k7/8/8/8/P7/8/8/R6K w")
    t = pseudo_targets("RW1")
    assert parse_sq("a4") not in t and parse_sq("a3") in t, fmt_sqs(t)


@case("geometry: bishop on open board (d4) has 13 targets, all diagonal")
def _():
    load_fen("k7/8/8/8/3B4/8/8/7K w")
    t = pseudo_targets("BW1")
    assert len(t) == 13, fmt_sqs(t)
    assert all(abs(a - 3) == abs(b - 3) for a, b in t)


@case("geometry: bishop blocked by friend / stops at first enemy")
def _():
    geometry("k7/8/8/8/8/2P5/8/B6K w", "BW1", "b2")
    geometry("k7/8/8/8/3p4/8/8/B6K w", "BW1", "b2 c3 d4")


@case("geometry: bishop CANNOT capture through a blocker")
def _():
    # Bc1: both upward diagonals stay alive, so a dead-ray shortcut can't hide the bug.
    # own pawn d2, enemy pawn e3 behind it -> only b2, a3 reachable
    geometry("k7/8/8/8/8/4p3/3P4/2B4K w", "BW1", "b2 a3")
    # corner bishop version
    geometry("k7/8/8/8/3p4/2P5/8/B6K w", "BW1", "b2")


@case("geometry: bishop cannot capture through an ENEMY blocker either")
def _():
    geometry("k7/8/8/8/8/4p3/3p4/2B4K w", "BW1", "b2 a3 d2")


@case("geometry: queen on open board (d4) has 27 targets")
def _():
    load_fen("k7/8/8/8/3Q4/8/8/7K w")
    t = pseudo_targets("QW")
    assert len(t) == 27, fmt_sqs(t)


@case("geometry: queen cannot capture through a blocker (vertical)")
def _():
    # Qd1, own pawn d3, enemy pawn d5
    load_fen("k7/8/8/3p4/8/3P4/8/3Q3K w")
    t = pseudo_targets("QW")
    assert parse_sq("d2") in t
    assert parse_sq("d3") not in t and parse_sq("d5") not in t, \
        f"queen reached past its own pawn: {fmt_sqs(t)}"


@case("geometry: queen cannot capture through a blocker (diagonal)")
def _():
    # Qc1, own pawn e3, enemy pawn f4 behind it
    load_fen("k7/8/8/8/5p2/4P3/8/2Q4K w")
    t = pseudo_targets("QW")
    assert parse_sq("d2") in t
    assert parse_sq("e3") not in t and parse_sq("f4") not in t, \
        f"queen reached past its own pawn: {fmt_sqs(t)}"


@case("geometry: queen cannot capture through a blocker (anti-diagonal, down)")
def _():
    # Qh8-side check: Qf4, own pawn e3, enemy pawn d2
    load_fen("k7/8/8/8/5Q2/4P3/3p4/7K w")
    t = pseudo_targets("QW")
    assert parse_sq("e3") not in t and parse_sq("d2") not in t, fmt_sqs(t)


@case("geometry: white pawn single/double step, only from start rank")
def _():
    geometry("k7/8/8/8/8/8/3P4/7K w", "PW1", "d3 d4")
    geometry("k7/8/8/8/8/3P4/8/7K w", "PW1", "d4")


@case("geometry: black pawn single/double step, only from start rank")
def _():
    geometry("k7/3p4/8/8/8/8/8/7K b", "PB1", "d6 d5")
    geometry("k7/8/8/3p4/8/8/8/7K b", "PB1", "d4")


@case("geometry: pawn diagonal captures only onto enemy pieces")
def _():
    geometry("k7/8/8/8/8/2p1p3/3P4/7K w", "PW1", "c3 e3 d3 d4")
    load_fen("k7/8/8/8/8/2P1P3/3P4/7K w")
    t = pseudo_targets(rep_at("d2"))
    assert t == {parse_sq("d3"), parse_sq("d4")}, fmt_sqs(t)


@case("geometry: pawn blocked straight ahead cannot move or capture forward")
def _():
    geometry("k7/8/8/8/8/3p4/3P4/7K w", "PW1", "")
    geometry("k7/8/8/8/3p4/8/3P4/7K w", "PW1", "d3")  # double step blocked at d4


@case("geometry: pawn on the a/h file does not wrap around the board")
def _():
    load_fen("k7/8/8/8/8/7p/P6P/7K w")  # a2, h2 pawns; black pawn h3 would be 'wrap' target of a-file
    t = pseudo_targets("PW1")
    assert t == {parse_sq("a3"), parse_sq("a4")}, fmt_sqs(t)


@case("geometry: king has 8 targets in centre, 3 in corner")
def _():
    load_fen("k7/8/8/8/3K4/8/8/8 w")
    assert len(pseudo_targets("KW")) == 8
    load_fen("k7/8/8/8/8/8/8/K7 w")
    assert pseudo_targets("KW") == {parse_sq(s) for s in ["a2", "b1", "b2"]}


# ==========================================================================
# 3. KING SAFETY (hand-computed expectations)
# ==========================================================================

@case("safety: start position has exactly 20 legal moves for each side")
def _():
    load_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w")
    assert len(engine_moves("W")) == 20
    assert len(engine_moves("B")) == 20


@case("safety: non-king move with stationary king does not crash")
def _():
    load_fen("k7/8/8/8/8/R7/8/4K3 w")
    flag, _ = lm.check_move((0, 3), PIECES["RW1"], ci.game_board)
    assert flag is True


@case("safety: king in check by rook cannot stay on the attacked rank")
def _():
    assert_moves("k7/8/8/8/8/8/8/K6r w", "a1a2 a1b2", "b1 is attacked by the rook")


@case("safety: x-ray — king cannot step away along the checking line")
def _():
    assert_moves("k7/8/8/8/8/8/8/1K5r w", "b1a2 b1b2 b1c2",
                 "a1 and c1 are still on the rook's rank (king's old square is no shield)")


@case("safety: pinned rook only moves along the pin")
def _():
    assert_moves(
        "k3r3/8/8/8/8/8/4R3/4K3 w",
        "e2e3 e2e4 e2e5 e2e6 e2e7 e2e8 e1d1 e1f1 e1d2 e1f2",
    )


@case("safety: pinned pawn (diagonal pin) cannot advance")
def _():
    # Ba5 pins Pc3 to Ke1 through b4: the pawn has no legal move
    assert_moves("4k3/8/8/b7/8/2P5/8/4K3 w", "e1d1 e1e2 e1f1 e1d2 e1f2",
                 "pawn c3 is pinned to the king by Ba5")


@case("safety: block a rook check with another rook")
def _():
    assert_moves("k3r3/8/8/8/8/8/R7/4K3 w", "a2e2 e1d1 e1f1 e1d2 e1f2")


@case("safety: capture the checking knight with a pawn")
def _():
    assert_moves("k7/8/8/8/8/3n4/4P3/4K3 w", "e2d3 e1d1 e1f1 e1d2")


@case("safety: king captures an undefended checker")
def _():
    assert_moves("k7/8/8/8/8/8/3q4/4K3 w", "e1d2 e1f1")


@case("safety: king cannot capture a DEFENDED checker")
def _():
    assert_moves("k2r4/8/8/8/8/8/3q4/4K3 w", "e1f1", "d2 is defended by the rook on d8")


@case("safety: double check — only the king may move")
def _():
    assert_moves("4k3/8/8/8/1b6/5n2/8/4K3 w", "e1d1 e1e2 e1f1 e1f2")


@case("safety: kings may not become adjacent (white)")
def _():
    assert_moves("8/8/8/8/8/5k2/8/4K3 w", "e1d1 e1f1 e1d2",
                 "e2 and f2 are adjacent to the black king on f3")


@case("safety: kings may not become adjacent (black)")
def _():
    assert_moves("4k3/8/5K2/8/8/8/8/8 b", "e8d8 e8f8 e8d7")


@case("safety: a far-away enemy PAWN near the king's destination is not a threat")
def _():
    assert_moves("k7/8/8/8/8/8/7p/4K3 w", "e1d1 e1f1 e1d2 e1e2 e1f2",
                 "pawn h2 only attacks g1")


@case("safety: a far-away enemy KNIGHT near the destination is not a threat")
def _():
    # Nh3 attacks g1, f2, f4, g5; e1 king's other squares are fine
    assert_moves("k7/8/8/8/8/7n/8/4K3 w", "e1d1 e1f1 e1d2 e1e2")


@case("safety: black king safety mirrors white (rook check, black to move)")
def _():
    assert_moves("k6R/8/8/8/8/8/8/K7 b", "a8a7 a8b7")


@case("safety: checkmate position has no legal moves (fool's mate)")
def _():
    assert_moves("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w", "")


@case("safety: stalemate position has no legal moves")
def _():
    assert_moves("7k/5Q2/6K1/8/8/8/8/8 b", "")


@case("internals: check_penultimate only reacts to the enemy KING")
def _():
    load_fen("k7/8/8/8/8/8/7p/4K3 w")
    assert lm.check_penultimate((5, 0), ci.game_board, "W", (4, 0)) is False, \
        "a black pawn in the 5x5 ring was treated as a king"


@case("internals: check_penultimate sees a king adjacent to the destination")
def _():
    load_fen("8/8/8/8/8/5k2/8/4K3 w")
    assert lm.check_penultimate((5, 1), ci.game_board, "W", (4, 0)) is True, \
        "black king on f3 is adjacent to f2 but was not detected"


@case("internals: pawn_check_king passes the friendly king's square as piece_pos")
def _():
    load_fen("k7/8/8/8/8/R7/8/4K3 w")
    seen, real = [], lm.check_place
    lm.check_place = lambda gp, move, board, color, pos, *rest: (seen.append((move, color, pos)) or True)
    try:
        assert lm.pawn_check_king((0, 3), PIECES["RW1"], ci.game_board) is True
    finally:
        lm.check_place = real
    assert seen == [((4, 0), "W", (4, 0))], seen


@case("internals: pawn_check_king passes the king's OLD square when the king moves")
def _():
    load_fen("k7/8/8/8/8/8/8/4K3 w")
    seen, real = [], lm.check_place
    lm.check_place = lambda gp, move, board, color, pos, *rest: (seen.append((move, color, pos)) or True)
    try:
        lm.pawn_check_king((5, 1), PIECES["KW"], ci.game_board)
    finally:
        lm.check_place = real
    assert seen == [((5, 1), "W", (4, 0))], seen


# ==========================================================================
# 4. STATE SAFETY
# ==========================================================================

@case("state: enumerating every move leaves the board untouched")
def _():
    for fen in [
        "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w",
        "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w",
        "k3r3/8/8/8/8/8/4R3/4K3 w",
    ]:
        load_fen(fen)
        before = full_state()
        for color in "WB":
            try:
                engine_moves(color)
            except EngineCrash:
                pass
            assert full_state() == before, f"state changed while enumerating {color} in {fen}"
        assert not invariant_problems()


@case("state: validation restores the board even if check_place raises")
def _():
    load_fen("k7/8/8/8/8/R7/3p4/4K3 w")  # rook move that captures nothing, plus a capture case
    before = full_state()
    real = lm.check_place

    def boom(*a, **k):
        raise RuntimeError("boom")

    lm.check_place = boom
    try:
        for target in [(0, 4), (3, 2)]:
            try:
                lm.pawn_check_king(target, PIECES["RW1"], ci.game_board)
            except RuntimeError:
                pass
    finally:
        lm.check_place = real
    assert full_state() == before, \
        "pawn_check_king mutates the board and has no try/finally to undo it"


@case("state: capture simulation restores the captured piece's position")
def _():
    load_fen("k7/8/8/8/p7/R7/8/4K3 w")
    pawn = PIECES["PB1"]
    assert tuple(pawn["pos"]) == (0, 3)
    flag, cap = lm.check_move((0, 3), PIECES["RW1"], ci.game_board)
    assert flag and cap is pawn
    assert tuple(pawn["pos"]) == (0, 3), f"captured pawn left at {pawn['pos']}"
    assert not invariant_problems()


# ==========================================================================
# 5. make_move
# ==========================================================================

@case("make_move: quiet move updates board and piece")
def _():
    restore(INITIAL)
    ok, cap = play("e2", "e4")
    assert ok and cap is None
    assert placement_fen() == "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR"
    assert not invariant_problems()


@case("make_move: capture removes victim and returns it")
def _():
    load_fen("k7/8/8/8/p7/R7/8/7K w")
    victim = ci.game_board[3][0]
    ok, cap = play("a3", "a4")
    assert ok and cap is victim
    assert tuple(victim["pos"]) == (-1, -1)
    assert ci.game_board[3][0]["rep"][0] == "R"
    assert not invariant_problems()


@case("make_move: illegal move changes nothing and returns (False, None)")
def _():
    restore(INITIAL)
    before = full_state()
    for frm, to in [("e2", "e5"), ("a1", "a4"), ("b1", "b3"), ("e1", "e2"), ("e2", "d3")]:
        assert play(frm, to) == (False, None), f"{frm}{to} should be illegal"
    assert full_state() == before


@case("make_move: move that leaves own king in check is refused")
def _():
    load_fen("k3r3/8/8/8/8/8/4R3/4K3 w")
    before = full_state()
    assert play("e2", "d2") == (False, None)
    assert full_state() == before


@case("make_move: scholar's-mate line plays out and mate is detected")
def _():
    restore(INITIAL)
    for frm, to in [("e2", "e4"), ("e7", "e5"), ("f1", "c4"), ("b8", "c6"),
                    ("d1", "h5"), ("g8", "f6"), ("h5", "f7")]:
        ok, _ = play(frm, to)
        assert ok, f"{frm}{to} rejected"
    assert placement_fen() == "r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR", placement_fen()
    legal_black = engine_moves("B")
    assert legal_black == set(), f"black is mated but engine offers {fmt(legal_black)}"


# ==========================================================================
# 6. ORACLE (python-chess)
# ==========================================================================

CORPUS = [
    "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w - - 0 1",
    "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w - - 0 1",
    "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",
    "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w - - 1 3",
    "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1",
    "4k3/8/8/b7/8/2P5/8/4K3 w - - 0 1",
    "4k3/8/8/8/1b6/5n2/8/4K3 w - - 0 1",
    "k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1",
    "r3k2r/8/8/8/8/8/8/R3K2R w - - 0 1",
    "2r3k1/5ppp/8/8/8/8/5PPP/R3R1K1 w - - 0 1",
    "4k3/8/8/8/8/8/4q3/R3K2R w - - 0 1",
    "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w - - 4 4",
    "r2q1rk1/pp2bppp/2n1pn2/3p4/3P4/2NBPN2/PP3PPP/R2Q1RK1 b - - 0 9",
    "3r2k1/5p1p/6p1/8/8/1B6/5PPP/3R2K1 w - - 0 1",
    "8/8/8/3k4/8/3K4/3P4/8 w - - 0 1",
    "8/5k2/8/8/2B5/8/8/R3K3 w - - 0 1",
    "1k6/8/8/8/8/8/1q6/1K6 w - - 0 1",
    "7k/8/8/8/8/8/6q1/7K w - - 0 1",
    "4k3/4r3/8/8/8/8/4B3/4K3 w - - 0 1",
    "4k3/8/8/1Pp5/8/8/8/4K3 w - - 0 1",
]


@case("oracle: FEN corpus — engine legal moves == python-chess (both sides to move)", "oracle")
def _():
    need_oracle()
    problems = []
    for fen in CORPUS:
        for turn in (True, False):
            board = chess.Board(fen)
            board.turn = turn
            board.ep_square = None
            board.set_castling_fen("KQkq")   # python-chess drops every right the position cannot support
            if board.was_into_check():  # side NOT to move is in check: not a real position
                continue
            try:
                load_fen(board.board_fen() + " w")
            except FenError as exc:
                problems.append(str(exc))
                continue
            compare_position(board, problems, 99)
    report(problems, "engine disagrees with python-chess")


PERFT_START = {1: 20, 2: 400, 3: 8902, 4: 197281}


@case("oracle: walk the full move tree from the start (depth set by --depth)", "oracle")
def _():
    need_oracle()
    depth = ARGS.depth
    restore(INITIAL)
    ci.Turn = 0
    board = chess.Board()
    stats, problems = {"nodes": 0, "leaves": 0}, []
    walk(board, depth, stats, problems)
    report(problems, f"tree walk to depth {depth} ({stats['nodes']} nodes)")
    if depth in PERFT_START:
        assert stats["leaves"] == PERFT_START[depth], \
            f"perft({depth}) = {stats['leaves']}, expected {PERFT_START[depth]}"


PERFT_KIWI = {1: 48, 2: 2039, 3: 97862}


@case("oracle: tree walk from kiwipete (castling both sides, e.p., pins) + perft numbers", "oracle")
def _():
    need_oracle()
    fen = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
    board = chess.Board(fen)
    load_fen(fen)
    depth = min(ARGS.depth, 3)
    stats, problems = {"nodes": 0, "leaves": 0}, []
    walk(board, depth, stats, problems)
    report(problems, f"kiwipete walk ({stats['nodes']} nodes)")
    assert stats["leaves"] == PERFT_KIWI[depth], \
        f"kiwipete perft({depth}) = {stats['leaves']}, expected {PERFT_KIWI[depth]}"


PERFT_POS3 = {1: 14, 2: 191, 3: 2812, 4: 43238}


@case("oracle: tree walk from the en-passant-heavy 'position 3' + perft numbers", "oracle")
def _():
    need_oracle()
    fen = "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"
    board = chess.Board(fen)
    load_fen(fen)
    depth = min(ARGS.depth + 1, 4)
    stats, problems = {"nodes": 0, "leaves": 0}, []
    walk(board, depth, stats, problems)
    report(problems, f"position-3 walk ({stats['nodes']} nodes)")
    assert stats["leaves"] == PERFT_POS3[depth], \
        f"position-3 perft({depth}) = {stats['leaves']}, expected {PERFT_POS3[depth]}"


@case("oracle: random playouts — move sets and make_move agree every ply", "oracle")
def _():
    need_oracle()
    rng = random.Random(ARGS.seed)
    problems, plies_done = [], 0
    for g in range(ARGS.games):
        restore(INITIAL)
        ci.Turn = 0
        board = chess.Board()
        for ply in range(ARGS.plies):
            if len(problems) >= 8:
                break
            if not compare_position(board, problems, 8):
                break
            plies_done += 1
            # also check the side that is NOT to move (when legal to do so)
            if not board.is_check():
                board.push(chess.Move.null())
                try:
                    board.ep_square = None
                    other = "W" if board.turn else "B"
                    ora, _ = oracle_moves(board)
                    try:
                        eng = engine_moves(other)
                        if eng != ora:
                            problems.append("(opposite side) " + describe_diff(board, eng, ora))
                    except EngineCrash as exc:
                        problems.append(f"CRASH (opposite side) {exc}\n      FEN: {board.fen()}")
                finally:
                    board.pop()
            moves = playable_moves(board)
            if not moves:
                break
            interesting = [m for m in moves if board.is_capture(m) or board.gives_check(m)]
            move = rng.choice(interesting if interesting and rng.random() < 0.4 else moves)
            if not apply_move_both(board, move, problems):
                break
            # apply_move_both leaves the engine moved & the oracle un-pushed -> push now
            board.push(move)
    report(problems, f"random playouts (seed {ARGS.seed}, {plies_done} positions checked)")


# ==========================================================================
# 7. CASTLING and EN PASSANT (formerly the gap section)
# ==========================================================================

@case("castling: king e1 -> g1 / c1 with rooks home is offered")
def _():
    load_fen("4k3/8/8/8/8/8/8/R3K2R w")
    got = engine_moves("W")
    assert mv("e1g1") <= got and mv("e1c1") <= got, "castling moves not offered"


@case("castling: refused through an attacked square, still allowed on the other side")
def _():
    # black rook f2 attacks f1, so O-O is illegal but O-O-O is fine
    load_fen("4k3/8/8/8/8/8/5r2/R3K2R w")
    got = engine_moves("W")
    assert mv("e1c1") <= got, "queen-side castling not offered"
    assert mv("e1g1").isdisjoint(got), "castled through an attacked square"


@case("en passant: offered right after the double step")
def _():
    # Needs engine-side memory of the last double step; a bare FEN can't express it,
    # so play it for real: white pawn e5, black plays d7-d5, white e5xd6.
    load_fen("4k3/3p4/8/4P3/8/8/8/4K3 b")
    assert lm.make_move((3, 4), PIECES["PB1"], ci.game_board)[0]
    got = engine_moves("W")
    assert mv("e5d6") <= got, "en passant not offered right after d7-d5"



def castle_rights():
    return dict(lm.get_state()[1])


def can_move(frm, to):
    return (parse_sq(frm), parse_sq(to)) in engine_moves("W" if ci.Turn == 0 else "B")


@case("castling: black castles both sides")
def _():
    load_fen("r3k2r/8/8/8/8/8/8/4K3 b")
    got = engine_moves("B")
    assert mv("e8g8 e8c8") <= got, f"black castling not offered: {fmt(got)}"


@case("castling: make_move also moves the rook (white and black, both wings)")
def _():
    for fen, king, dest, want in [
        ("4k3/8/8/8/8/8/8/R3K2R w", "e1", "g1", "4k3/8/8/8/8/8/8/R4RK1"),
        ("4k3/8/8/8/8/8/8/R3K2R w", "e1", "c1", "4k3/8/8/8/8/8/8/2KR3R"),
        ("r3k2r/8/8/8/8/8/8/4K3 b", "e8", "g8", "r4rk1/8/8/8/8/8/8/4K3"),
        ("r3k2r/8/8/8/8/8/8/4K3 b", "e8", "c8", "2kr3r/8/8/8/8/8/8/4K3"),
    ]:
        load_fen(fen)
        ok, cap = play(king, dest)
        assert ok is True and cap is None, f"{king}{dest} refused"
        assert placement_fen() == want, f"{king}{dest}: got {placement_fen()}, want {want}"
        assert not invariant_problems(), invariant_problems()


@case("castling: refused out of check, into check, through check; allowed when only b1 is attacked")
def _():
    load_fen("4k3/4r3/8/8/8/8/8/R3K2R w")      # king in check
    assert mv("e1g1 e1c1").isdisjoint(engine_moves("W")), "castled out of check"
    load_fen("4k3/8/8/8/8/8/6r1/R3K2R w")      # g1 attacked
    got = engine_moves("W")
    assert mv("e1g1").isdisjoint(got) and mv("e1c1") <= got, "g1 attacked: O-O refused, O-O-O fine"
    load_fen("1r2k3/8/8/8/8/8/8/R3K2R w")      # only b1 attacked: queen side still legal
    assert mv("e1c1 e1g1") <= engine_moves("W"), "b1 attacked must not stop O-O-O"
    load_fen("2r1k3/8/8/8/8/8/8/R3K2R w")      # c1 attacked
    got = engine_moves("W")
    assert mv("e1c1").isdisjoint(got) and mv("e1g1") <= got
    load_fen("3rk3/8/8/8/8/8/8/R3K2R w")       # d1 attacked
    assert mv("e1c1").isdisjoint(engine_moves("W"))


@case("castling: refused when a piece stands between king and rook (incl. b1) or the rook is missing")
def _():
    for fen, banned in [("4k3/8/8/8/8/8/8/RN2K2R w", "e1c1"), ("4k3/8/8/8/8/8/8/R2QK2R w", "e1c1"),
                        ("4k3/8/8/8/8/8/8/R3KB1R w", "e1g1"), ("4k3/8/8/8/8/8/8/R3K1NR w", "e1g1"),
                        ("4k3/8/8/8/8/8/8/4K2R w", "e1c1"), ("4k3/8/8/8/8/8/8/R3K3 w", "e1g1")]:
        load_fen(fen)
        assert mv(banned).isdisjoint(engine_moves("W")), f"{banned} wrongly offered in {fen}"


@case("castling: a rook is allowed to be attacked, and castling beside enemy pieces is fine")
def _():
    load_fen("4k3/8/8/8/8/b7/8/R3K2R w")       # bishop a3 attacks nothing on rank 1 except via f8-a3... only the rook line
    assert mv("e1g1") <= engine_moves("W")
    load_fen("r3k3/8/8/8/8/8/8/R3K2R w")       # black rook a8 attacks the a1 rook through a-file
    assert mv("e1c1 e1g1") <= engine_moves("W"), "attacked rook must not prevent castling"


@case("castling rights: lost after king moves (even if it walks back), per-wing after a rook moves")
def _():
    load_fen("4k3/8/8/8/8/8/8/R3K2R w")
    assert play("e1", "e2")[0] and play("e2", "e1")[0]
    assert castle_rights()["WK"] is False and castle_rights()["WQ"] is False
    assert mv("e1g1 e1c1").isdisjoint(engine_moves("W"))
    load_fen("4k3/8/8/8/8/8/8/R3K2R w")
    assert play("h1", "h2")[0] and play("h2", "h1")[0]
    got = engine_moves("W")
    assert mv("e1g1").isdisjoint(got), "h1 rook moved: no O-O"
    assert mv("e1c1") <= got, "a1 rook never moved: O-O-O must stay"


@case("castling rights: a rook that is NOT on its corner never changes the rights")
def _():
    # the a-rook relocates to the h-file; the h1 rook never moved, so O-O must survive
    load_fen("4k3/8/8/8/8/R7/8/4K2R w")
    assert play("a3", "h3")[0] and play("h3", "h4")[0]
    assert castle_rights()["WK"] is True and castle_rights()["WQ"] is False, castle_rights()
    assert mv("e1g1") <= engine_moves("W"), "h1 rook never moved: O-O must stay legal"
    # capturing a black rook that wandered to h7 must not touch black's h8 right
    load_fen("4k2r/7r/8/8/8/8/8/R3K2R w")
    assert play("h1", "h7")[0]
    assert castle_rights()["BK"] is True, castle_rights()


@case("castling rights: capturing a corner rook removes that wing's right for the victim")
def _():
    load_fen("r3k2r/8/8/8/8/8/8/R3K2R w")
    assert play("h1", "h8")[0]                    # Rxh8
    r = castle_rights()
    assert (r["BK"], r["BQ"], r["WK"], r["WQ"]) == (False, True, False, True), r
    load_fen("r3k2r/8/8/8/8/8/8/R3K2R b")
    assert play("a8", "a1")[0]                    # ...Rxa1
    r = castle_rights()
    assert (r["WQ"], r["WK"], r["BQ"], r["BK"]) == (False, True, False, True), r


@case("castling: only the king's own side can use a right (no stray castling for the opponent)")
def _():
    load_fen("r3k2r/8/8/8/8/8/8/R3K2R w")
    got = engine_moves("W")
    assert mv("e8g8 e8c8").isdisjoint(got), "white must not be offered black's castling"


@case("en passant: only immediately after the double step; expires after any other move")
def _():
    load_fen("4k3/8/8/3pP3/8/8/8/4K3 w")           # e5 pawn, black pawn already on d5 (no double step played)
    assert mv("e5d6").isdisjoint(engine_moves("W")), "no en passant without a double step"
    load_fen("4k3/3p4/8/4P3/8/8/8/4K3 b")
    assert play("d7", "d5")[0]
    assert mv("e5d6") <= engine_moves("W")
    assert play("e1", "e2")[0]                     # white declines
    assert play("e8", "e7")[0]                     # black moves
    assert mv("e5d6").isdisjoint(engine_moves("W")), "en passant must expire after one move"


@case("en passant: capture removes the pawn on its real square and reports it as captured")
def _():
    load_fen("4k3/3p4/8/4P3/8/8/8/4K3 b")
    assert play("d7", "d5")[0]
    ok, cap = play("e5", "d6")
    assert ok is True and cap is not None and cap["rep"][0] == "P" and cap["rep"][1] == "B", cap
    assert placement_fen() == "4k3/8/3P4/8/8/8/8/4K3", placement_fen()
    assert tuple(cap["pos"]) == (-1, -1) and not invariant_problems(), invariant_problems()


@case("en passant: works for black (both directions) and on the board edge")
def _():
    load_fen("4k3/8/8/8/3pP3/8/8/4K3 w")
    load_fen("4k3/8/8/8/3p4/8/4P3/4K3 w")
    assert play("e2", "e4")[0]
    assert mv("d4e3") <= engine_moves("B")
    ok, cap = play("d4", "e3")
    assert ok and cap["rep"][1] == "W" and placement_fen() == "4k3/8/8/8/8/4p3/8/4K3", placement_fen()
    load_fen("4k3/p7/8/1P6/8/8/8/4K3 b")           # a-file edge
    assert play("a7", "a5")[0]
    assert mv("b5a6") <= engine_moves("W")


@case("en passant: refused when it would expose the own king along the rank")
def _():
    # K a5, P c5 ... black plays d7-d5 ... r h5.  cxd6 e.p. removes BOTH pawns from rank 5 -> king exposed
    load_fen("8/3p4/8/K1P4r/8/8/8/7k b")
    assert play("d7", "d5")[0]
    got = engine_moves("W")
    assert mv("c5d6").isdisjoint(got), "pinned en passant accepted"
    assert mv("c5c6") <= got, "the ordinary pawn push must still be legal"


@case("en passant: legal when it captures the pawn that is giving check")
def _():
    load_fen("8/8/8/3k4/5p2/8/4P3/4K3 w")
    assert play("e2", "e4")[0]                    # e4 pawn attacks d5 -> black is in check
    assert lm.get_game_status(ci.KB) == "check"
    got = engine_moves("B")
    assert mv("f4e3") <= got, "capturing the checking pawn en passant must be allowed"
    ok, cap = play("f4", "e3")
    assert ok and lm.get_game_status(ci.KB) == "ongoing"


@case("state: get_state / set_state round-trip, reset_state clears both pieces of state")
def _():
    load_fen("r3k2r/3p4/8/4P3/8/8/8/R3K2R b")
    assert play("d7", "d5")[0]
    snap = lm.get_state()
    assert snap[0] == (3, 5)
    assert play("e5", "d6")[0]
    lm.set_state(snap)
    assert lm.get_state() == snap
    lm.reset_state()
    assert getattr(ci, "EP_TARGET") is None and getattr(ci, "CASTLING") is None


@case("state: validation (check_move) never changes ep target or castling rights")
def _():
    load_fen("r3k2r/3p4/8/4P3/8/8/8/R3K2R b")
    assert play("d7", "d5")[0]
    before = lm.get_state()
    engine_moves("W"); engine_moves("B")
    assert lm.get_state() == before


# ==========================================================================
# 8. GAME STATUS, TURN, PROMOTION
# ==========================================================================

def king_of(color):
    return PIECES["KW" if color == "W" else "KB"]


@case("status: is_in_check — rook, knight, pawn, bishop attackers")
def _():
    for fen, expected in [
        ("k7/8/8/8/8/8/8/K6r w", True),       # rook along the rank
        ("k7/8/8/8/8/8/1r6/K7 w", False),     # rook attacks b-file / rank 2 only
        ("k7/8/8/8/8/8/8/K1R4r w", False),    # own rook blocks
        ("k7/8/8/8/8/1n6/8/K7 w", True),      # knight
        ("k7/8/8/8/8/8/1p6/K7 w", True),      # black pawn attacks a1
        ("k7/8/8/8/3b4/8/8/K7 w", True),      # bishop on the long diagonal
        ("k7/8/8/8/8/8/P7/K7 w", False),      # friendly pawn is not an attacker
    ]:
        load_fen(fen)
        got = lm.is_in_check(king_of("W"))
        assert got is expected, f"{fen}: is_in_check={got}, expected {expected}"
    load_fen("k6R/8/8/8/8/8/8/K7 b")
    assert lm.is_in_check(king_of("B")) is True, "black king attacked by Rh8"


@case("status: is_in_check / get_game_status never modify the board")
def _():
    for fen in ["rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w",
                "k7/8/8/8/8/8/8/K6r w", "7k/5Q2/6K1/8/8/8/8/8 b"]:
        side = load_fen(fen)
        before = full_state()
        lm.is_in_check(king_of("W"))
        lm.get_game_status(king_of("W" if side == "w" else "B"))
        assert full_state() == before, f"state changed in {fen}"


@case("status: ongoing / check / checkmate / stalemate on known positions")
def _():
    cases = [
        ("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w", "W", "ongoing"),
        ("k7/8/8/8/8/8/8/K6r w", "W", "check"),
        ("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w", "W", "checkmate"),
        ("7k/5Q2/6K1/8/8/8/8/8 b", "B", "stalemate"),
        ("k7/8/8/8/8/8/8/K6r w", "W", "check"),
        ("6k1/5ppp/8/8/8/8/8/R5K1 b", "B", "ongoing"),
        ("R5k1/5ppp/8/8/8/8/8/6K1 b", "B", "checkmate"),  # back-rank mate
    ]
    for fen, color, want in cases:
        load_fen(fen)
        got = lm.get_game_status(king_of(color))
        assert got == want, f"{fen}: got {got!r}, expected {want!r}"


@case("status: get_current_game_status follows Turn")
def _():
    load_fen("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w")
    ci.Turn = 0
    assert lm.get_current_game_status() == "checkmate"
    ci.Turn = 1
    assert lm.get_current_game_status() == "ongoing", "black is not in check there"


@case("turn: a move by the side NOT to move is refused, and changes nothing")
def _():
    restore(INITIAL)
    before = full_state()
    assert play("e7", "e5", respect_turn=True) == (False, None), "black moved on white's turn"
    assert ci.Turn == 0 and full_state() == before
    assert play("e2", "e4", respect_turn=True)[0] is True
    assert play("d2", "d4", respect_turn=True) == (False, None), "white moved twice in a row"
    assert ci.Turn == 1


@case("turn: white can move first and sides alternate through a short game")
def _():
    restore(INITIAL)
    for frm, to in [("e2", "e4"), ("e7", "e5"), ("g1", "f3"), ("b8", "c6")]:
        assert play(frm, to, respect_turn=True)[0] is True, f"{frm}{to} rejected"


@case("status: make_move flips Turn on success only")
def _():
    restore(INITIAL)
    assert ci.Turn == 0
    assert play("e2", "e5", respect_turn=True) == (False, None)
    assert ci.Turn == 0, "Turn changed after an illegal move"
    assert play("e2", "e4", respect_turn=True)[0] is True
    assert ci.Turn == 1
    assert play("e7", "e5", respect_turn=True)[0] is True
    assert ci.Turn == 0


@case("status: mate/stalemate/check detection matches python-chess (corpus)", "oracle")
def _():
    need_oracle()
    problems = []
    for fen in CORPUS:
        for turn in (True, False):
            board = chess.Board(fen)
            board.turn = turn
            board.ep_square = None
            board.set_castling_fen("KQkq")   # python-chess drops every right the position cannot support
            if board.was_into_check():
                continue
            try:
                load_fen(board.board_fen() + " w")
            except FenError as exc:
                problems.append(str(exc))
                continue
            want = oracle_status(board)
            got = lm.get_game_status(king_of("W" if turn else "B"))
            if got != want:
                problems.append(f"FEN {board.fen()}: engine says {got}, python-chess says {want}")
    report(problems, "game status disagrees with python-chess")


@case("status: status matches python-chess along random playouts", "oracle")
def _():
    need_oracle()
    rng = random.Random(ARGS.seed + 1)
    problems = []
    for g in range(max(10, ARGS.games // 2)):
        restore(INITIAL)
        ci.Turn = 0
        board = chess.Board()
        for ply in range(ARGS.plies):
            if len(problems) >= 8:
                break
            want = oracle_status(board)
            got = lm.get_game_status(king_of("W" if board.turn else "B"))
            if got != want:
                problems.append(f"FEN {board.fen()}: engine {got}, python-chess {want}\n"
                                f"      line: {' '.join(m.uci() for m in board.move_stack)}")
                break
            moves = playable_moves(board)
            if not moves:
                break
            move = rng.choice(moves)
            if not apply_move_both(board, move, problems):
                break
            board.push(move)
    report(problems, "random-playout status")


@case("promotion: pawn reaching the last rank becomes a queen with a unique rep")
def _():
    load_fen("7k/PP6/8/8/8/8/8/K7 w")
    assert play("a7", "a8")[0] is True
    q1 = ci.game_board[7][0]
    assert q1["rep"][0] == "Q" and q1["rep"][1] == "W", q1["rep"]
    assert play("b7", "b8")[0] is True
    q2 = ci.game_board[7][1]
    reps = [p["rep"] for p in ci.game_piece]
    assert len(set(reps)) == 32, f"duplicate reps after promotion: {sorted(reps)}"
    assert q1["rep"] != q2["rep"]
    assert not invariant_problems()


@case("promotion: promoted piece moves like a queen and its attacks count")
def _():
    load_fen("k7/7P/8/8/8/8/8/K7 w")
    assert play("h7", "h8")[0] is True
    q = ci.game_board[7][7]
    t = pseudo_targets(q)
    assert parse_sq("h1") in t and parse_sq("b8") in t and parse_sq("d4") in t, fmt_sqs(t)
    assert lm.is_in_check(king_of("B")) is True, "new queen on h8 checks the king on a8"


@case("promotion: capturing promotion (b7xa8) and black promotion")
def _():
    load_fen("r6k/1P6/8/8/8/8/8/K7 w")
    victim = ci.game_board[7][0]
    ok, cap = play("b7", "a8")
    assert ok and cap is victim and tuple(victim["pos"]) == (-1, -1)
    assert ci.game_board[7][0]["rep"][0] == "Q"
    load_fen("k7/8/8/8/8/8/p7/7K b")
    assert play("a2", "a1")[0] is True
    p = ci.game_board[0][0]
    assert p["rep"][0] == "Q" and p["rep"][1] == "B", p["rep"]


@case("promotion: make_promotion rejects bad letters and numbers pieces correctly")
def _():
    load_fen("7k/P7/8/8/8/8/8/K7 w")
    pawn = ci.game_board[6][0]
    before = pawn["rep"]
    for bad in [None, "K", "x", "", "P"]:
        try:
            ok = lm.make_promotion(pawn, bad)
        except Exception as exc:  # noqa: BLE001
            raise AssertionError(f"make_promotion({bad!r}) raised {type(exc).__name__}")
        assert ok is False and pawn["rep"] == before, f"{bad!r} should be rejected untouched"
    assert lm.make_promotion(pawn, "n") is True
    assert pawn["rep"][0] == "N" and pawn["rep"][1] == "W"
    assert len({p["rep"] for p in ci.game_piece}) == 32, "rep collided with an existing piece"


@case("api: check_move(ret_tar=True) returns offsets without touching the board")
def _():
    load_fen("k7/8/8/3N4/8/8/8/7K w")
    before = full_state()
    t = lm.check_move((0, 0), PIECES["NW1"], ci.game_board, False, False, True)
    assert isinstance(t, set) and len(t) == 8, t
    assert full_state() == before


# --------------------------------------------------------------------------
# Runner
# --------------------------------------------------------------------------

ARGS = None


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="", help="only run tests whose name contains this")
    ap.add_argument("-v", action="store_true", help="show tracebacks")
    ap.add_argument("--depth", type=int, default=3, help="tree-walk depth (default 3)")
    ap.add_argument("--games", type=int, default=40, help="random playouts")
    ap.add_argument("--plies", type=int, default=80, help="plies per playout")
    ap.add_argument("--seed", type=int, default=1234)
    ap.add_argument("--no-oracle", action="store_true", help="skip python-chess tests")
    ARGS = ap.parse_args()

    results = {"PASS": 0, "FAIL": 0, "GAP": 0, "SKIP": 0}
    failed, gaps = [], []
    print("\n=============== CHESS ENGINE END-TO-END SUITE ===============")
    if chess is None:
        print("(python-chess not found: oracle tests will be skipped)")
    for name, kind, fn in TESTS:
        if ARGS.k and ARGS.k.lower() not in name.lower():
            continue
        if kind == "oracle" and ARGS.no_oracle:
            continue
        restore(INITIAL)
        ci.Turn = 0
        try:
            fn()
            results["PASS"] += 1
            print(f"[PASS] {name}")
        except Skip as exc:
            results["SKIP"] += 1
            print(f"[SKIP] {name}: {exc}")
        except Exception as exc:  # noqa: BLE001
            status = "GAP " if kind == "gap" else "FAIL"
            results["GAP" if kind == "gap" else "FAIL"] += 1
            (gaps if kind == "gap" else failed).append(name)
            first = str(exc).strip() or type(exc).__name__
            print(f"[{status}] {name}\n    {type(exc).__name__}: {first}")
            if ARGS.v:
                traceback.print_exc()
        finally:
            restore(INITIAL)

    print("\n==============================================================")
    print("  ".join(f"{k}: {v}" for k, v in results.items()))
    if failed:
        print("\nFAILED:")
        for n in failed:
            print("  -", n)
    if gaps:
        print("\nNOT IMPLEMENTED YET (informational, not counted as failures):")
        for n in gaps:
            print("  -", n)
    if not failed:
        print("\nNo failures." if not gaps else "\nNo failures (gaps remain).")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()