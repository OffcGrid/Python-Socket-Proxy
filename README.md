# Python-Socket-Proxy

A simple HTTP/HTTPS proxy server built with Python sockets and multithreading.

### Features
- HTTP request forwarding (GET, POST, etc.).
- HTTPS tunneling using CONNECT.
- Domain blocking.
- Traffic statistics.

### Requirements
- Python 3

### Run

```bash
git clone https://github.com/YOUR_USERNAME/Python-Socket-Proxy.git
cd Python-Socket-Proxy
python3 proxy.py
```

The proxy listens on `127.0.0.1:8080` (port 8080).

Configure your browser to use:
- **Host:** `X.X.X.X`
- **Port:** `8080`

Edit the `BLOCKED` list in `proxy.py` to customize blocked domains.
