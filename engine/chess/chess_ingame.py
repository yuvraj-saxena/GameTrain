#BLACKS
RB1={
    "rep": "RB1",
    "pos":(0,7),
}
RB2={
    "rep": "RB2",
    "pos":(7,7),
}
NB1={
    "rep": "NB1",
    "pos":(1,7),
}
NB2={
    "rep": "NB2",
    "pos":(6,7),
}
BB1={
    "rep": "BB1",
    "pos":(2,7),
}
BB2={
    "rep": "BB2",
    "pos":(5,7),
}
PB1={
    "rep": "PB1",
    "pos":(0,6),
}
PB2={
    "rep": "PB2",
    "pos":(1,6),
}
PB3={
    "rep": "PB3",
    "pos":(2,6),
}
PB4={
    "rep": "PB4",
    "pos":(3,6),
}
PB5={
    "rep": "PB5",
    "pos":(4,6),
}
PB6={
    "rep": "PB6",
    "pos":(5,6),
}
PB7={
    "rep": "PB7",
    "pos":(6,6),
}
PB8={
    "rep": "PB8",
    "pos":(7,6),
}
QB={
    "rep": "QB",
    "pos":(3,7),
}
KB={
    "rep": "KB",
    "pos":(4,7),
}

#WHITES
RW1={
    "rep": "RW1",
    "pos":(0,0),
}
RW2={
    "rep": "RW2",
    "pos":(7,0),
}
NW1={
    "rep": "NW1",
    "pos":(1,0),
}
NW2={
    "rep": "NW2",
    "pos":(6,0),
}
BW1={
    "rep": "BW1",
    "pos":(2,0),
}
BW2={
    "rep": "BW2",
    "pos":(5,0),
}
PW1={
    "rep": "PW1",
    "pos":(0,1),
}
PW2={
    "rep": "PW2",
    "pos":(1,1),
}
PW3={
    "rep": "PW3",
    "pos":(2,1),
}
PW4={
    "rep": "PW4",
    "pos":(3,1),
}
PW5={
    "rep": "PW5",
    "pos":(4,1),
}
PW6={
    "rep": "PW6",
    "pos":(5,1),
}
PW7={
    "rep": "PW7",
    "pos":(6,1),
}
PW8={
    "rep": "PW8",
    "pos":(7,1),
}
QW={
    "rep": "QW",
    "pos":(3,0),
}
KW={
    "rep": "KW",
    "pos":(4,0),
}


game_board=[
    [RW1, NW1, BW1, QW, KW, BW2, NW2, RW2],
    [PW1, PW2, PW3, PW4, PW5, PW6, PW7, PW8],
    [0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0],
    [PB1, PB2, PB3, PB4, PB5, PB6, PB7, PB8],
    [RB1, NB1, BB1, QB, KB, BB2, NB2, RB2],
]
Turn=0 #NOTE: 0=WHITE, 1=BLACK
EP_TARGET=None   #en passant: square a pawn may capture onto right now (set by make_move)
CASTLING=None    #castling rights dict; None = derive from the board (see chess_legal_moves._rights)
game_piece=[RW1,NW1,BW1,RW2,NW2,BW2,QW,KW,PW1, PW2, PW3, PW4, PW5, PW6, PW7, PW8, RB1,NB1,BB1,RB2,NB2,BB2,QB,KB,PB1, PB2, PB3, PB4, PB5, PB6, PB7, PB8]
