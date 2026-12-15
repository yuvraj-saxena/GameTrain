import sys 
sys.path.append("GameTrain/engine/chess")
import chess_ingame

def check_penultimate(move,game_board,color):
    a,b=move
    checks={(-2,2),(-1,2),(0,2),(1,2),(2,2),
            (-2,1),(-1,1),(0,1),(1,1),(2,1),
            (-2,0),(-1,0),(0,0),(1,0),(2,0),
            (-2,-1),(-1,-1),(0,-1),(1,-1),(2,-1),
            (-2,-2),(-1,-2),(0,-2),(1,-2),(2,-2),}
    for check in checks:
        x,y=check
        if(0<=a+x<8 and 0<=b+y<8 and game_board[b+y][a+x]!=0 and game_board[b+y][a+x]["rep"][1]!=color):
            return True 
    return False

def check_place(game_pieces,move,game_board,color):
    if(color=="W"):
        l=17
        u=32
    else:
        l=0
        u=16
    for i in range(l,u):
        if(game_pieces[i]["rep"][0]!="K"):
            flag,cap=check_move(move,game_pieces[i],game_board,True)
        else:
            flag=check_penultimate(move,game_board,color)
        if(flag):
            return False 
    return True 

def check_target(choice,targets,move,game_board,piece): #checks if move is in boundary+move is valid if capture is possible then returns capture piece too otherwise none
    a,b=move
    if choice in targets and a>=0 and a<8 and b>=0 and b<8:
        if(game_board[b][a]!=0 and game_board[b][a]["rep"][1]==piece["rep"][1]):
            return False,None #boolean, piece to be captured
        elif(game_board[b][a]==0):
            return True,None
        elif(game_board[b][a]["rep"][1]!=piece["rep"][1]):
            return True,game_board[b][a]
    else:
        return False,None

def check_knight(move, piece, game_board):
    x,y=piece["pos"]
    a,b=move
    choice=(a-x,b-y)
    targets={(1,2),(-1,2),(2,1),(2,-1),(-1,-2),(1,-2),(-2,1),(-2,-1)}
    return check_target(choice,targets,move,game_board,piece)
    
def check_pawn(move, piece, game_board,f=False):
    x,y=piece["pos"]
    a,b=move
    choice=(a-x,b-y)
    targets=set()
    if(piece["rep"][1]=="W"):
        if(game_board[y+1][x]==0):
            targets.add((0,1))
        if((0<=y+1<8 and 0<=x-1<8 and game_board[y+1][x-1]!=0 and game_board[y+1][x-1]["rep"][1]!=piece["rep"][1]) or (f and 0<=y+1<8 and 0<=x-1<8 and y+1==a and x-1==b)):
            targets.add((-1,1))
        if((0<=y+1<8 and 0<=x+1<8 and game_board[y+1][x+1]!=0 and game_board[y+1][x+1]["rep"][1]!=piece["rep"][1])or (f and 0<=y+1<8 and 0<=x+1<8 and y+1==a and x+1==b)):
            targets.add((1,1))
    else:
        if(game_board[y-1][x]==0):
            targets.add((0,-1))
        if((0<=y-1<8 and 0<=x-1<8 and game_board[y-1][x-1]!=0 and game_board[y-1][x-1]["rep"][1]!=piece["rep"][1])):
            targets.add((-1,-1))
        if((0<=y-1<8 and 0<=x+1<8 and game_board[y-1][x+1]!=0 and game_board[y-1][x+1]["rep"][1]!=piece["rep"][1])):
            targets.add((1,-1))
    return check_target(choice,targets,move,game_board,piece)

def check_rook(move, piece, game_board):
    x,y=piece["pos"]
    a,b=move
    choice=(a-x,b-y)
    targets=set()
    for i in range(1,8-y): #+ve up
        if(game_board[y+i][x]!=0 and game_board[y+i][x]["rep"][1]==piece["rep"][1]):
            break 
        elif(game_board[y+i][x]!=0 and game_board[y+i][x]["rep"][1]!=piece["rep"][1]):
            targets.add((0,i))
            break
        targets.add((0,i))
    for i in range(1,y+1-0): #-ve down
        if(game_board[y-i][x]!=0 and game_board[y-i][x]["rep"][1]==piece["rep"][1]):
            break
        elif(game_board[y-i][x]!=0 and game_board[y-i][x]["rep"][1]!=piece["rep"][1]):
            targets.add((0,-i))
            break
        targets.add((0,-i))
    for i in range(1,8-x): #+ve right
        if(game_board[y][x+i]!=0 and game_board[y][x+i]["rep"][1]==piece["rep"][1]):
            break
        elif(game_board[y][x+i]!=0 and game_board[y][x+i]["rep"][1]!=piece["rep"][1]):
            targets.add((i,0))
            break
        targets.add((i,0))
    for i in range(1,x+1-0): #-ve left
        if(game_board[y][x-i]!=0 and game_board[y][x-i]["rep"][1]==piece["rep"][1]):
            break
        elif(game_board[y][x-i]!=0 and game_board[y][x-i]["rep"][1]!=piece["rep"][1]):
            targets.add((-i,0))
            break
        targets.add((-i,0))
    return check_target(choice,targets,move,game_board,piece)

def check_bishop(move, piece, game_board):
    x,y=piece["pos"]
    a,b=move
    choice=(a-x,b-y)
    targets=set()
    f1=True
    f2=True
    for i in range(1,8-y): #+ve up
        if(not f1 and not f2):
            break
        if(((y+i>7 or y+i<0) or (x+i>7 or x+i<0)) or (game_board[y+i][x+i]!=0 and game_board[y+i][x+i]["rep"][1]==piece["rep"][1])):
            f1=False
        elif(game_board[y+i][x+i]!=0 and game_board[y+i][x+i]["rep"][1]!=piece["rep"][1]):
            f1=False
            targets.add((i,i))
        if(((y+i>7 or y+i<0) or (x-i>7 or x-i<0)) or (game_board[y+i][x-i]!=0 and game_board[y+i][x-i]["rep"][1]==piece["rep"][1])):
            f2=False
        elif(game_board[y+i][x-i]!=0 and game_board[y+i][x-i]["rep"][1]!=piece["rep"][1]):
            f2=False
            targets.add((-i,i))
        if(f1): 
            targets.add((i,i))
        if(f2):
            targets.add((-i,i))
    f1=True
    f2=True
    for i in range(1,y+1-0): #-ve down
        if(not f1 and not f2):
            break
        if(((y-i>7 or y-i<0) or (x+i>7 or x+i<0)) or (game_board[y-i][x+i]!=0 and game_board[y-i][x+i]["rep"][1]==piece["rep"][1])):
            f1=False
        elif(game_board[y-i][x+i]!=0 and game_board[y-i][x+i]["rep"][1]!=piece["rep"][1]):
            f1=False
            targets.add((i,-i))
        if(((y-i>7 or y-i<0) or (x-i>7 or x-i<0)) or (game_board[y-i][x-i]!=0 and game_board[y-i][x-i]["rep"][1]==piece["rep"][1])):
            f2=False
        elif(game_board[y-i][x-i]!=0 and game_board[y-i][x-i]["rep"][1]!=piece["rep"][1]):
            f2=False
            targets.add((-i,-i))
        if(f1):
            targets.add((i,-i))
        if(f2):
            targets.add((-i,-i))
    return check_target(choice,targets,move,game_board,piece)

def check_queen(move, piece, game_board):
    x,y=piece["pos"]
    a,b=move
    choice=(a-x,b-y)
    targets=set()
    f1=True
    f2=True
    f3=True
    for i in range(1,8-y): #+ve up
        if(not f1 and not f2 and not f3):
            break
        if(((y+i>7 or y+i<0))or(game_board[y+i][x]!=0 and game_board[y+i][x]["rep"][1]==piece["rep"][1])):
            f1=False
        elif(game_board[y+i][x]!=0 and game_board[y+i][x]["rep"][1]!=piece["rep"][1]):
            f1=False
            targets.add((0,i))
        if(((y+i>7 or y+i<0)or(x+i>7 or x+i<0))or(game_board[y+i][x+i]!=0 and game_board[y+i][x+i]["rep"][1]==piece["rep"][1])):
            f2=False
        elif(game_board[y+i][x+i]!=0 and game_board[y+i][x+i]["rep"][1]!=piece["rep"][1]):
            f2=False
            targets.add((i,i))
        if(((y+i>7 or y+i<0)or(x-i>7 or x-i<0))or(game_board[y+i][x-i]!=0 and game_board[y+i][x-i]["rep"][1]==piece["rep"][1])):
            f3=False
        elif(game_board[y+i][x-i]!=0 and game_board[y+i][x-i]["rep"][1]!=piece["rep"][1]):
            f3=False
            targets.add((-i,i))
        if(f1):
            targets.add((0,i))
        if(f2):
            targets.add((i,i))
        if(f3):
            targets.add((-i,i))
    f1=True
    f2=True
    f3=True
    for i in range(1,y+1-0): #-ve down
        if(not f1 and not f2 and not f3):
            break
        if(((y-i>7 or y-i<0))or(game_board[y-i][x]!=0 and game_board[y-i][x]["rep"][1]==piece["rep"][1])):
            f1=False
        elif(game_board[y-i][x]!=0 and game_board[y-i][x]["rep"][1]!=piece["rep"][1]):
            f1=False
            targets.add((0,-i))
        if(((y-i>7 or y-i<0)or(x+i>7 or x+i<0))or(game_board[y-i][x+i]!=0 and game_board[y-i][x+i]["rep"][1]==piece["rep"][1])):
            f2=False
        elif(game_board[y-i][x+i]!=0 and game_board[y-i][x+i]["rep"][1]!=piece["rep"][1]): 
            f2=False
            targets.add((i,-i))
        if(((y-i>7 or y-i<0)or(x-i>7 or x-i<0))or(game_board[y-i][x-i]!=0 and game_board[y-i][x-i]["rep"][1]==piece["rep"][1])):
            f3=False
        elif(game_board[y-i][x-i]!=0 and game_board[y-i][x-i]["rep"][1]!=piece["rep"][1]):
            f3=False
            targets.add((-i,-i))
        if(f1):
            targets.add((0,-i))
        if(f2):
            targets.add((i,-i))
        if(f3):
            targets.add((-i,-i))

    for i in range(1,8-x): #+ve right
        if(((x+i>7 or x+i<0))or(game_board[y][x+i]!=0 and game_board[y][x+i]["rep"][1]==piece["rep"][1])):
            break
        elif(game_board[y][x+i]!=0 and game_board[y][x+i]["rep"][1]!=piece["rep"][1]):
            targets.add((i,0))
            break
        targets.add((i,0))

    for i in range(1,x+1-0): #-ve left
        if(((x-i>7 or x-i<0))or(game_board[y][x-i]!=0 and game_board[y][x-i]["rep"][1]==piece["rep"][1])):
            break
        elif(game_board[y][x-i]!=0 and game_board[y][x-i]["rep"][1]!=piece["rep"][1]):
            targets.add((-i,0))
            break
        targets.add((-i,0))
    return check_target(choice,targets,move,game_board,piece)

def check_king(move, piece, game_board):
    x,y=piece["pos"]
    a,b=move
    choice=(a-x,b-y)
    targets={(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1)}
    flag1,capiece=check_target(choice,targets,move,game_board,piece)
    flag2=check_place(chess_ingame.game_piece,move,game_board,piece["rep"][1])
    if(flag1 and flag2):
        return True,capiece 
    else:
        return False,None

def check_move(move, piece, game_board,pawn_check=False):
    if(piece["rep"][0]=="N"):
        return check_knight(move,piece,game_board)
    elif(piece["rep"][0]=="P"):
        return check_pawn(move,piece,game_board,pawn_check)
    elif(piece["rep"][0]=="R"):
        return check_rook(move,piece,game_board)
    elif(piece["rep"][0]=="B"):
        return check_bishop(move,piece,game_board)
    elif(piece["rep"][0]=="Q"):
        return check_queen(move,piece,game_board)
    elif(piece["rep"][0]=="K"):
        return check_king(move,piece,game_board)

#NOTE: threat detection on piece's move yet to be implemented 