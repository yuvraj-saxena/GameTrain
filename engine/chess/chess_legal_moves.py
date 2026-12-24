import sys 
sys.path.append("GameTrain/engine/chess")
import chess_ingame

# =====================================================================
#  Special-move state (en passant + castling)
#
#  chess_ingame.EP_TARGET : (x, y) square a pawn can capture onto en passant, or None.
#                           Set by make_move after a double pawn push, cleared by any other move.
#  chess_ingame.CASTLING  : {"WK":bool,"WQ":bool,"BK":bool,"BQ":bool}, or None.
#                           None means "derive from the board": a right exists when the king is
#                           on e1/e8 and the matching rook on its corner.  make_move keeps it
#                           up to date.  Call reset_state() whenever a new game / position is set up.
# =====================================================================

def reset_state():
    chess_ingame.EP_TARGET=None
    chess_ingame.CASTLING=None

def _derive_rights(game_board):
    def has(x,y,kind,col):
        p=game_board[y][x]
        return p!=0 and p["rep"][0]==kind and p["rep"][1]==col
    rights={}
    for col,home in (("W",0),("B",7)):
        king_home=has(4,home,"K",col)
        rights[col+"K"]=king_home and has(7,home,"R",col)
        rights[col+"Q"]=king_home and has(0,home,"R",col)
    return rights

def _rights():
    if getattr(chess_ingame,"CASTLING",None) is None:
        chess_ingame.CASTLING=_derive_rights(chess_ingame.game_board)
    return chess_ingame.CASTLING

def get_state():
    """Snapshot of (en passant target, castling rights) - for undo / search."""
    return (getattr(chess_ingame,"EP_TARGET",None),dict(_rights()))

def set_state(state):
    chess_ingame.EP_TARGET=state[0]
    chess_ingame.CASTLING=dict(state[1])

def _ep_destination(pawn,game_board):
    """Square `pawn` may capture onto en passant right now, else None."""
    ep=getattr(chess_ingame,"EP_TARGET",None)
    if ep is None:
        return None
    ex,ey=ep
    x,y=pawn["pos"]
    if(pawn["rep"][1]=="W"):
        want_y,victim_y,victim_col=5,4,"B"
    else:
        want_y,victim_y,victim_col=2,3,"W"
    if(ey!=want_y or y!=victim_y or abs(ex-x)!=1):
        return None
    if(game_board[ey][ex]!=0):
        return None
    victim=game_board[victim_y][ex]
    if(victim==0 or victim["rep"][0]!="P" or victim["rep"][1]!=victim_col):
        return None
    return (ex,ey)

def _square_attacked(square,by_color,game_board):
    """True if a piece of by_color attacks `square` (board scan, independent of check_move)."""
    tx,ty=square
    for dx,dy in ((1,2),(-1,2),(2,1),(2,-1),(-1,-2),(1,-2),(-2,1),(-2,-1)):
        nx,ny=tx+dx,ty+dy
        if(0<=nx<8 and 0<=ny<8):
            p=game_board[ny][nx]
            if(p!=0 and p["rep"][1]==by_color and p["rep"][0]=="N"):
                return True
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            nx,ny=tx+dx,ty+dy
            if((dx or dy) and 0<=nx<8 and 0<=ny<8):
                p=game_board[ny][nx]
                if(p!=0 and p["rep"][1]==by_color and p["rep"][0]=="K"):
                    return True
    py=ty-1 if by_color=="W" else ty+1  #a pawn attacks diagonally forward, so it stands "behind" the square
    if(0<=py<8):
        for dx in (-1,1):
            px=tx+dx
            if(0<=px<8):
                p=game_board[py][px]
                if(p!=0 and p["rep"][1]==by_color and p["rep"][0]=="P"):
                    return True
    for dirs,kinds in ((((1,0),(-1,0),(0,1),(0,-1)),"RQ"),(((1,1),(1,-1),(-1,1),(-1,-1)),"BQ")):
        for dx,dy in dirs:
            nx,ny=tx+dx,ty+dy
            while(0<=nx<8 and 0<=ny<8):
                p=game_board[ny][nx]
                if(p!=0):
                    if(p["rep"][1]==by_color and p["rep"][0] in kinds):
                        return True
                    break
                nx+=dx
                ny+=dy
    return False

def _can_castle(king,dx,game_board):
    """King on e1/e8 may castle towards dx>0 (king side) or dx<0 (queen side)."""
    x,y=king["pos"]
    col=king["rep"][1]
    home=0 if col=="W" else 7
    if((x,y)!=(4,home)):
        return False
    side="K" if dx>0 else "Q"
    if(not _rights().get(col+side,False)):
        return False
    rook=game_board[home][7 if dx>0 else 0]
    if(rook==0 or rook["rep"][0]!="R" or rook["rep"][1]!=col):
        return False
    for bx in ((5,6) if dx>0 else (1,2,3)):   #squares between king and rook must be empty
        if(game_board[home][bx]!=0):
            return False
    enemy="B" if col=="W" else "W"
    for tx in ((4,5,6) if dx>0 else (4,3,2)): #not in check, and may not pass through / land on an attacked square
        if(_square_attacked((tx,home),enemy,game_board)):
            return False
    return True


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

    ep_victim=None
    if(piece["rep"][0]=="P" and a!=x and game_board[b][a]==0):
        ep_victim=game_board[y][a] #en passant: the captured pawn is beside us, not on the target square
    piece["pos"]=move
    game_board[y][x]=0 #temporarily move the piece to intended place
    atb_a=game_board[b][a]
    game_board[b][a]=piece
    if(atb_a!=0):
        atb_a["pos"]=(-1,-1) #temporarily remove the piece to check for king's safety
    if(ep_victim not in (None,0)):
        game_board[y][a]=0
        ep_victim["pos"]=(-1,-1)
    try: 
        flag=check_place(chess_ingame.game_piece,king_pos,game_board,col,king_og,piece["rep"][0])
    finally: #finally block required to restore original state if check_place raises exception.
        piece["pos"]=(x,y)
        game_board[y][x]=piece
        game_board[b][a]=atb_a #restore original positions
        if(atb_a!=0):
            atb_a["pos"]=(a,b)
        if(ep_victim not in (None,0)):
            game_board[y][a]=ep_victim
            ep_victim["pos"]=(a,y)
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
    col=piece["rep"][1]
    d=1 if col=="W" else -1
    start_y=1 if col=="W" else 6
    if(0<=y+d<8): #a pawn on the last rank has no forward moves (and must not index off the board)
        if(game_board[y+d][x]==0):
            targets.add((0,d))
            if y==start_y and game_board[y+2*d][x]==0:
                targets.add((0,2*d))
        for dx in (-1,1):
            if(0<=x+dx<8):
                t=game_board[y+d][x+dx]
                if((t!=0 and t["rep"][1]!=col) or (f and y+d==b and x+dx==a)):
                    targets.add((dx,d))
    ep_dest=None
    if(not f):
        ep_dest=_ep_destination(piece,game_board)
        if(ep_dest is not None):
            targets.add((ep_dest[0]-x,ep_dest[1]-y))
    if(ret_tar):
        return targets
    flag,cap=check_target(choice,targets,move,game_board,piece)
    if(flag and cap is None and ep_dest is not None and (a,b)==ep_dest):
        cap=game_board[y][a] #en passant captures the pawn beside us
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
    if(recursion and not flag1 and choice in ((2,0),(-2,0)) and _can_castle(piece,choice[0],game_board)):
        return True,None #castling (the rook is moved by make_move)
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
            ptype=piece["rep"][0]
            col=piece["rep"][1]
            x,y=piece["pos"]
            a,b=move
            rights=_rights() #derive from the board BEFORE anything moves
            is_ep=(ptype=="P" and a!=x and game_board[b][a]==0)
            is_castle=(ptype=="K" and abs(a-x)==2)
            if(ptype=="P"):
                if((col=="W" and b==7)or(col=="B" and b==0)):
                    choice_piece="Q" #NOTE: We get this from frontend currently just a placeholder
                    if(not make_promotion(piece,choice_piece)):
                        return False,None
            if(is_ep):
                game_board[y][a]=0 #remove the captured pawn from its real square
            game_board[y][x]=0
            piece["pos"]=move
            game_board[b][a]=piece
            if(cap!=None):
                cap["pos"]=(-1,-1) 
            if(is_castle): #bring the rook over the king
                rx,rto=(7,5) if a>x else (0,3)
                rook=game_board[y][rx]
                game_board[y][rx]=0
                rook["pos"]=(rto,y)
                game_board[y][rto]=rook
            #-------- castling rights: only a king move, or a rook leaving / being captured on its HOME corner, matters
            home={"W":0,"B":7}
            enemy="B" if col=="W" else "W"
            if(ptype=="K"):
                rights[col+"K"]=False
                rights[col+"Q"]=False
            elif(ptype=="R" and y==home[col]):
                if(x==7):
                    rights[col+"K"]=False
                elif(x==0):
                    rights[col+"Q"]=False
            if(cap is not None and not is_ep and b==home[enemy]):
                if(a==7):
                    rights[enemy+"K"]=False
                elif(a==0):
                    rights[enemy+"Q"]=False
            #-------- en passant: only available right after a double pawn push
            chess_ingame.EP_TARGET=(x,(y+b)//2) if(ptype=="P" and abs(b-y)==2) else None
            chess_ingame.Turn=abs(1-chess_ingame.Turn)
            return True,cap
        else:
            return False,None 
    else:
        return False,None
