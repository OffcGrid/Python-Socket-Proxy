import socket
import threading
import time

from stats import ProxyStats

HOST, PORT = "0.0.0.0", 8080
BLOCKED = ["facebook.com", "tiktok.com", "chess.com"]  # edit this list

stats = ProxyStats()


def is_blocked(host):
    host = host.lower()
    # matches the domain itself and its subdomains (www.facebook.com)
    return any(host == b or host.endswith("." + b) for b in BLOCKED)


def pipe(a, b, count):

    try:
        while True:
            data = a.recv(4096)
            if not data:
                break
            b.sendall(data)
            count(len(data))
    except OSError:
        pass
    finally:
        a.close()
        b.close()


def handle(client):
    start = time.time()
    is_connect = False
    try:
        req = client.recv(8192)
        line = req.split(b"\r\n")[0].decode()
        method, url, ver = line.split()

        # find the destination host and port
        if method == "CONNECT":  # HTTPS
            is_connect = True
            host, port = url.rsplit(":", 1)
            port = int(port)
            path = ""
        else:  # plain HTTP
            u = url.split("://", 1)[-1]
            hostport, _, path = u.partition("/")
            host, _, p = hostport.partition(":")
            port = int(p or 80)

        # filtering
        if is_blocked(host):
            print("BLOCKED", host)
            if is_connect:
                stats.record_tunnel(host, allowed=False)
            client.sendall(
                b"HTTP/1.1 403 Forbidden\r\n\r\nBlocked by proxy"
            )
            client.close()
            return

        print(method, host, port)  # logging
        server = socket.create_connection((host, port), timeout=10)
        server.settimeout(None)  # FIX: 10s timeout would kill idle tunnels

        if is_connect:
            stats.record_tunnel(host, allowed=True)
            client.sendall(
                b"HTTP/1.1 200 Connection Established\r\n\r\n"
            )
        else:
            head, _, body = req.partition(b"\r\n\r\n")
            lines = [
                l for l in head.split(b"\r\n")[1:]
                if not l.lower().startswith(
                    (b"proxy-connection", b"connection")
                )
            ]
            first = f"{method} /{path} {ver}".encode()
            data = (
                b"\r\n".join([first] + lines + [b"Connection: close"])
                + b"\r\n\r\n" + body
            )
            server.sendall(data)
            stats.add_sent(len(data))

        threading.Thread(
            target=pipe,
            args=(server, client, stats.add_received),
            daemon=True
        ).start()

        pipe(client, server, stats.add_sent)

        if is_connect:
            stats.record_duration(time.time() - start)

    except Exception as e:
        print("error:", e)
        try:
            client.close()
        except OSError:
            pass


def main():
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen(50)
    print(f"Proxy running on port {PORT}")

    try:
        while True:
            c, _ = s.accept()
            threading.Thread(target=handle, args=(c,), daemon=True).start()
    except KeyboardInterrupt:
        print("\n" + stats.summary())
    finally:
        s.close()


if __name__ == "__main__":
    main()