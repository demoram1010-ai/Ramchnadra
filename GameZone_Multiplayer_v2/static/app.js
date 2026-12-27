const socket=io();let room=null,online=false,game="tictactoe",roomData=null,aiMode=false;
const $=id=>document.getElementById(id);
socket.on("connect",()=>{});
socket.on("error_message",m=>$("msg").textContent=m);
socket.on("room_update",r=>{roomData=r;room=r.code;$("code").textContent=r.code;$("players").innerHTML="<b>Players</b><br>"+r.players.map(p=>p.name).join(" · ");if(r.started){$("lobby").classList.add("hidden");$("play").classList.remove("hidden");render(r);}else{$("lobby").classList.remove("hidden");$("play").classList.add("hidden");}});
function player(){return $("name").value.trim()||"Player"}
function createRoom(){game=$("game").value;online=true;socket.emit("create_room",{game,name:player()});$("home").classList.add("hidden")}
function joinRoom(){online=true;game=$("game").value;socket.emit("join_room",{code:$("roomCode").value,name:player()});$("home").classList.add("hidden")}
function startGame(){socket.emit("start_game",{code:room})}
function playAI(){game=$("game").value;aiMode=true;online=false;room="LOCAL";roomData={game,players:[{name:player()},{name:"Computer"}],state:null,started:true};roomData.state=freshLocal(game);$("home").classList.add("hidden");$("play").classList.remove("hidden");render(roomData)}
function freshLocal(g){if(g==="tictactoe")return{board:Array(9).fill(""),turn:"X",winner:""};if(g==="connect4")return{board:Array.from({length:6},()=>Array(7).fill("")),turn:"R",winner:""};if(g==="rps")return{choices:{},round:1,scores:{}};if(g==="number")return{target:Math.ceil(Math.random()*50),guesses:{},round:1,winner:""};if(g==="dice")return{rolls:{},round:1,winner:""};return{question:"Which language runs in a web browser?",options:["Python","JavaScript","C","SQL"],answer:1,answers:{},scores:{}}}
function action(data){if(online)socket.emit("game_action",{code:room,...data});else localAction(data)}
function localAction(d){let s=roomData.state;if(game==="tictactoe"){if(s.board[d.index]||s.winner)return;s.board[d.index]="X";s.winner=tttWin(s.board);if(!s.winner&&s.board.includes("")){let opts=s.board.map((v,i)=>v?null:i).filter(x=>x!==null);s.board[opts[Math.floor(Math.random()*opts.length)]]="O";s.winner=tttWin(s.board)}}
else if(game==="connect4"){drop(d.col,"R");if(!s.winner)drop(Math.floor(Math.random()*7),"Y")}
else if(game==="rps"){let c=d.choice,bot=["rock","paper","scissors"][Math.floor(Math.random()*3)];s.last_result=`You: ${c} · Computer: ${bot} · ${c===bot?"Draw":wins(c,bot)?"You win":"Computer wins"}`}
else if(game==="number"){let n=d.guess;s.last_hint=n===s.target?"Correct! You win":n<s.target?"Higher number try karein":"Lower number try karein";if(n===s.target)s.winner=player()}
else if(game==="dice"){s.rolls={you:Math.ceil(Math.random()*6),computer:Math.ceil(Math.random()*6)};s.winner=s.rolls.you===s.rolls.computer?"Draw":s.rolls.you>s.rolls.computer?"You win":"Computer wins"}
else if(game==="quiz"){s.last_result=d.answer===s.answer?"Correct!":"Wrong answer. Correct: JavaScript"}
render(roomData);function drop(c,p){for(let r=5;r>=0;r--)if(!s.board[r][c]){s.board[r][c]=p;break}}
}
function tttWin(b){for(let [a,c,d] of [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]])if(b[a]&&b[a]===b[c]&&b[a]===b[d])return b[a]+" wins";return b.every(Boolean)?"Draw":""}
function wins(a,b){return(a==="rock"&&b==="scissors")||(a==="paper"&&b==="rock")||(a==="scissors"&&b==="paper")}
function render(r){let s=r.state;game=r.game;$("gameTitle").textContent=({tictactoe:"Tic Tac Toe",connect4:"Connect Four",rps:"Rock Paper Scissors",number:"Number Hunt",dice:"Dice Duel",quiz:"Quiz Battle"})[game];let b=$("board");b.innerHTML="";
if(game==="tictactoe"){let g=document.createElement("div");g.className="grid";s.board.forEach((v,i)=>{let x=document.createElement("button");x.className="cell";x.textContent=v;x.onclick=()=>action({index:i});g.append(x)});b.append(g);$("status").textContent=s.winner||("Turn: "+s.turn)}
if(game==="connect4"){let g=document.createElement("div");g.className="c4";s.board.forEach((row,ri)=>row.forEach((v,ci)=>{let x=document.createElement("div");x.className="hole "+v;x.onclick=()=>action({col:ci});g.append(x)}));b.append(g);$("status").textContent=s.winner||("Turn: "+s.turn)}
if(game==="rps"){let g=document.createElement("div");g.className="choices";["rock","paper","scissors"].forEach(c=>{let x=document.createElement("button");x.textContent=({rock:"🪨 Rock",paper:"📄 Paper",scissors:"✂️ Scissors"})[c];x.onclick=()=>action({choice:c});g.append(x)});b.append(g);$("status").textContent=s.last_result||"Choose your move"}
if(game==="number"){let x=document.createElement("input");x.type="number";x.min=1;x.max=50;x.placeholder="1 se 50 tak number";let btn=document.createElement("button");btn.textContent="Guess";btn.onclick=()=>action({guess:Number(x.value)});b.append(x,btn);$("status").textContent=s.winner||s.last_hint||"Number guess karein"}
if(game==="dice"){let btn=document.createElement("button");btn.textContent="🎲 Roll dice";btn.onclick=()=>action({});b.append(btn);$("status").textContent=s.winner||JSON.stringify(s.rolls)}
if(game==="quiz"){let h=document.createElement("h3");h.textContent=s.question;b.append(h);s.options.forEach((o,i)=>{let btn=document.createElement("button");btn.textContent=o;btn.onclick=()=>action({answer:i});b.append(btn)});$("status").textContent=s.last_result||"Choose answer"}
}
