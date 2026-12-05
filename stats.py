import threading


class ProxyStats:
    """Thread-safe statistics for the proxy."""

    def __init__(self):
        self.lock = threading.Lock()
        self.total_https_tunnels = 0
        self.allowed_tunnels = 0
        self.blocked_tunnels = 0
        self.total_bytes_sent = 0       # client -> server
        self.total_bytes_received = 0   # server -> client
        self.tunnels_per_domain = {}
        self.connection_durations = []

    def record_tunnel(self, host, allowed):
        with self.lock:
            self.total_https_tunnels += 1
            if allowed:
                self.allowed_tunnels += 1
            else:
                self.blocked_tunnels += 1
            self.tunnels_per_domain[host] = self.tunnels_per_domain.get(host, 0) + 1

    def add_sent(self, n):
        with self.lock:
            self.total_bytes_sent += n

    def add_received(self, n):
        with self.lock:
            self.total_bytes_received += n

    def record_duration(self, seconds):
        with self.lock:
            self.connection_durations.append(seconds)

    def average_duration(self):
        with self.lock:
            if not self.connection_durations:
                return 0.0
            return sum(self.connection_durations) / len(self.connection_durations)

    def summary(self):
        with self.lock:
            top = sorted(self.tunnels_per_domain.items(), key=lambda x: -x[1])[:10]
            durs = self.connection_durations
            avg = sum(durs) / len(durs) if durs else 0.0
            lines = [
                "===== PROXY STATS =====",
                f"Total HTTPS tunnels : {self.total_https_tunnels}",
                f"Allowed tunnels     : {self.allowed_tunnels}",
                f"Blocked tunnels     : {self.blocked_tunnels}",
                f"Bytes sent          : {self.total_bytes_sent}",
                f"Bytes received      : {self.total_bytes_received}",
                f"Avg duration (s)    : {avg:.2f}",
                "Top domains:",
            ]
            lines += [f"  {d}: {c}" for d, c in top]
            return "\n".join(lines)