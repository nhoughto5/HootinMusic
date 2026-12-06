"""Send one Script-Fu expression to GIMP's Script-Fu server and print the reply.

    python campaign/gimp/sf.py "(gimp-version)"
    python campaign/gimp/sf.py -f script.scm
"""
import socket
import struct
import sys


def send(code: str, host: str = "127.0.0.1", port: int = 10008, timeout: float = 120) -> tuple[int, str]:
    data = code.encode("utf-8")
    if len(data) > 65535:
        raise ValueError("script too long for one request")
    with socket.create_connection((host, port), timeout=timeout) as s:
        s.sendall(b"G" + struct.pack(">H", len(data)) + data)
        head = b""
        while len(head) < 4:
            chunk = s.recv(4 - len(head))
            if not chunk:
                raise ConnectionError("server closed the connection")
            head += chunk
        magic, err, length = head[0:1], head[1], struct.unpack(">H", head[2:4])[0]
        if magic != b"G":
            raise ConnectionError(f"unexpected reply header {head!r}")
        body = b""
        while len(body) < length:
            chunk = s.recv(length - len(body))
            if not chunk:
                break
            body += chunk
    return err, body.decode("utf-8", "replace")


if __name__ == "__main__":
    if sys.argv[1] == "-f":
        with open(sys.argv[2], encoding="utf-8") as f:
            code = f.read()
    else:
        code = sys.argv[1]
    err, out = send(code)
    print(("ERROR: " if err else "") + out)
    sys.exit(1 if err else 0)
