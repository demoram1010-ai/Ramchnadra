import os, random, string
from flask import Flask, render_template, request
from flask_socketio import SocketIO, join_room, leave_room, emit

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

rooms = {}
GAMES = {"tictactoe", "connect4", "rps", "number", "dice", "quiz"}

def code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

def fresh_state(game):
    if game == "tictactoe":
        return {"board": [""] * 9, "turn": "X", "winner": ""}
    if game == "connect4":
        return {"board": [[""] * 7 for _ in range(6)], "turn": "R", "winner": ""}
    if game == "rps":
        return {"choices": {}, "round": 1, "scores": {}}
    if game == "number":
        return {"target": random.randint(1, 50), "guesses": {}, "round": 1, "winner": ""}
    if game == "dice":
        return {"rolls": {}, "round": 1, "winner": ""}
    return {"question": "Which language runs in a web browser?", "options": ["Python", "JavaScript", "C", "SQL"], "answer": 1, "answers": {}, "scores": {}}

def public_room(r):
    return {"code": r["code"], "game": r["game"], "host": r["host"],
            "players": [{"id": p["id"], "name": p["name"]} for p in r["players"].values()],
            "started": r["started"], "state": r["state"]}

@app.route("/")
def index():
    return render_template("index.html")

@socketio.on("create_room")
def create_room(data):
    game = data.get("game", "tictactoe")
    if game not in GAMES:
        emit("error_message", "This game is not available yet.")
        return
    room = code()
    while room in rooms: room = code()
    player = {"id": request.sid, "name": (data.get("name") or "Player")[:20]}
    rooms[room] = {"code": room, "game": game, "host": request.sid,
                   "players": {request.sid: player}, "started": False, "state": fresh_state(game)}
    join_room(room)
    emit("room_update", public_room(rooms[room]), room=room)

@socketio.on("join_room")
def join_game(data):
    room = (data.get("code") or "").upper().strip()
    r = rooms.get(room)
    if not r:
        emit("error_message", "Room code nahi mila.")
        return
    if request.sid not in r["players"] and len(r["players"]) >= 4:
        emit("error_message", "Room full hai (maximum 4 players).")
        return
    r["players"][request.sid] = {"id": request.sid, "name": (data.get("name") or "Player")[:20]}
    join_room(room)
    emit("room_update", public_room(r), room=room)

@socketio.on("start_game")
def start_game(data):
    r = rooms.get(data.get("code"))
    if not r or r["host"] != request.sid:
        emit("error_message", "Sirf host game start kar sakta hai.")
        return
    if len(r["players"]) < 2:
        emit("error_message", "Online game ke liye kam se kam 2 players chahiye.")
        return
    r["started"] = True
    r["state"] = fresh_state(r["game"])
    emit("room_update", public_room(r), room=r["code"])

def winner_ttt(b):
    lines = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
    for a,c,d in lines:
        if b[a] and b[a] == b[c] == b[d]: return b[a]
    return "Draw" if all(b) else ""

def c4_winner(b):
    for row in range(6):
        for col in range(7):
            p=b[row][col]
            if not p: continue
            for dr,dc in [(0,1),(1,0),(1,1),(1,-1)]:
                cells=[]
                for n in range(4):
                    rr,cc=row+dr*n,col+dc*n
                    if 0<=rr<6 and 0<=cc<7: cells.append(b[rr][cc])
                if len(cells)==4 and all(x==p for x in cells): return p
    return "Draw" if all(b[0]) else ""

@socketio.on("game_action")
def game_action(data):
    r=rooms.get(data.get("code"))
    if not r or not r["started"] or request.sid not in r["players"]: return
    s=r["state"]; game=r["game"]; pid=request.sid
    if game=="tictactoe":
        i=data.get("index")
        if isinstance(i,int) and 0<=i<9 and not s["board"][i] and not s["winner"]:
            mark="X" if list(r["players"]).index(pid)%2==0 else "O"
            if mark==s["turn"]:
                s["board"][i]=mark; s["winner"]=winner_ttt(s["board"])
                s["turn"]="O" if mark=="X" else "X"
    elif game=="connect4":
        col=data.get("col")
        if isinstance(col,int) and 0<=col<7 and not s["winner"]:
            mark="R" if list(r["players"]).index(pid)%2==0 else "Y"
            if mark==s["turn"]:
                for row in range(5,-1,-1):
                    if not s["board"][row][col]:
                        s["board"][row][col]=mark; s["winner"]=c4_winner(s["board"])
                        s["turn"]="Y" if mark=="R" else "R"; break
    elif game=="rps":
        choice=data.get("choice")
        if choice in ["rock","paper","scissors"]:
            s["choices"][pid]=choice
            if len(s["choices"])>=2:
                ids=list(s["choices"]); a,b=[s["choices"][x] for x in ids[:2]]
                outcome="Draw" if a==b else ("Win" if (a,b) in [("rock","scissors"),("paper","rock"),("scissors","paper")] else "Lose")
                s["last_result"]={ids[0]:outcome, ids[1]:"Draw" if outcome=="Draw" else ("Lose" if outcome=="Win" else "Win")}
                s["round"]+=1; s["choices"]={}
    elif game=="number":
        guess=data.get("guess")
        if isinstance(guess,int) and 1<=guess<=50 and not s["winner"]:
            if guess==s["target"]: s["winner"]=r["players"][pid]["name"]
            else: s["last_hint"]="Higher" if guess<s["target"] else "Lower"
            s["guesses"][pid]=guess
    elif game=="dice":
        if pid not in s["rolls"]:
            s["rolls"][pid]=random.randint(1,6)
            if len(s["rolls"])==len(r["players"]):
                best=max(s["rolls"].values())
                s["winner"]=[r["players"][x]["name"] for x,v in s["rolls"].items() if v==best]
    elif game=="quiz":
        ans=data.get("answer")
        if isinstance(ans,int) and 0<=ans<4 and pid not in s["answers"]:
            s["answers"][pid]=ans
            if ans==s["answer"]: s["scores"][pid]=s["scores"].get(pid,0)+1
    emit("room_update", public_room(r), room=r["code"])

@socketio.on("disconnect")
def disconnect():
    for code_,r in list(rooms.items()):
        if request.sid in r["players"]:
            del r["players"][request.sid]
            if r["host"]==request.sid and r["players"]: r["host"]=next(iter(r["players"]))
            if not r["players"]: del rooms[code_]
            else: emit("room_update", public_room(r), room=code_)

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
