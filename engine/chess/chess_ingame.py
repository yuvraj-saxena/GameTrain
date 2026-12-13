#BLACKS
RB1={
    "rep": "RB1",
    "pos":(0,7),
}
RB2={
    "rep": "RB2",
    "pos":(7,7),
}
KB1={
    "rep": "KB1",
    "pos":(1,7),
}
KB2={
    "rep": "KB2",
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
KGB={
    "rep": "KGB",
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
KW1={
    "rep": "KW1",
    "pos":(1,0),
}
KW2={
    "rep": "KW2",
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
KGW={
    "rep": "KGW",
    "pos":(4,0),
}


game_board=[
    [RW1["rep"], KW1["rep"], BW1["rep"], QW["rep"], KGW["rep"], BW2["rep"], KW2["rep"], RW2["rep"]]
    [PW1["rep"], PW2["rep"], PW3["rep"], PW4["rep"], PW5["rep"], PW6["rep"], PW7["rep"], PW8["rep"]],
    [0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 0],
    [RB1["rep"], KB1["rep"], BB1["rep"], QB["rep"], KGB["rep"], BB2["rep"], KB2["rep"], RB2["rep"]],
    [PB1["rep"], PB2["rep"], PB3["rep"], PB4["rep"], PB5["rep"], PB6["rep"], PB7["rep"], PB8["rep"]]
]
Turn=0 #NOTE: 0=WHITE, 1=BLACK
