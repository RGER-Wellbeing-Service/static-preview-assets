# Minimal PostgreSQL v3 wire protocol client (pure python3, stdlib only)
import socket, ssl, hashlib, hmac, os, struct, base64

class PgError(Exception):
    pass

def _msg(t, payload=b''):
    return t + struct.pack('!I', len(payload) + 4) + payload

def _rx(sock, n):
    buf = b''
    while len(buf) < n:
        ch = sock.recv(n - len(buf))
        if not ch:
            raise PgError('EOF after %d/%d' % (len(buf), n))
        buf += ch
    return buf

def _read_msg(sock):
    t = _rx(sock, 1)
    l = struct.unpack('!I', _rx(sock, 4))[0]
    body = _rx(sock, l - 4) if l > 4 else b''
    return t, body

def _parse_err(body):
    p = 0; fields = {}
    while p < len(body):
        code = body[p:p+1]; p += 1
        if code == b'\x00': break
        e = body.index(b'\x00', p)
        fields[code] = body[p:e].decode('utf-8', 'replace')
        p = e + 1
    return '%s: %s' % (fields.get(b'C', '?'), fields.get(b'M', '?')) + (' [%s]' % fields[b'D'] if b'D' in fields else '')

def _cstr(body, p):
    e = body.index(b'\x00', p)
    return body[p:e].decode('utf-8', 'replace'), e + 1

class Conn:
    def __init__(self, host, port=5432, user='wellbeing', password='', dbname='wellbeing', timeout=30, sslmode='prefer'):
        self.host = host; self.user = user; self.dbname = dbname; self.password = password
        raw = socket.create_connection((host, port), timeout=timeout)
        raw.settimeout(timeout)
        self.sock = raw
        self.ssl = False
        if sslmode in ('prefer', 'require'):
            try:
                raw.sendall(struct.pack('!II', 8, 80877103))
                r = raw.recv(1)
                if r == b'S':
                    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                    ctx.check_hostname = False
                    ctx.verify_mode = ssl.CERT_NONE
                    self.sock = ctx.wrap_socket(raw, server_hostname=host)
                    self.ssl = True
                elif sslmode == 'require':
                    raise PgError('SSL refused')
            except PgError:
                raise
            except Exception as e:
                if sslmode == 'require':
                    raise
                self.sock = raw
        self._startup()

    def _startup(self):
        params = (b'user\x00' + self.user.encode() + b'\x00database\x00' + self.dbname.encode() +
                  b'\x00client_encoding\x00UTF8\x00application_name\x00wbclient\x00\x00')
        pkt = struct.pack('!II', 8 + len(params), 196608) + params
        self.sock.sendall(pkt)
        self.server_params = {}
        while True:
            t, b = _read_msg(self.sock)
            if t == b'R':
                code = struct.unpack('!I', b[:4])[0]
                if code == 0:
                    pass
                elif code == 3:
                    self.sock.sendall(_msg(b'p', self.password.encode() + b'\x00'))
                elif code == 5:
                    salt = b[4:8]
                    inner = hashlib.md5((self.password + self.user).encode()).hexdigest().encode()
                    pw = b'md5' + hashlib.md5(inner + salt).hexdigest().encode()
                    self.sock.sendall(_msg(b'p', pw + b'\x00'))
                elif code == 10:
                    mechs = b[4:].split(b'\x00')
                    if b'SCRAM-SHA-256' not in mechs:
                        raise PgError('unsupported SASL: %r' % mechs)
                    self._scram()
                else:
                    raise PgError('auth code %d unsupported' % code)
            elif t == b'E':
                raise PgError('startup: ' + _parse_err(b))
            elif t == b'S':
                k, p = _cstr(b, 0); v, _ = _cstr(b, p)
                self.server_params[k] = v
            elif t == b'Z':
                break
            # 'K' back end key, 'N' notices etc -> ignore

    def _scram(self):
        nonce = base64.b64encode(os.urandom(18)).decode()
        cfb = 'n=,r=' + nonce
        first = ('n,,' + cfb).encode()
        payload = b'SCRAM-SHA-256\x00' + struct.pack('!I', len(first)) + first
        self.sock.sendall(_msg(b'p', payload))
        t, b = _read_msg(self.sock)
        if t != b'R' or struct.unpack('!I', b[:4])[0] != 11:
            raise PgError('scram: expected SASLContinue got %r %r' % (t, b[:60]))
        sf = b[4:].decode()
        parts = dict(x.split('=', 1) for x in sf.split(','))
        rnonce = parts['r']; salt = base64.b64decode(parts['s']); it = int(parts['i'])
        salted = hashlib.pbkdf2_hmac('sha256', self.password.encode(), salt, it)
        ckey = hmac.new(salted, b'Client Key', hashlib.sha256).digest()
        skey = hashlib.sha256(ckey).digest()
        cfp = 'c=biws,r=' + rnonce
        authmsg = (cfb + ',' + sf + ',' + cfp).encode()
        sig = hmac.new(skey, authmsg, hashlib.sha256).digest()
        proof = bytes(a ^ b for a, b in zip(ckey, sig))
        final = (cfp + ',p=' + base64.b64encode(proof).decode()).encode()
        self.sock.sendall(_msg(b'p', final))
        t, b = _read_msg(self.sock)
        if t != b'R' or struct.unpack('!I', b[:4])[0] != 12:
            if t == b'E': raise PgError('scram: ' + _parse_err(b))
            raise PgError('scram: expected SASLFinal got %r %r' % (t, b[:60]))

    def query(self, sql):
        """simple query protocol; returns (cols, rows) where rows are list of list[str|None]"""
        self.sock.sendall(_msg(b'Q', sql.encode() + b'\x00'))
        cols = []; rows = []; err = None
        while True:
            t, b = _read_msg(self.sock)
            if t == b'T':
                n = struct.unpack('!H', b[:2])[0]; p = 2; cols = []
                for _ in range(n):
                    name, p = _cstr(b, p); p += 18
                    cols.append(name)
            elif t == b'D':
                n = struct.unpack('!H', b[:2])[0]; p = 2; row = []
                for _ in range(n):
                    l = struct.unpack('!i', b[p:p+4])[0]; p += 4
                    if l == -1: row.append(None)
                    else: row.append(b[p:p+l].decode('utf-8', 'replace')); p += l
                rows.append(row)
            elif t == b'E':
                err = _parse_err(b)
            elif t == b'Z':
                break
            # 'C' cmd complete, 'N', 'S', 'A', 'I' ignore
        if err:
            raise PgError(err)
        return cols, rows

    def copy_out(self, sql, sink, chunk_cb=None):
        """COPY ... TO STDOUT; sink(bytes). Returns total bytes."""
        self.sock.sendall(_msg(b'Q', sql.encode() + b'\x00'))
        total = 0; err = None
        while True:
            t, b = _read_msg(self.sock)
            if t == b'd':
                sink(b); total += len(b)
                if chunk_cb: chunk_cb(total)
            elif t == b'E':
                err = _parse_err(b)
            elif t == b'Z':
                break
        if err:
            raise PgError(err)
        return total

    def close(self):
        try:
            self.sock.sendall(_msg(b'X'))
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass
