import sys 
sys.path.append("GameTrain/engine/chess")
import chess_ingame


def pawn_check_king(move,piece,game_board):
    x,y=piece["pos"]
    a,b=move #piece's move
    col=piece["rep"][1]
    if(piece["rep"][0]=="K"):
        king_pos=move
        king_og=(x,y)
    elif(col=="W"):
        king_pos=chess_ingame.KW["pos"]
        king_og=king_pos
    else:
        king_pos=chess_ingame.KB["pos"] #will be move to check_place
        king_og=king_pos

    piece["pos"]=move
    game_board[y][x]=0 #temporarily move the piece to intended place
    atb_a=game_board[b][a]
    game_board[b][a]=piece
    if(atb_a!=0):
        atb_a["pos"]=(-1,-1) #temporarily remove the piece to check for king's safety
    try: 
        flag=check_place(chess_ingame.game_piece,king_pos,game_board,col,king_og,piece["rep"][0])
    finally: #finally block required to restore original state if check_place raises exception.
        piece["pos"]=(x,y)
        game_board[y][x]=piece
        game_board[b][a]=atb_a #restore original positions
        if(atb_a!=0):
            atb_a["pos"]=(a,b)
    return flag 

def check_penultimate(move,game_board,color,piece_pos): #checks any threat in 5x5 sq vicinity of king's move
    a,b=move
    x,y=piece_pos
    choice=(a-x,b-y)
    check_l={
        (-1,1):[(-2,2),(-1,2),(0,2),(-2,0),(-2,1)],
        (0,1):[(-1,2),(0,2),(1,2)],
        (1,1):[(0,2),(1,2),(2,2),(2,1),(2,0)],
        (1,0):[(2,1),(2,0),(2,-1)],
        (1,-1):[(2,0),(2,-1),(2,-2),(1,-2),(0,-2)],
        (0,-1):[(1,-2),(0,-2),(-1,-2)],
        (-1,-1):[(0,-2),(-1,-2),(-2,-2),(-2,-1),(-2,0)],
        (-1,0):[(-2,-1),(-2,0),(-2,1)]
    }
    checks={(-2,2),(-1,2),(0,2),(1,2),(2,2),
            (-2,1),(-1,1),(0,1),(1,1),(2,1),
            (-2,0),(-1,0),(0,0),(1,0),(2,0),
            (-2,-1),(-1,-1),(0,-1),(1,-1),(2,-1),
            (-2,-2),(-1,-2),(0,-2),(1,-2),(2,-2),}
    for check in check_l[choice]:
        m,n=check
        if(0<=m+x<8 and 0<=n+y<8 and game_board[n+y][m+x]!=0 and game_board[n+y][m+x]["rep"][1]!=color and game_board[n+y][m+x]["rep"][0] == "K"):
            return True 
    return False

def check_place(game_pieces,move,game_board,color,piece_pos,rep): #check's if a king's move might pose any check/threat
    if(color=="W"):
        l=16
        u=32
    else:
        l=0
        u=16
    for i in range(l,u):
        x,y=game_pieces[i]["pos"]
        if not (0<=x<8 and 0<=y<8):
            continue
        if(game_pieces[i]["rep"][0]!="K"):
            flag,cap=check_move(move,game_pieces[i],game_board,True,False)
        else:
            flag=False
            if(rep=="K"):
                flag=check_penultimate(move,game_board,color,piece_pos)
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

#+++++++++Check for all pawn's legal moves+++++++++


def check_knight(move, piece, game_board,recursion,ret_tar):
    x,y=piece["pos"]
    a,b=move
    choice=(a-x,b-y)
    targets={(1,2),(-1,2),(2,1),(2,-1),(-1,-2),(1,-2),(-2,1),(-2,-1)}
    if(ret_tar):
        return targets
    flag,cap=check_target(choice,targets,move,game_board,piece)
    if(recursion):
        return (flag and pawn_check_king(move,piece,game_board)),cap
    else:
        return flag,cap    

def check_pawn(move, piece, game_board,f=False,recursion=True,ret_tar=False):
    x,y=piece["pos"]
    a,b=move
    choice=(a-x,b-y)
    targets=set()
    if(piece["rep"][1]=="W"):
        if(game_board[y+1][x]==0):
            targets.add((0,1))
            if y == 1 and game_board[y+2][x] == 0:
                targets.add((0, 2))
        if((0<=y+1<8 and 0<=x-1<8 and game_board[y+1][x-1]!=0 and game_board[y+1][x-1]["rep"][1]!=piece["rep"][1]) or (f and 0<=y+1<8 and 0<=x-1<8 and y+1==b and x-1==a)):
            targets.add((-1,1))
        if((0<=y+1<8 and 0<=x+1<8 and game_board[y+1][x+1]!=0 and game_board[y+1][x+1]["rep"][1]!=piece["rep"][1])or (f and 0<=y+1<8 and 0<=x+1<8 and y+1==b and x+1==a)):
            targets.add((1,1))
    else:
        if(game_board[y-1][x]==0):
            targets.add((0,-1))
            if y == 6 and game_board[y-2][x] == 0:
                targets.add((0, -2))
        if((0<=y-1<8 and 0<=x-1<8 and game_board[y-1][x-1]!=0 and game_board[y-1][x-1]["rep"][1]!=piece["rep"][1]) or (f and 0<=y-1<8 and 0<=x-1<8 and y-1==b and x-1==a)):
            targets.add((-1,-1))
        if((0<=y-1<8 and 0<=x+1<8 and game_board[y-1][x+1]!=0 and game_board[y-1][x+1]["rep"][1]!=piece["rep"][1]) or (f and 0<=y-1<8 and 0<=x+1<8 and y-1==b and x+1==a)):
            targets.add((1,-1))
    if(ret_tar):
        return targets
    flag,cap=check_target(choice,targets,move,game_board,piece)
    if(recursion):
        return (flag and pawn_check_king(move,piece,game_board)),cap
    else:
        return flag,cap
    
def check_rook(move, piece, game_board,recursion,ret_tar):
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
    if(ret_tar):
        return targets
    flag,cap=check_target(choice,targets,move,game_board,piece)
    if(recursion):
        return (flag and pawn_check_king(move,piece,game_board)),cap
    else:
        return flag,cap

def check_bishop(move, piece, game_board,recursion,ret_tar):
    x,y=piece["pos"]
    a,b=move
    choice=(a-x,b-y)
    targets=set()

    
    # Up-right
    for i in range(1, min(8-x, 8-y)):
        if game_board[y+i][x+i] != 0:
            if game_board[y+i][x+i]["rep"][1] != piece["rep"][1]:
                targets.add((i, i))
            break
        targets.add((i, i))

    # Up-left
    for i in range(1, min(x+1, 8-y)):
        if game_board[y+i][x-i] != 0:
            if game_board[y+i][x-i]["rep"][1] != piece["rep"][1]:
                targets.add((-i, i))
            break
        targets.add((-i, i))

    # Down-right
    for i in range(1, min(8-x, y+1)):
        if game_board[y-i][x+i] != 0:
            if game_board[y-i][x+i]["rep"][1] != piece["rep"][1]:
                targets.add((i, -i))
            break
        targets.add((i, -i))

    # Down-left
    for i in range(1, min(x+1, y+1)):
        if game_board[y-i][x-i] != 0:
            if game_board[y-i][x-i]["rep"][1] != piece["rep"][1]:
                targets.add((-i, -i))
            break
        targets.add((-i, -i))
    if(ret_tar):
        return targets
    
    flag,cap=check_target(choice,targets,move,game_board,piece)
    if(recursion):
        return (flag and pawn_check_king(move,piece,game_board)),cap
    else:
        return flag,cap
    

def check_queen(move, piece, game_board,recursion,ret_tar):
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

    # Up-right
    for i in range(1, min(8-x, 8-y)):
        if game_board[y+i][x+i] != 0:
            if game_board[y+i][x+i]["rep"][1] != piece["rep"][1]:
                targets.add((i, i))
            break
        targets.add((i, i))
    
        # Up-left
    for i in range(1, min(x+1, 8-y)):
        if game_board[y+i][x-i] != 0:
            if game_board[y+i][x-i]["rep"][1] != piece["rep"][1]:
                targets.add((-i, i))
            break
        targets.add((-i, i))
    
        # Down-right
    for i in range(1, min(8-x, y+1)):
        if game_board[y-i][x+i] != 0:
            if game_board[y-i][x+i]["rep"][1] != piece["rep"][1]:
                targets.add((i, -i))
            break
        targets.add((i, -i))
    
        # Down-left
    for i in range(1, min(x+1, y+1)):
        if game_board[y-i][x-i] != 0:
            if game_board[y-i][x-i]["rep"][1] != piece["rep"][1]:
                targets.add((-i, -i))
            break
        targets.add((-i, -i))

    if(ret_tar):
        return targets

    flag,cap=check_target(choice,targets,move,game_board,piece)
    if(recursion):
        return (flag and pawn_check_king(move,piece,game_board)),cap
    else:
        return flag,cap

def check_king(move, piece, game_board,recursion,ret_tar):
    x,y=piece["pos"]
    a,b=move
    choice=(a-x,b-y)
    targets={(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1)}
    if(ret_tar):
        return targets
    flag1,capiece=check_target(choice,targets,move,game_board,piece)
    if(recursion and flag1):
        flag2=pawn_check_king(move,piece,game_board)
        if(flag2):
            return True,capiece 
        else:
            return False,None
    else:
        return flag1,capiece

#++Checks all pawn's using pawn-wise function checks++

def check_move(move, piece, game_board,pawn_check=False,recursion=True,ret_tar=False): #recursion parameter added to aviod infinite recursion during pawn_check
    if(piece["rep"][0]=="N"):
        return check_knight(move,piece,game_board,recursion,ret_tar)
    elif(piece["rep"][0]=="P"):
        return check_pawn(move,piece,game_board,pawn_check,recursion,ret_tar) #Pawn-check helps in checking threat for king diagonally.
    elif(piece["rep"][0]=="R"):
        return check_rook(move,piece,game_board,recursion,ret_tar)
    elif(piece["rep"][0]=="B"):
        return check_bishop(move,piece,game_board,recursion,ret_tar)
    elif(piece["rep"][0]=="Q"):
        return check_queen(move,piece,game_board,recursion,ret_tar)
    elif(piece["rep"][0]=="K"):
        return check_king(move,piece,game_board,recursion,ret_tar)

def make_promotion(piece,choice_letter):
    if((choice_letter==None)or(choice_letter.upper() not in {"Q","N","B","R"})):
        return False
    num=1
    pro=choice_letter.upper()+piece["rep"][1]
    used={p["rep"] for p in chess_ingame.game_piece}
    if(pro+str(num) in used):
        flag=True
    else:
        flag=False
    while(flag):
        num+=1
        if(pro+str(num) not in used):
            flag=False
    piece["rep"]=pro+str(num)
    return True

def is_in_check(piece):
    move=piece["pos"]
    if(piece["rep"][1]=="W"):
        l=16
        u=32
    else:
        l=0
        u=16
    for i in range(l,u):
        x,y=chess_ingame.game_piece[i]["pos"]
        if not (0<=x<8 and 0<=y<8):
            continue
        flag,cap=check_move(move,chess_ingame.game_piece[i],chess_ingame.game_board,True,False)
        if(flag):
            return True
    return False 

def check_legal_moves(piece):
    legal_moves = set()
    if piece["rep"][1] == "W":
        l = 0
        u = 16
    else:
        l = 16
        u = 32
    i = l
    while i < u and not legal_moves:
        mover = chess_ingame.game_piece[i]
        x, y = mover["pos"]
        if not (0 <= x < 8 and 0 <= y < 8):
            i += 1
            continue
        # Get possible movement offsets
        targets = check_move(
            (x, y),
            mover,
            chess_ingame.game_board,
            False,
            False,
            True
        )
        for dx, dy in targets:
            a, b = x + dx, y + dy
            if not (0 <= a < 8 and 0 <= b < 8):
                continue
            # Never count capturing the opposing king as a legal move
            target = chess_ingame.game_board[b][a]
            if target != 0 and target["rep"][0] == "K":
                continue
            # Validate the actual candidate move
            flag, cap = check_move(
                (a, b),
                mover,
                chess_ingame.game_board,
                False,
                True,
                False
            )
            if flag:
                legal_moves.add(((x, y), (a, b)))
                break
        i += 1
    return bool(legal_moves)

def get_game_status(king_piece):
    check = is_in_check(king_piece)
    moves = check_legal_moves(king_piece)
    if not moves:
        if check:
            return "checkmate"
        return "stalemate"
    if check:
        return "check"
    return "ongoing"

def get_current_game_status():
    king_piece = chess_ingame.KW if chess_ingame.Turn == 0 else chess_ingame.KB
    return get_game_status(king_piece)    

def make_move(move, piece, game_board):
    turn_check=0 if piece["rep"][1]=="W" else 1
    if(turn_check==chess_ingame.Turn):
        flag,cap=check_move(move,piece,game_board)
        if(flag):
            if(piece["rep"][0]=="P"):
                if((piece["rep"][1]=="W" and move[1]==7)or(piece["rep"][1]=="B" and move[1]==0)):
                    choice_piece="Q" #NOTE: We get this from frontend currently just a placeholder
                    if(not make_promotion(piece,choice_piece)):
                        return False,None
            x,y=piece["pos"]
            a,b=move
            game_board[y][x]=0
            piece["pos"]=move
            game_board[b][a]=piece
            if(cap!=None):
                cap["pos"]=(-1,-1) 
            chess_ingame.Turn=abs(1-chess_ingame.Turn)
            return True,cap
        else:
            return False,None 
    else:
        return False,None