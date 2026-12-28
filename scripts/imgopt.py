"""リアクション画像の規格化と可逆圧縮（標準ライブラリのみ）
使い方: python3 -I imgopt.py <入力フォルダ> <出力フォルダ>"""
import sys,os,glob,struct,zlib,math
SIZE,CONTENT=128,120
FIT={'nope.png','question.png'}   # 絵柄の長辺を CONTENT に合わせる画像

# ---------- PNG ----------
def png_read(p):
    b=open(p,'rb').read(); i=8; z=b''; pal=tr=None
    while i<len(b):
        n,t=struct.unpack('>I4s',b[i:i+8]); d=b[i+8:i+8+n]; i+=12+n
        if t==b'IHDR': w,h,bd,ct,_,_,il=struct.unpack('>IIBBBBB',d)
        elif t==b'PLTE': pal=d
        elif t==b'tRNS': tr=d
        elif t==b'IDAT': z+=d
    if il or (ct!=3 and bd!=8): raise SystemExit(f'未対応の PNG: {p}')
    ch={0:1,2:3,3:1,4:2,6:4}[ct]; bp=max(1,ch*bd//8); st=(w*ch*bd+7)//8; raw=zlib.decompress(z); prev=bytearray(st); k=0; px=[]
    for _ in range(h):
        f=raw[k]; r=bytearray(raw[k+1:k+1+st]); k+=1+st
        for x in range(st):
            a=r[x-bp] if x>=bp else 0; u=prev[x]; c=prev[x-bp] if x>=bp else 0
            if f==1:v=a
            elif f==2:v=u
            elif f==3:v=(a+u)//2
            elif f==4:
                q=a+u-c; A,B,C=abs(q-a),abs(q-u),abs(q-c); v=a if A<=B and A<=C else u if B<=C else c
            else:v=0
            r[x]=(r[x]+v)&255
        prev=r
        for x in range(w):
            if ct==3:
                v=(r[x*bd//8]>>(8-bd-(x*bd)%8))&((1<<bd)-1); px.append((*pal[3*v:3*v+3],tr[v] if tr and v<len(tr) else 255))
            elif ct==6: px.append(tuple(r[4*x:4*x+4]))
            elif ct==2: px.append((*r[3*x:3*x+3],255))
            elif ct==4: px.append((r[2*x],)*3+(r[2*x+1],))
            else: px.append((r[x],)*3+(255,))
    return w,h,px
def filt(rows,bp,mode):
    out=bytearray(); prev=bytearray(len(rows[0]))
    for r in rows:
        best=None
        for f in (range(5) if mode==5 else [mode]):
            o=bytearray(len(r))
            for x in range(len(r)):
                a=r[x-bp] if x>=bp else 0; u=prev[x]; c=prev[x-bp] if x>=bp else 0
                if f==0:v=0
                elif f==1:v=a
                elif f==2:v=u
                elif f==3:v=(a+u)//2
                else:
                    q=a+u-c; A,B,C=abs(q-a),abs(q-u),abs(q-c); v=a if A<=B and A<=C else u if B<=C else c
                o[x]=(r[x]-v)&255
            s=sum(min(v,256-v) for v in o)
            if best is None or s<best[0]: best=(s,f,o)
        out.append(best[1]); out+=best[2]; prev=r
    return bytes(out)
def squeeze(raw):
    best=None
    for ml in (8,9):
        for stg in range(4):
            for wb in (15,14,13):
                c=zlib.compressobj(9,8,wb,ml,stg); d=c.compress(raw)+c.flush()
                if best is None or len(d)<len(best): best=d
    return best
def chunk(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
def png_write(p,w,h,px):
    px=[q if q[3] else (0,0,0,0) for q in px]; cand=[]
    cols={}
    for q in px: cols[q]=cols.get(q,0)+1
    if len(cols)<=256:
        orders=[sorted(cols,key=lambda c:(c[3]==255,-cols[c])),sorted(cols,key=lambda c:(c[3]==255,c[3],c[0]*3+c[1]*6+c[2])),sorted(cols,key=lambda c:(c[3]==255,c[0],c[1],c[2],c[3]))]
        bd=next(b for b in (1,2,4,8) if len(cols)<=1<<b)
        for o in orders:
            ix={c:i for i,c in enumerate(o)}; rows=[]
            for y in range(h):
                r=bytearray((w*bd+7)//8)
                for x in range(w): r[x*bd//8]|=ix[px[y*w+x]]<<(8-bd-(x*bd)%8)
                rows.append(r)
            tr=bytes(c[3] for c in o if c[3]<255); head=chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,bd,3,0,0,0))+chunk(b'PLTE',b''.join(bytes(c[:3]) for c in o))+(chunk(b'tRNS',tr) if tr else b'')
            for m in range(6): cand.append(head+chunk(b'IDAT',squeeze(filt(rows,1,m))))
    else:
        rows=[bytearray(v for q in px[y*w:y*w+w] for v in q) for y in range(h)]; head=chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))
        for m in range(6): cand.append(head+chunk(b'IDAT',squeeze(filt(rows,4,m))))
    open(p,'wb').write(b'\x89PNG\r\n\x1a\n'+min(cand,key=len)+chunk(b'IEND',b''))
def bbox(w,h,px):
    xs=[i%w for i,q in enumerate(px) if q[3]]; ys=[i//w for i,q in enumerate(px) if q[3]]; return min(xs),min(ys),max(xs)+1,max(ys)+1
def fit(w,h,px):
    x0,y0,x1,y1=bbox(w,h,px); s=CONTENT/max(x1-x0,y1-y0); cx,cy=(x0+x1)/2,(y0+y1)/2; sup=3*max(1,1/s); k=min(1,s)
    L=lambda t:1. if t==0 else 0. if abs(t)>=3 else 3*math.sin(math.pi*t)*math.sin(math.pi*t/3)/(math.pi*t)**2
    def axis(c,n):
        W=[]
        for o in range(SIZE):
            m=(o+.5-SIZE/2)/s+c; e=[(i,L((i+.5-m)*k)) for i in range(math.floor(m-sup),math.ceil(m+sup)+1)]; t=sum(v for _,v in e); W.append([(i,v/t) for i,v in e if 0<=i<n and v])
        return W
    P=[(q[0]*q[3],q[1]*q[3],q[2]*q[3],q[3]) for q in px]; X,Y=axis(cx,w),axis(cy,h)
    T=[[[sum(P[y*w+i][c]*v for i,v in e) for c in range(4)] for e in X] for y in range(h)]
    bx=[round(SIZE/2+(v-c)*s) for v,c in ((x0,cx),(x1,cx),(y0,cy),(y1,cy))]; o=[]
    for y,e in enumerate(Y):
        for x in range(SIZE):
            v=[sum(T[i][x][c]*u for i,u in e) for c in range(4)]; a=min(255,max(0,round(v[3])))
            if a<2 or not(bx[0]<=x<bx[1] and bx[2]<=y<bx[3]): o.append((0,0,0,0))
            else: o.append((*(min(255,max(0,round(v[c]/v[3]))) for c in range(3)),a))
    return SIZE,SIZE,o

def palette(px,n=256,it=12):
    """大きさを変えた画像を、元と同じパレット形式（256 色以内）に戻す"""
    P=lambda q:(q[0]*q[3]/255,q[1]*q[3]/255,q[2]*q[3]/255,q[3]); cs={}
    for q in px:
        if q[3]: cs[q]=cs.get(q,0)+1
    if len(cs)<n: return px,0
    D=lambda a,b:sum((x-y)**2 for x,y in zip(a,b)); K=[(P(c),k,c) for c,k in cs.items()]; C=[max(K,key=lambda t:t[1])[0]]
    d=[D(k[0],C[0]) for k in K]                       # 離れた色から順に代表色を選ぶ
    while len(C)<n-1:
        j=max(range(len(K)),key=d.__getitem__); C.append(K[j][0]); d=[min(v,D(k[0],C[-1])) for v,k in zip(d,K)]
    for _ in range(it):
        g=[[0]*5 for _ in C]
        for p,k,_c in K:
            t=g[min(range(len(C)),key=lambda i:D(p,C[i]))]
            for z in range(4): t[z]+=p[z]*k
            t[4]+=k
        C=[tuple(v/t[4] for v in t[:4]) if t[4] else c for t,c in zip(g,C)]
    R=[]
    for c in C:
        a=min(255,max(1,round(c[3]))); R.append((*(min(255,max(0,round(v*255/c[3]))) for v in c[:3]),a))
    m={c:min(R,key=lambda r:D(p,P(r))) for p,_k,c in K}
    err=max(max(abs(x-y) for x,y in zip(P(c),P(r))) for c,r in m.items())
    return [m[q] if q[3] else (0,0,0,0) for q in px],err

# ---------- GIF ----------
def lzw_dec(mc,data):
    clr,end=1<<mc,(1<<mc)+1; out=[]; sz=mc+1; tab=[(i,) for i in range(clr)]+[(),()]; prev=None; acc=n=0
    for b in data:
        acc|=b<<n; n+=8
        while n>=sz:
            c=acc&((1<<sz)-1); acc>>=sz; n-=sz
            if c==clr: tab=tab[:clr+2]; sz=mc+1; prev=None; continue
            if c==end: return out
            if prev is None: e=tab[c]
            else:
                e=tab[c] if c<len(tab) else prev+(prev[0],)
                if len(tab)<4096: tab.append(prev+(e[0],))
            out.extend(e); prev=e
            if len(tab)==1<<sz and sz<12: sz+=1
    return out
def lzw_enc(mc,ix,defer):
    clr,end=1<<mc,(1<<mc)+1; out=bytearray(); acc=n=0; sz=mc+1
    def put(c):
        nonlocal acc,n
        acc|=c<<n; n+=sz
        while n>=8: out.append(acc&255); acc>>=8; n-=8
    put(clr); tab={}; nxt=clr+2; cur=ix[0]
    for v in ix[1:]:
        c=tab.get((cur,v))
        if c is not None: cur=c; continue
        put(cur)
        if nxt<4096:
            tab[(cur,v)]=nxt
            if nxt==1<<sz and sz<12: sz+=1
            nxt+=1
        elif not defer: put(clr); tab={}; nxt=clr+2; sz=mc+1
        cur=v
    put(cur)
    if nxt<4096 and nxt==1<<sz and sz<12: sz+=1
    put(end)
    if n: out.append(acc&255)
    return bytes(out)
def gif_read(p):
    b=open(p,'rb').read(); w,h,fl=struct.unpack('<HHB',b[6:11]); i=13; gp=None; loop=None; g=(0,0,None); cv=[None]*(w*h); fr=[]
    def pal(i,f): n=3*2**((f&7)+1); return [tuple(b[i+j:i+j+3]) for j in range(0,n,3)],i+n
    if fl&128: gp,i=pal(i,fl)
    while b[i]!=0x3b:
        if b[i]==0x21:
            t=b[i+1]
            if t==0xF9: f=b[i+3]; g=(struct.unpack('<H',b[i+4:i+6])[0],(f>>2)&7,b[i+6] if f&1 else None)
            if t==0xFF and b[i+3:i+14]==b'NETSCAPE2.0': loop=struct.unpack('<H',b[i+16:i+18])[0]
            i+=2
            while b[i]: i+=b[i]+1
            i+=1; continue
        x,y,W,H,f=struct.unpack('<HHHHB',b[i+1:i+10]); i+=10; lp=gp
        if f&128: lp,i=pal(i,f)
        mc=b[i]; i+=1; d=bytearray()
        while b[i]: d+=b[i+1:i+1+b[i]]; i+=b[i]+1
        i+=1; ix=lzw_dec(mc,d); assert len(ix)>=W*H
        order=[*range(0,H,8),*range(4,H,8),*range(2,H,4),*range(1,H,2)] if f&64 else range(H); keep=cv[:]
        for r,yy in enumerate(order):
            for xx in range(W):
                v=ix[r*W+xx]
                if v!=g[2] and x+xx<w and y+yy<h: cv[(y+yy)*w+x+xx]=lp[v]
        fr.append((g[0],tuple(cv)))
        if g[1]==2:
            for yy in range(y,min(h,y+H)):
                for xx in range(x,min(w,x+W)): cv[yy*w+xx]=None
        elif g[1]==3: cv=keep
        g=(0,0,None)
    return w,h,loop,fr
def box(w,h,m):
    I=[i for i,v in enumerate(m) if v]
    if not I: return 0,0,1,1
    xs=[i%w for i in I]; return min(xs),I[0]//w,max(xs)+1,I[-1]//w+1
def frame(w,bx,new,base,delay,disp):
    x0,y0,x1,y1=bx; I=[y*w+x for y in range(y0,y1) for x in range(x0,x1)]; best=None
    for skip in (False,True):              # True: 前のコマと同じ画素を透明にする
        q=[None if new[i] is None or (skip and new[i]==base[i]) else new[i] for i in I]; cs={}
        for c in q: cs[c]=cs.get(c,0)+1
        if len(cs)>256: continue
        for o in (sorted(cs,key=lambda c:-cs[c]),sorted(cs,key=lambda c:(c is None,c or ()))):
            m={c:k for k,c in enumerate(o)}; bits=max(1,(len(o)-1).bit_length()); mc=max(2,bits); t=m.get(None)
            pl=b''.join(bytes(c or (0,0,0)) for c in o).ljust(3<<bits,b'\0')
            for df in (False,True):
                z=lzw_enc(mc,[m[c] for c in q],df); z=b''.join(bytes([len(z[j:j+255])])+z[j:j+255] for j in range(0,len(z),255))+b'\0'
                d=b'\x21\xf9\x04'+struct.pack('<BHB',disp<<2|(t is not None),delay,t or 0)+b'\0'+struct.pack('<BHHHHB',0x2c,x0,y0,x1-x0,y1-y0,0x80|(bits-1))+pl+bytes([mc])+z
                if best is None or len(d)<len(best): best=d
    return best
def gif_write(p,w,h,loop,fr):
    N=len(fr); st={(): (0,b'')}; states=[(tuple([None]*(w*h)),b'')]   # (直前の下地, これまでのデータ)
    for k,(dl,new) in enumerate(fr):
        nx=fr[(k+1)%N][1] if k+1<N else None; res=[]
        for base,data in states:
            if any(b is not None and n is None for b,n in zip(base,new)): continue   # 消す必要があるのに消せない
            d=box(w,h,[a!=b for a,b in zip(new,base)])
            res.append((new,data+frame(w,d,new,base,dl,1)))
            # 次のコマの前に、消える画素を含む範囲を消す
            if nx is not None:
                e=box(w,h,[a!=b or (a is not None and c is None) for a,b,c in zip(new,base,nx)]); c2=list(new)
                for y in range(e[1],e[3]):
                    for x in range(e[0],e[2]): c2[y*w+x]=None
                res.append((tuple(c2),data+frame(w,e,new,base,dl,2)))
        by={}
        for s,d in res:
            if s not in by or len(d)<len(by[s]): by[s]=d
        states=list(by.items())
    data=min((d for _,d in states),key=len)
    ext=b'' if loop is None else b'\x21\xff\x0bNETSCAPE2.0\x03\x01'+struct.pack('<H',loop)+b'\0'
    open(p,'wb').write(b'GIF89a'+struct.pack('<HHBBB',w,h,0x70,0,0)+ext+data+b'\x3b')

def main(src,dst):
    os.makedirs(dst,exist_ok=True); A=B=0
    for p in sorted(glob.glob(src+'/*')):
        n=os.path.basename(p); q=os.path.join(dst,n); clean=lambda P:[c if c[3] else (0,0,0,0) for c in P]
        if n.endswith('.png') and b'acTL' in open(p,'rb').read(64): open(q,'wb').write(open(p,'rb').read()); print(f'-- {n:16} 動く PNG のため、そのまま写す'); continue
        if n.endswith('.png'):
            w,h,px=png_read(p)
            if n in FIT: w,h,px=fit(w,h,px); px,e=palette(px); print(f'   {n}: パレット化による色の差は最大 {e:.1f}/255')
            png_write(q,w,h,px); w2,h2,p2=png_read(q); ok=(w,h,clean(px))==(w2,h2,clean(p2)); info=f'{w2}x{h2} 絵柄 {bbox(w2,h2,p2)}'
        elif n.endswith('.gif'):
            g=gif_read(p); gif_write(q,*g); ok=gif_read(q)==g; info=f'{g[0]}x{g[1]} {len(g[3])}コマ'
        else: continue
        a,b=os.path.getsize(p),os.path.getsize(q)
        if n not in FIT and b>=a: open(q,'wb').write(open(p,'rb').read()); b=a; info+=' (元のまま)'
        A+=a; B+=b; print(f"{'OK' if ok else 'NG'} {n:16} {a:6} -> {b:6} ({(b-a)/a*100:+.0f}%) {info}{' 大きさ調整' if n in FIT else ''}",flush=True)
        if not ok: raise SystemExit('画素が一致しません')
    print('合計',A,'->',B)
if __name__=='__main__': main(*sys.argv[1:3])
