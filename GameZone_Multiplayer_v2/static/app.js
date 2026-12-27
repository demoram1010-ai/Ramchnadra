
const socket=io();let selected="chess",room=null,myIndex=null,roomData=null,chessGame=null,chosen=-1;
const $=id=>document.getElementById(id);
document.querySelectorAll(".game").forEach(b=>b.onclick=()=>{document.querySelectorAll(".game").forEach(x=>x.classList.remove("selected"));b.classList.add("selected");selected=b.dataset.game;});
const name=()=>$("playerName").value.trim()||"Player";
function show(id){["home","lobby","play"].forEach(x=>$(x).classList.toggle("hidden",x!==id));}
function msg(t){$("notice").textContent=t||"";}
$("create").onclick=()=>{msg("");socket.emit("create_room",{game:selected,name:name()});};
$("vsai").onclick=()=>{msg("");socket.emit("create_ai_game",{game:selected,name:name()});};
$("join").onclick=()=>{msg("");socket.emit("join_room",{code:$("roomCode").value,name:name()});};
$("start").onclick=()=>socket.emit("start_game");
$("back").onclick=()=>show("home");
$("leave").onclick=()=>{location.reload();};
$("copy").onclick=()=>navigator.clipboard?.writeText(room).then(()=>msg("Room code copied!"));
socket.on("connect",()=>msg(""));
socket.on("disconnect",()=>msg("Server connection chala gaya. Page refresh karke dobara join karein."));
socket.on("notice",d=>msg(d.message));
socket.on("created",d=>{room=d.code;myIndex=0;});
socket.on("joined",d=>{room=d.code;myIndex=d.index;});
socket.on("room_update",r=>{roomData=r;room=r.code; $("code").textContent=r.code;$("players").innerHTML=r.players.map(p=>`<div class="player">${p.name}${p.is_ai?" (Computer)":""}${p.is_host?" 👑 Host":""}</div>`).join("");if(!r.started){show("lobby");$("start").style.display=r.players[myIndex]?.is_host?"inline-block":"none";$("start").disabled=r.players.length<2;return;}show("play");render(r);});
const symbols={r:"♜",n:"♞",b:"♝",q:"♛",k:"♚",p:"♟",R:"♖",N:"♘",B:"♗",Q:"♕",K:"♔",P:"♙"};
function render(r){$("gameTitle").textContent=r.game_name;$("roomLabel").textContent="Room "+r.code;let s=r.state;let player=r.players[s.turn];$("turnInfo").textContent=(player?.name||"Player")+"'s turn"+(s.turn===myIndex?" — Your turn":"");$("gameStatus").textContent=s.status==="Finished"?"Winner: "+(r.players[s.winner]?.name||"Player"):s.status==="Draw"?"Draw!":"";if(r.game==="chess")drawChess(s);if(r.game==="tictactoe")drawTtt(s);if(r.game==="connect4")drawConnect(s);if(r.game==="ludo")drawLudo(s,r);if(r.game==="snl")drawSnl(s,r);}
function canMove(){return roomData&&roomData.state.turn===myIndex&&roomData.state.status==="Playing";}
function action(a){if(canMove())socket.emit("game_action",a);else $("gameStatus").textContent="Abhi aapki baari nahi hai.";}
function drawChess(s){$("board").className="board chess";$("controls").innerHTML="";let board=chessGame||new Chess(s.fen);chessGame=board;$("board").innerHTML="";let arr=board.board();for(let rr=0;rr<8;rr++)for(let cc=0;cc<8;cc++){let sq=String.fromCharCode(97+cc)+(8-rr),piece=arr[rr][cc],btn=document.createElement("button");btn.className="square "+((rr+cc)%2?"dark":"light")+(chosen===sq?" selected":"");btn.textContent=piece?symbols[piece.color==="w"?piece.type.toUpperCase():piece.type]:"";btn.onclick=()=>{if(!canMove())return;if(chosen){let m=board.move({from:chosen,to:sq,promotion:"q"});if(m){action({move:m.from+m.to+(m.promotion||"")});chosen=-1;return;} }chosen=sq;drawChess(s);};$("board").append(btn);}}
function drawTtt(s){$("board").className="board ttt";$("board").innerHTML=s.board.map((v,i)=>`<button>${v||""}</button>`).join("");[...$("board").children].forEach((b,i)=>b.onclick=()=>action({cell:i}));$("controls").innerHTML="";}
function drawConnect(s){$("board").className="board connect";$("board").innerHTML="";for(let rr=0;rr<6;rr++)for(let cc=0;cc<7;cc++){let v=s.board[rr][cc],b=document.createElement("button");b.className=v===1?"p1":v===2?"p2":"";b.textContent=v?"●":"";b.onclick=()=>action({col:cc});$("board").append(b);}$("controls").innerHTML="Click any slot in a column to drop your disc.";}
function drawLudo(s,r){$("board").className="board";$("board").innerHTML=`<div style="text-align:center;padding:20px;background:#202c49;border-radius:14px"><h3>🎲 Ludo track</h3><p>Each player's 4 tokens: home → 0–57 → finish</p><p>Dice: <b>${s.dice||"—"}</b> ${s.rolled?"(choose token)":""}</p><div class="tokens">${s.tokens.map((ts,pi)=>`<div><b>${r.players[pi]?.name||"Player "+(pi+1)}</b>${ts.map((v,i)=>`<button class="token" data-p="${pi}" data-t="${i}" ${pi!==myIndex||!s.rolled||s.turn!==myIndex?"disabled":""}>${v===-1?"🏠 Home":v===57?"🏁 Finish": "Token "+(i+1)+": "+v}</button>`).join("")}</div>`).join("")}</div></div>`;$("board").querySelectorAll(".token").forEach(b=>b.onclick=()=>action({type:"move",token:Number(b.dataset.t)}));$("controls").innerHTML=`<button id="roll" ${!canMove()||s.rolled?"disabled":""}>Roll dice</button>`;$("roll").onclick=()=>action({type:"roll"});}
function drawSnl(s,r){$("board").className="board";let cells=[];for(let n=100;n>=1;n--){let who=s.positions.map((p,i)=>p===n?r.players[i]?.name?.[0]||"●":null).filter(Boolean).join("");cells.push(`<div class="${who?"occupied":""}">${n}${who?" "+who:""}</div>`);}$("board").innerHTML=`<div class="snakes">${cells.join("")}</div><p style="text-align:center">Positions: ${s.positions.map((p,i)=>(r.players[i]?.name||"P"+(i+1))+": "+p).join(" · ")}</p>`;$("controls").innerHTML=`<button id="rollsn" ${!canMove()?"disabled":""}>Roll dice 🎲</button>`;$("rollsn").onclick=()=>action({});}
