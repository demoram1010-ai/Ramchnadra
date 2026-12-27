# GameZone Multiplayer

## Included in this release
- Chess: legal moves and server-side validation using python-chess.
- Ludo: 2–4 seats, dice, four tokens per player, home/finish rules.
- Tic Tac Toe: turn enforcement and win/draw detection.
- Connect Four: gravity, turn enforcement and four-in-a-row detection.
- Snake & Ladder: dice, snakes and ladders, exact finish at 100.
- Online rooms with 6-character codes, and a computer-opponent mode.

The Ludo implementation is a simplified track-based Ludo (not a replica of a commercial board layout). Chess computer play uses legal moves with a basic capture preference; other computer opponents use simple strategies. This is a first playable release, not 20+ games.

## Run locally
1. Install Python 3.11 or 3.12.
2. Open a terminal in this folder.
3. Run: `python -m venv .venv`
4. Activate it (Windows): `.venv\\Scripts\\activate`
5. Run: `pip install -r requirements.txt`
6. Run: `python app.py`
7. Open `http://127.0.0.1:10000`

## Deploy to Render
- Create a new **Web Service** connected to your GitHub repository.
- Put the contents of this ZIP at the repository root (so `app.py` and `requirements.txt` are visible at the top level).
- Root Directory: leave blank.
- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn --worker-class gthread --workers 1 --threads 100 --timeout 120 app:app`
- Runtime: Python 3.
- Deploy.

Free Render services can sleep when inactive. This starter stores rooms in server memory, so rooms are lost on restart/sleep and the service should use one worker. For a larger production service, add Redis-backed Socket.IO and persistent room state.
