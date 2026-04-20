import socket
import json
import threading
import os
import ssl
from datetime import datetime

leaderboard = {
    "toh_easy": [],
    "toh_medium": [],
    "toh_hard": []
}
MAX_ENTRIES = 10
LEADERBOARD_FILE = "leaderboard.json"
lb_lock = threading.Lock()

def load_leaderboard():
    global leaderboard
    if os.path.exists(LEADERBOARD_FILE):
        try:
            with open(LEADERBOARD_FILE, 'r') as f:
                data = json.load(f)
                for k in leaderboard:
                    if k in data:
                        leaderboard[k] = data[k]
            print("Loaded leaderboard from disk.")
        except Exception as e:
            print(f"Failed to load leaderboard: {e}")

def save_leaderboard():
    try:
        tmp = LEADERBOARD_FILE + ".tmp"
        with open(tmp, 'w') as f:
            json.dump(leaderboard, f)
        os.replace(tmp, LEADERBOARD_FILE)
    except Exception as e:
        print(f"Failed to save leaderboard: {e}")

def handle_client(conn, addr):
    with conn:
        try:
            data = conn.recv(4096).decode('utf-8')
            if not data:
                return
                
            req = json.loads(data)
            action = req.get("action")
            game = req.get("game")
            
            if game not in leaderboard:
                conn.sendall(json.dumps({"error": "unknown game"}).encode('utf-8'))
                return

            if action == "submit":
                player = req.get("player", "Anonymous")
                score = req.get("score")
                
                with lb_lock:
                    existing = next((e for e in leaderboard[game] if e["player"] == player), None)
                    is_pb = True
                    entry = {"player": player, "score": float(score), "timestamp": datetime.utcnow().isoformat() + "Z"}
                    
                    if existing:
                        if entry["score"] < existing["score"]:
                            existing["score"] = entry["score"]
                            existing["timestamp"] = entry["timestamp"]
                        else:
                            is_pb = False
                    else:
                        leaderboard[game].append(entry)

                    leaderboard[game].sort(key=lambda x: x["score"])
                    leaderboard[game] = leaderboard[game][:MAX_ENTRIES]
                    
                    rank = next((i + 1 for i, e in enumerate(leaderboard[game]) if e["player"] == player), None)
                    
                    if is_pb:
                        save_leaderboard()
                    
                    resp = {"rank": rank, "leaderboard": leaderboard[game], "is_personal_best": is_pb}
                    
                conn.sendall(json.dumps(resp).encode('utf-8'))

            elif action == "get":
                with lb_lock:
                    resp = {"game": game, "leaderboard": leaderboard[game]}
                conn.sendall(json.dumps(resp).encode('utf-8'))
                
        except Exception as e:
            print("Error:", e)
            try:
                conn.sendall(json.dumps({"error": str(e)}).encode('utf-8'))
            except:
                pass

def start_server():
    load_leaderboard()
    
    # SSL context creation
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile="cert.pem", keyfile="key.pem")
    
    # Enable Mutual TLS (Verify Client)
    context.verify_mode = ssl.CERT_REQUIRED
    context.load_verify_locations(cafile="cert.pem")

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 5000))
    server.listen(5)
    
    secure_server = context.wrap_socket(server, server_side=True)

    print("Tcp Server listening on port 5000 (TLS Secured)")
    print("Waiting for connections")
    
    while True:
        try:
            conn, addr = secure_server.accept()
            threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
        except KeyboardInterrupt:
            print("Shutting down")
            break

if __name__ == "__main__":
    start_server()
