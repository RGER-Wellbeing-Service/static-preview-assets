#!/usr/bin/env python3
"""Persistent HTTP CONNECT forwarder for the container -> us.udealproxy.com:6666 (fixed sticky session)."""
import socket, threading, base64, sys, time

UP_HOST, UP_PORT = "us.udealproxy.com", 6666
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 18700
REGION = sys.argv[2] if len(sys.argv) > 2 else "jp"
SESS = sys.argv[3] if len(sys.argv) > 3 else "b0default0"
STICKY = SESS


def connect_up(target):
    last = None
    for attempt in range(6):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(25)
        try:
            s.connect((UP_HOST, UP_PORT))
            user = "userId-1906-custom-6459-region-%s-session-%s-sessTime-30-switch-0" % (REGION, STICKY)
            auth = base64.b64encode(("%s:ddWehL" % user).encode()).decode()
            req = ("CONNECT %s HTTP/1.1\r\nHost: %s\r\nProxy-Authorization: Basic %s\r\n\r\n" % (target, target, auth))
            s.sendall(req.encode())
            buf = b""
            while b"\r\n\r\n" not in buf:
                d = s.recv(4096)
                if not d:
                    break
                buf += d
            head, _, rest = buf.partition(b"\r\n\r\n")
            st = head.split(b"\r\n")[0] if head else b""
            print("[up] %s try=%d -> %s" % (target[:60], attempt, st.decode(errors="replace")), flush=True)
            if b" 200" in st:
                return s, rest
            s.close()
            last = st
        except Exception as e:
            last = repr(e)[:80]
            try:
                s.close()
            except Exception:
                pass
        time.sleep(0.4)
    raise RuntimeError("upstream CONNECT failed: %r" % last)


def handle(cli):
    up = None
    try:
        cli.settimeout(35)
        buf = b""
        while b"\r\n\r\n" not in buf:
            d = cli.recv(4096)
            if not d:
                return
            buf += d
        head, _, rest = buf.partition(b"\r\n\r\n")
        line = head.split(b"\r\n")[0].decode(errors="replace")
        parts = line.split()
        if len(parts) < 2 or parts[0] != "CONNECT":
            cli.sendall(b"HTTP/1.1 405 Bad\r\n\r\n")
            return
        target = parts[1]
        try:
            up, ur = connect_up(target)
        except Exception as e:
            print("[PFAIL] %s %r" % (target[:60], e), flush=True)
            cli.sendall(b"HTTP/1.1 502 Bad\r\n\r\n")
            return
        cli.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        if ur:
            cli.sendall(ur)
        if rest:
            up.sendall(rest)

        def fwd(src, dst):
            try:
                while True:
                    d = src.recv(65536)
                    if not d:
                        break
                    dst.sendall(d)
            except Exception:
                pass
            try:
                dst.shutdown(socket.SHUT_WR)
            except Exception:
                pass

        t = threading.Thread(target=fwd, args=(cli, up), daemon=True)
        t.start()
        fwd(up, cli)
    except Exception:
        pass
    finally:
        try:
            cli.close()
        except Exception:
            pass
        try:
            if up:
                up.close()
        except Exception:
            pass


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", PORT))
    srv.listen(128)
    print("PXD listening %d region=%s sess=%s" % (PORT, REGION, STICKY), flush=True)
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle, args=(c,), daemon=True).start()


if __name__ == "__main__":
    main()
