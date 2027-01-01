import socket
names=['slacker','syncer','sender','notifier','maker','piper','reporter','scheduler','scorer','badger','destroyer','indexer','maintainer','auditor','analyzer','norker','worker0','worker1','worker2','app','thumbor','redis','temporal','faktory','postgres','db','elasticsearch','nats']
for n in names:
    try:
        print(n, '->', socket.gethostbyname(n))
    except Exception as e:
        print(n, '--', type(e).__name__)
