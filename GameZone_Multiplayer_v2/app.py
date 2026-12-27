import os, random, string, threading
from flask import Flask, render_template, jsonify
from flask_socketio import SocketIO, join_room, emit
import chess

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "gamezone-change-this")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")
rooms = {}
sid_index = {}
lock = threading.RLock()

GAMES = {
    "chess": ("Chess", 2), "ludo": ("Ludo", 4), "tictactoe": ("Tic Tac Toe", 2),
    "connect4": ("Connect Four", 2), "snl": ("Snake & Ladder", 4)
}

def code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

def fresh_state(game):
    if game == "chess":
        return {"fen": chess.STARTING_FEN, "moves": [], "turn": 0, "status": "Playing"}
    if game == "tictactoe":
        return {"board": [""]*9, "turn": 0, "status": "Playing", "winner": None}
    if game == "connect4":
        return {"board": [[0]*7 for _ in range(6)], "turn": 0, "status": "Playing", "winner": None}
    if game == "ludo":
        return {"tokens": [[-1]*4 for _ in range(4)], "turn": 0, "status": "Playing",
                "dice": None, "rolled": False, "winner": None}
    if game == "snl":
        return {"positions": [0]*4, "turn": 0, "status": "Playing", "dice": None, "winner": None}

@app.route("/")
def index():
    return render_template("index.html", games=GAMES)

@app.route("/health")
def health():
    return jsonify(ok=True, rooms=len(rooms))

def public_room(r):
    return {"code": r["code"], "game": r["game"], "game_name": GAMES[r["game"]][0],
            "players": [{"name": p["name"], "index": p["index"], "is_ai": p.get("is_ai", False), "is_host": p["sid"] == r["host"]} for p in r["players"]],
            "started": r["started"], "state": r["state"]}

def push(r):
    socketio.emit("room_update", public_room(r), to=r["code"])

def error(msg):
    emit("notice", {"message": msg})

@socketio.on("create_room")
def create_room(data):
    game = data.get("game")
    name = (data.get("name") or "Player 1")[:18]
    if game not in GAMES:
        return error("Game select karo.")
    with lock:
        room_code = code()
        while room_code in rooms: room_code = code()
        r = {"code": room_code, "game": game, "players": [], "host": request_sid(),
             "started": False, "state": fresh_state(game)}
        r["players"].append({"sid": request_sid(), "name": name, "index": 0, "is_ai": False})
        rooms[room_code] = r
        sid_index[request_sid()] = room_code
        join_room(room_code)
        emit("created", {"code": room_code, "room": public_room(r)})
        push(r)

def request_sid():
    from flask import request
    return request.sid

@socketio.on("join_room")
def join_game(data):
    room_code = (data.get("code") or "").strip().upper()
    name = (data.get("name") or "Player")[:18]
    with lock:
        r = rooms.get(room_code)
        if not r: return error("Room code nahi mila.")
        if r["started"]: return error("Game shuru ho chuka hai.")
        if len(r["players"]) >= GAMES[r["game"]][1]: return error("Room full hai.")
        if any(p["sid"] == request_sid() for p in r["players"]): return error("Aap pehle se room me ho.")
        idx = len(r["players"])
        r["players"].append({"sid": request_sid(), "name": name, "index": idx, "is_ai": False})
        sid_index[request_sid()] = room_code
        join_room(room_code)
        emit("joined", {"code": room_code, "index": idx})
        push(r)

@socketio.on("start_game")
def start_game():
    with lock:
        room_code = sid_index.get(request_sid())
        r = rooms.get(room_code)
        if not r: return error("Room nahi mila.")
        if r["host"] != request_sid(): return error("Sirf host game start kar sakta hai.")
        if len(r["players"]) < 2: return error("Start karne ke liye kam se kam 2 players chahiye.")
        r["started"] = True
        push(r)

@socketio.on("create_ai_game")
def create_ai_game(data):
    game = data.get("game")
    name = (data.get("name") or "You")[:18]
    if game not in GAMES: return error("Game select karo.")
    with lock:
        room_code = code()
        while room_code in rooms: room_code = code()
        r = {"code": room_code, "game": game, "players": [
            {"sid": request_sid(), "name": name, "index": 0, "is_ai": False},
            {"sid": "AI-" + room_code, "name": "GameZone AI", "index": 1, "is_ai": True}],
            "host": request_sid(), "started": True, "state": fresh_state(game)}
        rooms[room_code] = r
        sid_index[request_sid()] = room_code
        join_room(room_code)
        emit("created", {"code": room_code, "room": public_room(r)})
        push(r)

def current_player(r):
    return r["players"][r["state"]["turn"]]["index"]

def finish(r, winner):
    r["state"]["winner"] = winner
    r["state"]["status"] = "Finished"

def ttt_winner(b):
    lines = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
    for a,b1,c in lines:
        if b[a] and b[a] == b[b1] == b[c]: return b[a]
    return None

def apply_action(r, p, a):
    s, game = r["state"], r["game"]
    if not r["started"]: return "Host ko pehle game start karna hoga."
    if s["status"] != "Playing": return "Game khatam ho chuka hai."
    if p["index"] != s["turn"]: return "Abhi dusre player ki baari hai."
    if game == "chess":
        try:
            board = chess.Board(s["fen"])
            move = chess.Move.from_uci(a.get("move", ""))
            if move not in board.legal_moves: return "Ye legal chess move nahi hai."
            board.push(move)
            s["fen"] = board.fen()
            s["moves"].append(move.uci())
            if board.is_checkmate(): finish(r, 1-p["index"])
            elif board.is_stalemate() or board.is_insufficient_material() or board.can_claim_draw():
                s["status"] = "Draw"
            else: s["turn"] = 1-p["index"]
        except Exception: return "Chess move samajh nahi aaya."
    elif game == "tictactoe":
        i = a.get("cell")
        if not isinstance(i, int) or i not in range(9) or s["board"][i]: return "Is jagah move nahi ho sakta."
        s["board"][i] = "X" if p["index"] == 0 else "O"
        w = ttt_winner(s["board"])
        if w: finish(r, p["index"])
        elif all(s["board"]): s["status"] = "Draw"
        else: s["turn"] = 1-p["index"]
    elif game == "connect4":
        col = a.get("col")
        if not isinstance(col, int) or col not in range(7): return "Column galat hai."
        row = next((rr for rr in range(5,-1,-1) if s["board"][rr][col] == 0), None)
        if row is None: return "Ye column full hai."
        mark = p["index"]+1
        s["board"][row][col] = mark
        b = s["board"]
        won = False
        for dr,dc in [(0,1),(1,0),(1,1),(1,-1)]:
            n=1
            for sign in (-1,1):
                rr,cc=row+dr*sign,col+dc*sign
                while 0<=rr<6 and 0<=cc<7 and b[rr][cc]==mark:
                    n+=1; rr+=dr*sign; cc+=dc*sign
            if n>=4: won=True
        if won: finish(r,p["index"])
        elif all(b[0][c] for c in range(7)): s["status"]="Draw"
        else: s["turn"]=1-p["index"]
    elif game == "ludo":
        if a.get("type") == "roll":
            if s["rolled"]: return "Pehle dice ka token move karo."
            s["dice"] = random.randint(1,6); s["rolled"] = True
        elif a.get("type") == "move":
            if not s["rolled"]: return "Pehle dice roll karo."
            t = a.get("token")
            if not isinstance(t,int) or t not in range(4): return "Token select karo."
            pos=s["tokens"][p["index"]][t]; dice=s["dice"]
            if pos == -1 and dice != 6: return "Ghar se token nikalne ke liye 6 chahiye."
            new = 0 if pos == -1 else pos+dice
            if new > 57: return "Is token ko finish karne ke liye exact dice chahiye."
            s["tokens"][p["index"]][t] = new
            s["rolled"]=False
            if all(x==57 for x in s["tokens"][p["index"]]): finish(r,p["index"])
            elif dice != 6: s["turn"]=(p["index"]+1)%len(r["players"])
            s["dice"] = None
        else: return "Ludo action galat hai."
    elif game == "snl":
        dice=random.randint(1,6); s["dice"]=dice
        pos=s["positions"][p["index"]]
        target=pos+dice
        if target<=100:
            jumps={4:14,9:31,17:7,20:38,28:84,40:59,51:67,54:34,62:19,63:81,64:60,71:91,87:24,93:73,95:75,99:78}
            s["positions"][p["index"]]=jumps.get(target,target)
        if s["positions"][p["index"]]==100: finish(r,p["index"])
        else: s["turn"]=(p["index"]+1)%len(r["players"])
    return None

def ai_action(r):
    s,g=r["state"],r["game"]
    if s["status"]!="Playing" or s["turn"]>=len(r["players"]) or not r["players"][s["turn"]].get("is_ai"): return
    p=r["players"][s["turn"]]
    if g=="chess":
        b=chess.Board(s["fen"]); moves=list(b.legal_moves)
        if moves:
            # Prefer captures/checks, otherwise choose a legal move.
            random.shuffle(moves)
            move=next((m for m in moves if b.is_capture(m)), moves[0])
            apply_action(r,p,{"move":move.uci()})
    elif g=="tictactoe":
        empty=[i for i,x in enumerate(s["board"]) if not x]
        # Win if possible, otherwise block, otherwise random.
        mark="O"; choice=None
        for m in ("O","X"):
            for i in empty:
                test=s["board"][:]; test[i]=m
                if ttt_winner(test)==m: choice=i; break
            if choice is not None: break
        apply_action(r,p,{"cell":choice if choice is not None else random.choice(empty)})
    elif g=="connect4":
        cols=[c for c in range(7) if s["board"][0][c]==0]
        if cols: apply_action(r,p,{"col":random.choice(cols)})
    elif g=="ludo":
        if not s["rolled"]:
            apply_action(r,p,{"type":"roll"})
        if s["state"] if False else False: pass
        if s["rolled"]:
            candidates=[i for i,x in enumerate(s["tokens"][p["index"]]) if x!=-1 or s["dice"]==6]
            valid=[i for i in candidates if (0 if s["tokens"][p["index"]][i]==-1 else s["tokens"][p["index"]][i]+s["dice"])<=57]
            if valid: apply_action(r,p,{"type":"move","token":random.choice(valid)})
            else:
                s["rolled"]=False; d=s["dice"]; s["dice"]=None
                if d!=6: s["turn"]=(p["index"]+1)%len(r["players"])
    elif g=="snl":
        apply_action(r,p,{})
    push(r)

@socketio.on("game_action")
def game_action(data):
    with lock:
        room_code=sid_index.get(request_sid()); r=rooms.get(room_code)
        if not r: return error("Room disconnect ho gaya. Naya room banayein.")
        p=next((x for x in r["players"] if x["sid"]==request_sid()),None)
        if not p: return error("Player room me nahi hai.")
        msg=apply_action(r,p,data or {})
        if msg: return error(msg)
        push(r)
        if len(r["players"])>1 and r["players"][r["state"]["turn"]].get("is_ai"):
            socketio.sleep(0.35)
            ai_action(r)

@socketio.on("disconnect")
def on_disconnect():
    with lock:
        room_code=sid_index.pop(request_sid(),None)
        r=rooms.get(room_code)
        if not r: return
        gone=next((p for p in r["players"] if p["sid"]==request_sid()),None)
        if not gone: return
        if r["started"]:
            # End safely rather than allowing a disconnected player's turn to freeze the room.
            remaining=[p for p in r["players"] if p["sid"]!=request_sid()]
            if remaining:
                finish(r, remaining[0]["index"])
                r["state"]["status"]="Opponent disconnected — game ended"
            else:
                rooms.pop(room_code,None); return
        else:
            r["players"]=[p for p in r["players"] if p["sid"]!=request_sid()]
            for i,p in enumerate(r["players"]): p["index"]=i
            if not r["players"]:
                rooms.pop(room_code,None); return
        if r["host"]==request_sid(): r["host"]=r["players"][0]["sid"]
        push(r)
