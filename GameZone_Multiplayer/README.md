# GameZone Multiplayer

A Flask + Flask-SocketIO room-based multiplayer game starter.

## Included in this first release
- Create private rooms with six-character codes
- Join from another phone or computer
- Host starts when at least two players are connected
- Player list, room updates, host handover after disconnect
- Playable multiplayer modes: Tic Tac Toe, Rock Paper Scissors, Connect Four, Number Hunt, Quiz Battle, Dice Duel
- 22-game library UI. Ludo, Chess, Snake & Ladder and several quick-challenge modes are shown, but full rule engines for Ludo/Chess/Snake & Ladder are not yet implemented. The generic quick-challenge handler is a starter, not a complete implementation of every listed game.

## Run locally (Windows)
1. Install Python 3.11 from https://www.python.org/downloads/
2. Extract this ZIP.
3. Open Command Prompt in the extracted `GameZone_Multiplayer` folder.
4. Run:
   ```bat
   py -3.11 -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```
5. Open http://127.0.0.1:5000

To test with a friend on the same Wi-Fi, use your computer's local IPv4 address and allow Python through Windows Firewall. For friends on different networks, deploy to Render.

## Deploy to Render using GitHub
1. Create a GitHub repository named `GameZone-Multiplayer`.
2. Extract the ZIP. Upload the contents of the `GameZone_Multiplayer` folder (not the outer ZIP) to the repository root.
3. Commit to the `main` branch.
4. In Render, choose **New + → Blueprint** and connect the repository.
5. Render detects `render.yaml`. Review and apply.
6. Wait for the service to finish deploying. Open the `onrender.com` URL.
7. Create a room on one device, join with its code from another device.

## Important hosting note
This starter uses in-memory room storage and one Gunicorn worker. Do not increase the worker count: rooms are stored in process memory. Rooms disappear when the service restarts or spins down. Render's free service may sleep after inactivity, so the first request can be slow. For persistent rooms and horizontal scaling, add Redis and a managed database later.

## Troubleshooting
- If deploy fails, open Render → service → Logs and inspect the first Python traceback.
- Confirm the root directory contains `app.py`, `requirements.txt`, `render.yaml`, `templates/`, and `static/`.
- If Socket.IO disconnects repeatedly, verify Render is running the supplied Gunicorn command and that only one worker is configured.
