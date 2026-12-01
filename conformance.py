import argparse, time, multiprocessing as mp, subprocess, re, os
from transport import Transport

def echo(port):
    t=Transport(); t.bind(port)
    while True:
        m=t.recv(.05)
        if m: t.send(*m)

def wait(t,count,seconds=180):
    out=[]; end=time.monotonic()+seconds
    while len(out)<count and time.monotonic()<end:
        m=t.recv(.05)
        if m: out.append(m)
    return out

def run(port,remote=None):
    workers=[]; t=Transport()
    try:
        for n in range(3):
            w=mp.Process(target=echo,args=(port+n,)); w.start(); workers.append(w)
        peers=[t.connect('127.0.0.1',port+n) for n in range(3)]
        def check(n,ok): print(f'Case {n}: {"PASS" if ok else "FAIL"}',flush=True)
        for n,data in [(1,b'x'),(2,bytes(range(256))*4)]:
            t.send(peers[0],data); check(n,wait(t,1,10)==[(peers[0],data)])
        try: t.send(peers[0],b'x'*1025); ok=False
        except ValueError: ok=True
        check(3,ok and t.recv(.05) is None)
        msgs=[str(i).encode() for i in range(1000)]
        for m in msgs: t.send(peers[0],m)
        check(4,wait(t,1000)==[(peers[0],m) for m in msgs])
        for i,p in enumerate(peers): t.send(p,bytes([i]))
        check(5,set(wait(t,3,10))=={(p,bytes([i])) for i,p in enumerate(peers)})
        start=time.monotonic(); m=t.recv(.05); check(6,m is None and .045<=time.monotonic()-start<=.15)
        workers[2].terminate(); workers[2].join(); t.send(peers[2],b'dead'); end=time.monotonic()+10
        while peers[2] in t.peers() and time.monotonic()<end: t.recv(.05)
        t.send(peers[0],b'healthy'); check(7,peers[2] not in t.peers() and wait(t,1,10)==[(peers[0],b'healthy')])
        if remote:
            try:
                result = subprocess.check_output(['ping','-4','-c','5','-W','2',remote], text=True, timeout=20)
                avg = float(re.search(r'=\s*[\d.]+/([\d.]+)/', result).group(1))
                p = t.connect(remote, port)
                for i in range(30):
                    if p not in t.peers():
                        raise RuntimeError('remote peer disconnected')
                    data = f'RTT:{i}'.encode()
                    t.send(p, data)
                    if wait(t, 1, 10) != [(p, data)]:
                        raise RuntimeError('missing or incorrect echo')
                rtt = t.stats(p)['rtt_ms']
                print(f'ping average={avg} ms; transport={rtt:.3f} ms')
                check(8, rtt > 0 and avg/2 <= rtt <= avg*2)
            except (OSError, subprocess.SubprocessError, AttributeError, ValueError, KeyError, RuntimeError) as exc:
                print(f'Case 8: FAIL - {exc}', flush=True)
        else: print('Case 8: NOT RUN (requires remote cluster)')
    finally:
        t.close()
        for w in workers:
            if w.is_alive(): w.terminate()
            w.join()
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--echo',action='store_true'); p.add_argument('--port',type=int,default=43000); p.add_argument('--remote'); a=p.parse_args(); echo(a.port) if a.echo else run(a.port,a.remote)
