import socket, struct, zlib, time, random, os, heapq
from collections import deque
# type, session, sequence, checksum; DATA=1 ACK=2 FIN=3
HEADER=struct.Struct('!BIII')
class Transport:
    def __init__(self):
        self.sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); self.sock.setblocking(False)
        self.loss=float(os.getenv('TRANSPORT_LOSS','0')); self.delay=float(os.getenv('TRANSPORT_DELAY','0'))/1000
        self.rto=max(float(os.getenv('TRANSPORT_RTO','0.15')), 4*self.delay+.05); self.session=random.randrange(1,2**32)
        self.p={}; self.address={}; self.counter=0; self.inbox=deque(); self.wire=[]; self.serial=0
    def bind(self,port): self.sock.bind(('',port))
    def connect(self,host,port): return self._peer((socket.gethostbyname(host),port))
    def _peer(self,addr):
        if addr not in self.address:
            i=self.counter; self.counter+=1; self.address[addr]=i
            self.p[i]=dict(addr=addr,tx=0,rx=0,remote=None,queue=deque(),pending=None,stats=dict(rtt_ms=0,sent=0,received=0,resent=0,dropped=0))
        return self.address[addr]
    def _packet(self,k,s,n,data=b''):
        prefix=struct.pack('!BII',k,s,n); return prefix+struct.pack('!I',zlib.crc32(prefix+data))+data
    def _emit(self,i,packet):
        p=self.p[i]
        if random.random()<self.loss: p['stats']['dropped']+=1; return
        self.serial+=1; heapq.heappush(self.wire,(time.monotonic()+self.delay,self.serial,p['addr'],packet))
    def _flush(self):
        while self.wire and self.wire[0][0]<=time.monotonic():
            _,_,addr,data=heapq.heappop(self.wire); 
            try: self.sock.sendto(data,addr)
            except OSError: pass
    def _pump(self):
        self._flush()
        for _ in range(256):
            try: raw,addr=self.sock.recvfrom(2048)
            except BlockingIOError: break
            if len(raw)<HEADER.size: continue
            k,s,n,c=HEADER.unpack_from(raw); data=raw[HEADER.size:]
            if k not in (1,2,3) or len(data)>1024 or zlib.crc32(raw[:9]+data)!=c: continue
            if k==2:
                i=self.address.get(addr)
                if i is None or s!=self.session: continue
                p=self.p[i]; q=p['pending']
                if q and n==p['tx']:
                    if q[2] == 0:
                        sample = (time.monotonic() - q[3]) * 1000
                        previous = p['stats']['rtt_ms']
                        p['stats']['rtt_ms'] = sample if previous == 0 else 0.875 * previous + 0.125 * sample
                    p['tx']+=1; p['pending']=None
                continue
            if k==3:
                i=self.address.get(addr)
                if i is not None and self.p[i]['remote']==s: self._remove(i)
                continue
            i=self._peer(addr); p=self.p[i]
            if p['remote']!=s:
                if n!=0: continue
                p['remote']=s; p['rx']=0
            if n==p['rx']:
                p['rx']+=1; p['stats']['received']+=1; self.inbox.append((i,data))
            if n<p['rx']: self._emit(i,self._packet(2,s,n))
        now=time.monotonic()
        for i,p in list(self.p.items()):
            q=p['pending']
            if q and now-q[1]>=self.rto:
                if q[2]>=20: self._remove(i); continue
                p['pending']=(q[0],now,q[2]+1,q[3]); p['stats']['resent']+=1; self._emit(i,q[0])
            elif q is None and p['queue']:
                packet=self._packet(1,self.session,p['tx'],p['queue'].popleft()); p['pending']=(packet,now,0,now); self._emit(i,packet)
        self._flush()
    def send(self,peer,data):
        if len(data)>1024: raise ValueError('message exceeds 1024 bytes')
        if not isinstance(data,bytes): raise TypeError('bytes required')
        p=self.p[peer]; p['queue'].append(data); p['stats']['sent']+=1; self._pump()
    def recv(self,timeout=None):
        end=None if timeout is None else time.monotonic()+timeout
        while True:
            self._pump()
            if self.inbox: return self.inbox.popleft()
            if end is not None and time.monotonic()>=end: return None
            # Wait for socket readiness, bounded by timers; never sleep for simulated delay.
            import select
            select.select([self.sock],[],[],min(.001,max(0,end-time.monotonic())) if end is not None else .001)
    def peers(self): return list(self.p)
    def stats(self,peer): return dict(self.p[peer]['stats'])
    def _remove(self,i):
        p=self.p.pop(i); self.address.pop(p['addr'],None)
    def close(self,peer=None):
        for i in self.peers() if peer is None else [peer]:
            if i in self.p:
                self._emit(i,self._packet(3,self.session,0)); self._flush(); self._remove(i)
        if peer is None: self.sock.close()
