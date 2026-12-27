# GameZone Multiplayer v2

## Features
- Room create/join with 6-character code.
- Live Socket.IO room updates.
- Host starts after two players join.
- Computer practice mode in the browser.
- Fully playable first batch: Tic Tac Toe, Connect Four, Rock Paper Scissors, Number Hunt, Dice Duel, Quiz Battle.

## Run on Windows
1. Install Python 3.11.
2. Extract this ZIP.
3. Open Command Prompt in the `GameZone_Multiplayer_v2` folder.
4. Run:
   `py -m venv venv`
   `venv\Scripts\activate`
   `pip install -r requirements.txt`
   `python app.py`
5. Open http://127.0.0.1:5000

## Deploy on Render
1. Upload the CONTENTS of this folder to the root of a GitHub repository.
2. Render > New > Web Service > connect that repository.
3. Runtime Python 3, branch main, root directory blank.
4. Build command: `pip install -r requirements.txt`
5. Start command: `gunicorn --worker-class gthread --workers 1 --threads 100 --timeout 120 app:app`
6. Choose Free and deploy.

## Important
This is the first playable release, not a finished 20+ game collection. Chess, Ludo, Carrom and other advanced board games need their dedicated rules/engines and are not included as playable games yet. The computer opponent in this starter is a simple local opponent, not advanced AI. Render Free may sleep after inactivity; in-memory rooms reset on restart. Keep one Gunicorn worker for this in-memory version.
