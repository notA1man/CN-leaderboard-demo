# Secure Tower of Hanoi Leaderboard 🏆

A lightweight, multiplayer arcade project built with **Python** and **Pygame**. Discover who among your friends can solve the *Tower of Hanoi* puzzle the fastest over your local network!

This project features a fully functional client-side Pygame environment paired with a multi-threaded, encrypted backend Python server to track scores natively. 

## Features
- 🧠 **Three Difficulties**: Test your logic scaling across **Easy** (3 Disks), **Medium** (4 Disks), and **Hard** (5 Disks).
- 📡 **Multiplayer LAN Network**: Multiple laptops can seamlessly hook into the central server simultaneously over the same Wi-Fi connection, dropping scores onto the live scoreboard.
- 🔒 **Full End-to-End TLS Encryption**: The backend features a secure `ssl.SSLContext`. It strictly requires clients to complete formal TLS Handshake cryptography—no unencrypted or manipulated data packets are allowed.
- 🛡️ **Identity Verification**: The client strictly verifies the server's identity using the generated SSL certificate. Connections to unverified or "fake" servers are automatically blocked.
- 💾 **Persistent Atomic Server**: The server saves data directly into a JSON database structure. It utilizes strict mutual exclusion threading (`threading.Lock`) and atomic IO swaps to prevent race conditions and file corruption.

---

## How to Play Over LAN 

### 1. Prerequisites
Ensure all participants have Python and the `pygame` library installed:
```bash
pip install pygame
```

### 2. Generate SSL Certificate Files
Because the connection is strictly verified, the server needs a public certificate (`cert.pem`) and a private key (`key.pem`). You can generate a development pair using OpenSSL:
```bash
openssl req -new -newkey rsa:2048 -days 365 -nodes -x509 -keyout key.pem -out cert.pem -subj "/CN=localhost"
```

### 3. Start the Server (The "Host")
1. Find the local IPv4 Address of the Host laptop (using `ipconfig` or `ifconfig`).
2. Run the backend script:
```bash
python server.py
```

### 4. Connect the Clients (The "Players")
1. **Copy the Certificate**: Every client laptop **MUST** have a copy of the `cert.pem` file in its project folder. This is required for identity verification.
2. **Update the Host IP**: In `main.py`, update `TCP_HOST` to point to the Host's IP address:
```python
TCP_HOST = "192.168.1.XX" 
```
3. **Run the Game**:
```bash
python main.py
```

## Troubleshooting
- **SSL Certificate Errors**: Ensure `cert.pem` is present on the client machine and matches the one being used by the server.
- **Connection Refused**: Double-check the IP address and ensure the Host's firewall allows incoming connections on Port `5000`.
