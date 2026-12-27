import os, random, string, time
from collections import defaultdict
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, join_room, leave_room

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

rooms = {}
SID_ROOM = {}
SID_PLAYER = {}

GAMES = {
    "ludo": "Ludo", "chess": "Chess", "tictactoe": "Tic Tac Toe",
    "rps": "Rock Paper Scissors", "connect4": "Connect Four",
    "number": "Number Hunt", "quiz": "Quiz Battle", "dice": "Dice Duel",
    "higher": "Higher or Lower", "scramble": "Word Scramble",
    "emoji": "Emoji Decode", "reaction": "Reaction Race",
    "math": "Math Sprint", "typing": "Typing Race",
    "memory": "Memory Match", "snake": "Snake & Ladder",
    "coin": "Coin Toss", "odd_even": "Odd or Even",
    "hangman": "Hangman", "color": "Color Challenge",
    "true_false": "True or False", "quick_tap": "Quick Tap"
}

WORDS = ["PYTHON", "GAMING", "PLANET", "ROCKET", "PUZZLE", "GUITAR", "JUNGLE", "CASTLE"]
QUIZ = [
    {"q":"Which planet is known as the Red Planet?","a":["Earth","Mars","Venus","Jupiter"],"correct":1},
    {"q":"How many sides does a hexagon have?","a":["5","6","7","8"],"correct":1},
    {"q":"Which language runs in a web browser?","a":["Python","Java","JavaScript","C"],"correct":2},
    {"q":"What is the capital of Japan?","a":["Seoul","Tokyo","Beijing","Bangkok"],"correct":1},
    {"q":"How many colors are in a rainbow (traditional count)?","a":["5","6","7","8"],"correct":2}
]

def new_code():
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = ''.join(random.choices(alphabet, k=6))
        if code not in rooms: return code

def public_room(code):
    r = rooms[code]
    return {
        "code": code, "game": r["game"], "status": r["status"],
        "players": [{"id": p["id"], "name": p["name"], "host": p["host"], "score": p.get("score",0)} for p in r["players"].values()],
        "state": r.get("state", {})
    }

def broadcast(code):
    if code in rooms:
        socketio.emit("room_update", public_room(code), to=code)

def init_game(game):
    if game == "number":
        return {"target": random.randint(1,30), "guesses": [], "turn": 0, "message":"Guess a number from 1 to 30."}
    if game == "quiz":
        q = random.choice(QUIZ)
        return {"question":q, "answered":[], "message":"Choose the correct answer."}
    if game == "scramble":
        word = random.choice(WORDS)
        return {"word":word, "scrambled":"".join(random.sample(list(word),len(word))), "solved":False}
    if game == "higher":
        return {"number": random.randint(1,13), "message":"Will the next card be higher or lower?"}
    if game == "connect4":
        return {"board":[[0]*7 for _ in range(6)], "turn":0, "winner":0}
    if game == "tictactoe":
        return {"board":[""]*9, "turn":0, "winner":""}
    if game == "rps":
        return {"choices":{}, "round":1, "message":"Both players choose rock, paper or scissors."}
    if game == "dice":
        return {"rolls":{}, "round":1, "message":"Roll the dice!"}
    return {"round":1, "answers":{}, "message":"Take turns and collect points. First to 5 wins!"}

@app.route("/")
def home():
    return render_template("index.html", games=GAMES)

@socketio.on("create_room")
def create_room(data):
    name = (data.get("name") or "Player 1").strip()[:18]
    game = data.get("game")
    if game not in GAMES:
        emit("error_msg", "Please select a valid game."); return
    code = new_code()
    pid = request.sid
    rooms[code] = {"game":game, "status":"waiting", "host":pid,
                   "players":{pid:{"id":pid,"name":name,"host":True,"score":0}},
                   "state":init_game(game), "created":time.time()}
    SID_ROOM[pid] = code; SID_PLAYER[pid] = pid
    join_room(code)
    emit("room_created", public_room(code))

@socketio.on("join_room")
def on_join(data):
    code = (data.get("code") or "").strip().upper()
    name = (data.get("name") or "Player").strip()[:18]
    if code not in rooms:
        emit("error_msg", "Room code nahi mila. Please check the code."); return
    r = rooms[code]
    if len(r["players"]) >= 4:
        emit("error_msg", "This room is full (maximum 4 players)."); return
    if request.sid in r["players"]:
        emit("joined_room", public_room(code)); return
    pid = request.sid
    r["players"][pid] = {"id":pid,"name":name,"host":False,"score":0}
    SID_ROOM[pid] = code; SID_PLAYER[pid] = pid
    join_room(code)
    emit("joined_room", public_room(code))
    broadcast(code)

@socketio.on("start_game")
def start_game():
    code = SID_ROOM.get(request.sid)
    if not code or code not in rooms: return
    r = rooms[code]
    if r["host"] != request.sid:
        emit("error_msg", "Sirf host game start kar sakta hai."); return
    if len(r["players"]) < 2:
        emit("error_msg", "Game start karne ke liye kam se kam 2 players chahiye."); return
    r["status"] = "playing"
    r["state"] = init_game(r["game"])
    broadcast(code)

@socketio.on("game_action")
def game_action(data):
    code = SID_ROOM.get(request.sid)
    if not code or code not in rooms: return
    r = rooms[code]
    if r["status"] != "playing": return
    players = list(r["players"].keys())
    if request.sid not in players: return
    idx = players.index(request.sid)
    s = r["state"]
    game = r["game"]
    action = data.get("action")

    if game == "tictactoe":
        cell = data.get("cell")
        if s.get("winner") or idx != s["turn"] or not isinstance(cell,int) or not 0 <= cell < 9 or s["board"][cell]: return
        s["board"][cell] = "X" if idx == 0 else "O"
        wins = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
        s["winner"] = s["board"][wins[0][0]] if any(s["board"][a] and s["board"][a]==s["board"][b]==s["board"][c] for a,b,c in wins) else ("draw" if all(s["board"]) else "")
        s["turn"] = 1-s["turn"]
    elif game == "rps":
        choice = data.get("choice")
        if choice not in ["rock","paper","scissors"] or str(idx) in s["choices"]: return
        s["choices"][str(idx)] = choice
        if len(s["choices"]) == 2:
            a,b = s["choices"].get("0"),s["choices"].get("1")
            winner = 0 if a==b else (0 if (a,b) in [("rock","scissors"),("paper","rock"),("scissors","paper")] else 1)
            if a != b: r["players"][players[winner]]["score"] += 1
            s["result"] = "Draw!" if a==b else r["players"][players[winner]]["name"]+" wins this round!"
    elif game == "connect4":
        col = data.get("col")
        if s["winner"] or idx != s["turn"] or not isinstance(col,int) or not 0<=col<7: return
        row = next((rr for rr in range(5,-1,-1) if s["board"][rr][col]==0),None)
        if row is None: return
        mark=idx+1; s["board"][row][col]=mark
        def four(dr,dc):
            count=1
            for sign in [-1,1]:
                rr,cc=row+dr*sign,col+dc*sign
                while 0<=rr<6 and 0<=cc<7 and s["board"][rr][cc]==mark:
                    count+=1; rr+=dr*sign; cc+=dc*sign
            return count>=4
        if any(four(dr,dc) for dr,dc in [(1,0),(0,1),(1,1),(1,-1)]): s["winner"]=mark
        elif all(s["board"][0]): s["winner"]=-1
        s["turn"]=1-s["turn"]
    elif game == "number":
        if str(idx) in s.get("guesses",[]): return
        try: guess=int(data.get("guess"))
        except: return
        if not 1<=guess<=30: return
        s["guesses"].append(str(idx))
        s["last"]={"player":r["players"][request.sid]["name"],"guess":guess}
        if guess==s["target"]:
            s["winner"]=idx; r["players"][request.sid]["score"]+=1; s["message"]="Correct! "+r["players"][request.sid]["name"]+" found the number."
        else: s["message"]="Too "+("low" if guess<s["target"] else "high")+"! Next player's turn."
    elif game == "quiz":
        if str(idx) in s["answered"]: return
        try: answer=int(data.get("answer"))
        except: return
        if not 0<=answer<4: return
        s["answered"].append(str(idx))
        if answer==s["question"]["correct"]:
            r["players"][request.sid]["score"]+=1
            s["result"]=r["players"][request.sid]["name"]+" got it right!"
        else: s["result"]="Not quite. Correct answer: "+s["question"]["a"][s["question"]["correct"]]
        if len(s["answered"])==len(players):
            s["question"]=random.choice(QUIZ); s["answered"]=[]; s["result"]+=" Next question is ready."
    elif game == "dice":
        if str(idx) in s["rolls"]: return
        roll=random.randint(1,6); s["rolls"][str(idx)]=roll
        if len(s["rolls"])==len(players):
            high=max(s["rolls"].values())
            for k,v in s["rolls"].items():
                if v==high: r["players"][players[int(k)]]["score"]+=1
            s["result"]="Rolls: "+", ".join(r["players"][players[int(k)]]["name"]+": "+str(v) for k,v in s["rolls"].items())
            s["rolls"]={}; s["round"]+=1
    else:
        # Shared quick-challenge mode for the remaining mini-games.
        answer=str(data.get("answer",""))[:100].strip()
        if not answer: return
        r["players"][request.sid]["score"]+=1
        s["last"]={"player":r["players"][request.sid]["name"],"answer":answer}
        s["message"]=r["players"][request.sid]["name"]+" submitted an answer!"
    broadcast(code)

@socketio.on("leave_room")
def on_leave():
    disconnect_player(request.sid)

def disconnect_player(sid):
    code = SID_ROOM.pop(sid, None)
    SID_PLAYER.pop(sid, None)
    if not code or code not in rooms: return
    r=rooms[code]
    r["players"].pop(sid,None)
    leave_room(code, sid=sid)
    if not r["players"]:
        rooms.pop(code,None); return
    if r["host"]==sid:
        new_host=next(iter(r["players"]))
        r["host"]=new_host; r["players"][new_host]["host"]=True
    if len(r["players"])<2 and r["status"]=="playing":
        r["status"]="waiting"
    broadcast(code)

@socketio.on("disconnect")
def on_disconnect():
    disconnect_player(request.sid)

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
