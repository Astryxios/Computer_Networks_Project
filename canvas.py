import argparse, sys, os, tty, termios, select, shutil
from transport import Transport
W,H=36,20
class Canvas:
    def __init__(self,a):
        self.a=a; self.t=Transport(); self.board=bytearray(720); self.old=None; self.x=self.y=0; self.color=1; self.members=set(); self.status={}; self.last_header=None; self.ready=a.mode=='host'; self.host=None
        if self.ready: self.t.bind(a.port)
        else: self.host=self.t.connect(a.host,a.port); self.t.send(self.host,b'\x01J')
    def broadcast(self,m):
        for p in self.members.intersection(self.t.peers()): self.t.send(p,m)
    def message(self,p,m):
        if len(m)<2 or m[0]!=1: return
        k=m[1:2]; d=m[2:]
        if self.a.mode=='host':
            if k==b'J' and not d: self.members.add(p); self.t.send(p,b'\x01S'+bytes(self.board))
            elif k==b'L' and not d: self.members.discard(p)
            elif p in self.members and k==b'D' and len(d)==3 and d[0]<W and d[1]<H and d[2]<8:
                self.board[d[1]*W+d[0]]=d[2]; self.broadcast(b'\x01U'+d)
        elif p==self.host:
            if k==b'S' and len(d)==720 and max(d)<8: self.board[:]=d; self.ready=True
            elif self.ready and k==b'U' and len(d)==3 and d[0]<W and d[1]<H and d[2]<8: self.board[d[1]*W+d[0]]=d[2]
    def render(self):
        pos=self.y*W+self.x; out=[]
        for i,c in enumerate(self.board):
            v=(c,i==pos and self.a.mode=='client')
            if self.old is None or self.old[i]!=v:
                out.append(f'\033[{i//W+2};{2*(i%W)+1}H\033[{40+c}m'+('[]' if v[1] else '  ')+'\033[0m')
        self.old=[(c,i==pos and self.a.mode=='client') for i,c in enumerate(self.board)]
        peers=self.t.peers(); self.members.intersection_update(peers)
        line=f'{self.a.mode.upper()} | WASD move | 1-8 color ({self.color+1}) | space paint | q quit'
        if line!=self.last_header: out.append('\033[1;1H\033[2K'+line); self.last_header=line
        new_status={}
        for row,p in enumerate(peers,22):
            if row>shutil.get_terminal_size().lines: break
            s=self.t.stats(p); line=f'peer {p}: RTT {s["rtt_ms"]:.2f} ms | resent {s["resent"]} | dropped {s["dropped"]}'; new_status[row]=line
            if self.status.get(row)!=line: out.append(f'\033[{row};1H\033[2K'+line)
        for row in range(22+len(peers), min(22+len(self.status),shutil.get_terminal_size().lines+1)): out.append(f'\033[{row};1H\033[2K')
        self.status=new_status; sys.stdout.write(''.join(out)); sys.stdout.flush()
    def run(self):
        cols,rows=shutil.get_terminal_size()
        if cols<80 or rows<24: raise SystemExit('Need terminal at least 80 x 24; enlarge for more peers')
        fd=sys.stdin.fileno(); saved=termios.tcgetattr(fd)
        try:
            tty.setraw(fd); sys.stdout.write('\033[2J\033[?25l')
            while True:
                if select.select([sys.stdin],[],[],0)[0]:
                    k=os.read(fd,1)
                    if k in (b'q',b'\x03'): break
                    if self.a.mode=='client':
                        if k==b'w': self.y=max(0,self.y-1)
                        if k==b's': self.y=min(H-1,self.y+1)
                        if k==b'a': self.x=max(0,self.x-1)
                        if k==b'd': self.x=min(W-1,self.x+1)
                        if k in [bytes([n]) for n in range(49,57)]: self.color=int(k)-1
                        if k==b' ' and self.ready and self.host in self.t.peers(): self.t.send(self.host,b'\x01D'+bytes([self.x,self.y,self.color]))
                m=self.t.recv(.05)
                if m: self.message(*m)
                self.render()
                if self.host is not None and self.host not in self.t.peers(): break
        finally:
            termios.tcsetattr(fd,termios.TCSADRAIN,saved); sys.stdout.write('\033[0m\033[?25h\033[2J\033[H'); sys.stdout.flush()
            try:
                if self.host in self.t.peers():
                    self.t.send(self.host,b'\x01L')
                    for _ in range(10): self.t.recv(.05)
            finally: self.t.close()
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['host','client']); p.add_argument('--host',default='127.0.0.1'); p.add_argument('--port',type=int,default=42000); Canvas(p.parse_args()).run()
