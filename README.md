# Secure Tower of Hanoi Leaderboard 🏆

A lightweight, multiplayer arcade project built with **Python** and **Pygame**. Discover who among your friends can solve the *Tower of Hanoi* puzzle the fastest over your local network!

This project features a fully functional client-side Pygame environment paired with a multi-threaded, encrypted backend Python server to track scores natively. 

## Features
- 🧠 **Three Difficulties**: Test your logic scaling across **Easy** (3 Disks), **Medium** (4 Disks), and **Hard** (5 Disks).
- 📡 **Multiplayer LAN Network**: Multiple laptops can seamlessly hook into the central server simultaneously over the same Wi-Fi connection, dropping scores onto the live scoreboard.
- 🔒 **End-to-End TLS Encryption**: The backend features a secure `ssl.SSLContext` wrapped over standard TCP sockets. It strictly requires clients to complete formal TLS Handshake cryptography—no raw, snared, or manipulated data packets are allowed to pass through the Wi-Fi.
- 💾 **Persistent Atomic Server**: The server saves data directly into a JSON database structure. It utilizes strict mutual exclusion threading (`threading.Lock`) and atomic IO swaps, absolutely negating any potential race conditions and file corruption when ten people submit a score precisely at the same millisecond. 


## How to Play Over LAN 

Want to host the competition on your own local Wi-Fi? Here is how to configure it!

### 1. Prerequisites
Ensure you and your friends have Python and the core libraries installed. Only `pygame` is an external dependency as the socket/SSL handlers rely entirely on standard, native Python libraries:
```bash
pip install pygame
```

### 2. Generate (Free) Certificate Files
Because this operates over encrypted lines, the server needs a public certificate (`cert.pem`) and a private key (`key.pem`) in the same root folder to spin up properly. You can easily create a development pair using OpenSSL:
```bash
openssl req -new -newkey rsa:2048 -days 365 -nodes -x509 -keyout key.pem -out cert.pem -subj "/CN=localhost"
```

### 3. Start the Server (The "Host")
Find out the local IPv4 Address of the laptop acting as the "Server" (Use `ipconfig` on Windows, or `ifconfig` on UNIX). Afterwards, spin up the backend:
```bash
python server.py
```

### 4. Connect the Clients (The "Players")
On all laptops connecting to the game, open the `main.py` code in a text editor. Head to the top of the file, and swap out the IP string to strictly point towards your host's IP Address you grabbed in step 3!
```python
TCP_HOST   = "192.168.1.15"  # <-- Swap this from localhost!
```

After modifying the file, run the client application!
```bash
python main.py
```
Enjoy securely competing on the live scoreboard! 

*(Note: Ensure the host laptop has its firewall adjusted to securely allow incoming TCP connections on Port `5000`)*
