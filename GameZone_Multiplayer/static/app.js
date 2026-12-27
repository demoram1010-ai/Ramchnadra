const socket=io();
const $=id=>document.getElementById(id);
const icons={ludo:"🎲",chess:"♟️",tictactoe:"⭕",rps:"✊",connect4:"🔴",number:"🔢",quiz:"🧠",dice:"🎲",higher:"🃏",scramble:"🔤",emoji:"😀",reaction:"⚡",math:"➗",typing:"⌨️",memory:"🧩",snake:"🐍",coin:"🪙",odd_even:"🔢",hangman:"📝",color:"🎨",true_false:"✅",quick_tap:"👆"};
document.querySelectorAll(".game-card").forEach(card=>{const id=card.dataset.game;$("ico-"+id).textContent=icons[id]||"🎮";card.onclick=()=>{ $("gameSelect").value=id;document.querySelectorAll(".game-card").forEach(x=>x.classList.remove("selected"));card.classList.add("selected");$("createName").focus();};});
let room=null, me=null, amHost=false, latest=null;
function show(id){["home","lobby","game"].forEach(x=>$(x).classList.toggle("hidden",x!==id));}
function toast(t){$("toast").textContent=t;$("toast").classList.add("show");setTimeout(()=>$("toast").classList.remove("show"),2600);}
$("createBtn").onclick=()=>socket.emit("create_room",{name:$("createName").value||"Player 1",game:$("gameSelect").value});
$("joinBtn").onclick=()=>socket.emit("join_room",{name:$("joinName").value||"Player",code:$("roomCode").value});
$("roomCode").addEventListener("input",e=>e.target.value=e.target.value.toUpperCase().replace(/[^A-Z0-9]/g,""));
socket.on("room_created",r=>{room=r.code;me=socket.id;amHost=true;updateRoom(r);show("lobby");});
socket.on("joined_room",r=>{room=r.code;me=socket.id;amHost=false;updateRoom(r);show("lobby");});
socket.on("room_update",r=>{if(!room||r.code!==room)return;updateRoom(r);if(r.status==="playing"){show("game");renderGame(r);}});
socket.on("error_msg",toast);
function updateRoom(r){latest=r;$("shownCode").textContent=r.code;$("liveCode").textContent=r.code;$("playerCount").textContent=r.players.length+"/4";$("players").innerHTML=r.players.map(p=>`<div class="player">👤 ${esc(p.name)} ${p.host?'<span class="host">HOST</span>':""}</div>`).join("");$("hostNote").textContent=r.players.length<2?"Waiting for at least one more player…":(r.players.length+" players connected. Ready to play!");$("startBtn").style.display=amHost?"block":"none";$("startBtn").disabled=r.players.length<2;$("startBtn").textContent="Start "+r.game.replace("_"," ") ;}
$("startBtn").onclick=()=>socket.emit("start_game");
$("copyBtn").onclick=()=>navigator.clipboard.writeText(room).then(()=>toast("Room code copied!")).catch(()=>toast("Your room code is "+room));
$("leaveBtn").onclick=leave;
$("backLobby").onclick=()=>show("lobby");
function leave(){socket.emit("leave_room");room=null;show("home");}
function esc(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function action(data){socket.emit("game_action",data);}
function renderGame(r){
 const names=r.players.map(p=>p.name),idx=r.players.findIndex(p=>p.id===socket.id),s=r.state,g=r.game;
 $("gameTitle").textContent=g.replace("_"," ").toUpperCase();
 $("turnInfo").textContent=names.join(" vs ");
 let html="";
 if(g==="tictactoe"){
  html='<div class="board ttt">'+s.board.map((v,i)=>`<button class="cell" data-cell="${i}">${v}</button>`).join("")+'</div>';
  $("gameArea").innerHTML=html;
  document.querySelectorAll("[data-cell]").forEach(b=>b.onclick=()=>action({cell:+b.dataset.cell}));
  $("gameMessage").textContent=s.winner?(s.winner==="draw"?"Draw!":s.winner+" wins!"):(idx===s.turn?"Your turn":"Waiting for opponent…");
 } else if(g==="connect4"){
  html='<div class="board c4">'+s.board.flatMap((row,ri)=>row.map((v,ci)=>`<button class="cell" data-col="${ci}" style="background:${v===1?'#ff657d':v===2?'#ffd45e':'#101a2c'}"></button>`)).join("")+'</div>';
  $("gameArea").innerHTML=html;document.querySelectorAll("[data-col]").forEach(b=>b.onclick=()=>action({col:+b.dataset.col}));
  $("gameMessage").textContent=s.winner?(s.winner===-1?"Draw!":names[s.winner-1]+" wins!"):(idx===s.turn?"Your turn":"Opponent's turn");
 } else if(g==="rps"){
  $("gameArea").innerHTML='<h2 style="text-align:center">Choose your move</h2><div class="actions">'+["rock","paper","scissors"].map(x=>`<button data-choice="${x}">${{rock:"✊ Rock",paper:"✋ Paper",scissors:"✌️ Scissors"}[x]}</button>`).join("")+'</div><p style="text-align:center">'+(s.result||"Waiting for both choices…")+'</p>';
  document.querySelectorAll("[data-choice]").forEach(b=>b.onclick=()=>action({choice:b.dataset.choice}));
  $("gameMessage").textContent="Score: "+r.players.map(p=>p.name+" "+p.score).join(" · ");
 } else if(g==="number"){
  $("gameArea").innerHTML='<h2 style="text-align:center">Find the secret number</h2><p style="text-align:center">Pick a number between 1 and 30.</p><div class="actions"><input id="guess" type="number" min="1" max="30" placeholder="1–30" style="max-width:140px"><button class="accent" id="guessBtn">Guess</button></div>';
  $("guessBtn").onclick=()=>action({guess:$("guess").value});
  $("gameMessage").textContent=s.message;
 } else if(g==="quiz"){
  $("gameArea").innerHTML='<h2>'+esc(s.question.q)+'</h2><div class="answer-grid">'+s.question.a.map((a,i)=>`<button data-answer="${i}">${esc(a)}</button>`).join("")+'</div><p>'+esc(s.result||"")+'</p>';
  document.querySelectorAll("[data-answer]").forEach(b=>b.onclick=()=>action({answer:+b.dataset.answer}));
  $("gameMessage").textContent=s.answered.includes(String(idx))?"Answer submitted. Waiting for others…":"Choose your answer!";
 } else if(g==="dice"){
  $("gameArea").innerHTML='<div class="big-emoji">🎲</div><div class="actions"><button class="accent" id="rollBtn">Roll dice</button></div><p style="text-align:center">'+esc(s.result||"Roll once per round.")+'</p>';
  $("rollBtn").onclick=()=>action({action:"roll"});
  $("gameMessage").textContent="Round "+s.round+" · "+r.players.map(p=>p.name+": "+p.score).join(" · ");
 } else {
  const prompts={ludo:"Ludo board and token rules are planned for the next game-engine update.",chess:"Chess legal-move engine is planned for the next game-engine update.",higher:"Type HIGHER or LOWER to make your prediction.",scramble:"Unscramble the word shown below.",emoji:"Decode the emoji puzzle.",reaction:"Enter READY when you are ready for the reaction challenge.",math:"Solve a quick math challenge.",typing:"Type the displayed word as fast as you can.",memory:"Remember the sequence and enter it.",snake:"Snake & Ladder board is planned for the next game-engine update.",coin:"Call HEADS or TAILS.",odd_even:"Choose ODD or EVEN.",hangman:"Guess a letter or the hidden word.",color:"Name any color shown by the host.",true_false:"Answer TRUE or FALSE.",quick_tap:"Type TAP to score a point."};
  $("gameArea").innerHTML=`<div class="big-emoji">${icons[g]||"🎮"}</div><h2 style="text-align:center">${esc(prompts[g]||"Quick challenge")}</h2><div class="actions"><input id="quickAnswer" placeholder="Your answer" style="max-width:260px"><button id="submitAnswer" class="accent">Submit</button></div><p style="text-align:center">Score: ${r.players.map(p=>esc(p.name)+" "+p.score).join(" · ")}</p>`;
  $("submitAnswer").onclick=()=>action({answer:$("quickAnswer").value});
  $("gameMessage").textContent=s.message||"Submit an answer to earn a point.";
 }
}
socket.on("connect",()=>{});
window.addEventListener("beforeunload",()=>{if(room)socket.emit("leave_room");});
