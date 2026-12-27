"""Procedural plants, all in metres. Every generator returns (V, F, tint, slot) lists that
write_plant() turns into one mesh with leaf / bark / flower material slots."""
import numpy as np, math
from .geom import unit, make_mesh
pi = math.pi

class Plant:
    def __init__(s): s.p = []
    def add(s, V, F, slot, tint=1.):
        V = np.asarray(V,float).reshape(-1,3); s.p.append((V, np.asarray(F,int).reshape(-1,4), slot, np.broadcast_to(np.asarray(tint,float), (len(V),)).copy()))
    def cards(s, C, D, U, L, W, slot=0, tint=1., fold=0.):
        """Leaf quads (kites) at base points C along D, width direction U."""
        C, D, U = np.asarray(C,float), unit(D), np.asarray(U,float); U = unit(U - D*(U*D).sum(-1,keepdims=True)); n = len(C)
        L = np.broadcast_to(np.asarray(L,float),(n,))[:,None]; W = np.broadcast_to(np.asarray(W,float),(n,))[:,None]; N = np.cross(D,U)
        V = np.stack([C, C+D*L*.45+U*W/2+N*fold*W, C+D*L, C+D*L*.45-U*W/2+N*fold*W], 1).reshape(-1,3)
        t = np.repeat(np.broadcast_to(np.asarray(tint,float),(n,)),4); s.add(V, np.arange(n*4).reshape(-1,4), slot, t)
    def tube(s, P, r, n=6, slot=1, tint=1.):
        P = np.asarray(P,float); T = unit(np.gradient(P,axis=0)); ref = np.where(np.abs(T[:,2:3])>.9,[[1.,0,0]],[[0,0,1.]])
        A = unit(np.cross(T,ref)); B = np.cross(T,A); a = np.linspace(0,2*pi,n,endpoint=False); r = np.broadcast_to(np.asarray(r,float),(len(P),))[:,None,None]
        V = (P[:,None]+r*(np.cos(a)[None,:,None]*A[:,None]+np.sin(a)[None,:,None]*B[:,None])).reshape(-1,3)
        i,j = np.meshgrid(np.arange(len(P)-1),np.arange(n),indexing='ij'); k=(j+1)%n
        s.add(V, np.stack([i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],-1).reshape(-1,4), slot, tint)
    def write(s, name, mats):
        V,F,M,T,o = [],[],[],[],0
        for v,f,m,t in s.p: V.append(v);F.append(f+o);M.append(np.full(len(f),m));T.append(t);o+=len(v)
        T = np.concatenate(T); me = make_mesh(name, np.vstack(V), np.vstack(F), col=np.stack([T,T,T,np.ones_like(T)],1))
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', np.concatenate(M).astype(np.int32)); me.update(); return me

def ball(r, n): v = unit(r.normal(size=(n,3))); return v

def broadleaf(seed, h=16., spread=6.5, n=26000, leaf=.34):
    r = np.random.default_rng(seed); p = Plant(); blobs = []
    trunk = np.array([[0,0,-.3],[.05,.02,h*.18],[.1*r.normal(),.1*r.normal(),h*.36],[.4*r.normal(),.4*r.normal(),h*.62]]); p.tube(trunk, [h*.03,h*.022,h*.017,h*.008], 8)
    for i in range(26):
        a = r.uniform(0,2*pi); q = r.uniform(.28,.97); z = h*(.30+.62*q); rad = spread*math.sqrt(max(.08,1-((q-.42)/.62)**2))*r.uniform(.45,.85)
        c = np.array([math.cos(a)*rad, math.sin(a)*rad, z]); b = trunk[1]+(trunk[3]-trunk[1])*r.uniform(.1,1)
        p.tube([b,(b+c)/2+[0,0,-.4],c],[h*.009,h*.006,.03],5); blobs.append((c, r.uniform(.20,.32)*spread))
    blobs.append((np.array([0,0,h*.86]), .34*spread)); blobs.append((np.array([0,0,h*.62]), .42*spread))
    m = n//len(blobs)
    for c, s in blobs:
        d = ball(r,m); d[:,2] = np.abs(d[:,2])*np.where(r.random(m)<.72,1,-1); q = r.uniform(.55,1.,m)**.6
        P = c + d*s*q[:,None]*[1,1,.72] + r.normal(size=(m,3))*.12
        L = unit(d*.5+r.normal(size=(m,3))*.6+[0,0,-.35]); p.cards(P,L,r.normal(size=(m,3)),leaf*r.uniform(.7,1.3,m),leaf*.7,0,.55+.55*q*(0.6+.4*(d[:,2]>0))*r.uniform(.8,1.2,m))
    return p

def conifer(seed, h=19., w=4.2):
    r = np.random.default_rng(seed); p = Plant(); p.tube([[0,0,-.3],[0,0,h*.5],[0,0,h*.98]],[h*.018,h*.011,.02],7)
    C,D,T = [],[],[]
    for z in np.arange(h*.07, h*.985, .42):
        q = 1-z/h; k = int(6+9*q)
        for a in np.linspace(0,2*pi,k,endpoint=False)+r.uniform(0,6):
            L = w*(q**.8)*r.uniform(.72,1.12)+.25; u = np.array([math.cos(a),math.sin(a),0]); s = np.linspace(.12,1,max(4,int(L/.20)))
            P = np.array([0,0,z])+u*(s*L)[:,None]+np.array([0,0,1])*((-.42*s+.30*s**2.6)*L*.62)[:,None]
            for sg in (-1,0,1):
                n = len(s); d = u+np.array([-u[1],u[0],0])*sg*.95+r.normal(size=(n,3))*.16+[0,0,-.18]; C.append(P); D.append(d); T.append(.45+.6*s*r.uniform(.8,1.2,n))
    C,D,T = map(np.concatenate,(C,D,T)); n = len(C); p.cards(C,D,r.normal(size=(n,3))*.35+[0,0,1.],r.uniform(.34,.62,n),.17,0,T)
    p.cards(C,D+r.normal(size=(n,3))*.35,r.normal(size=(n,3)),r.uniform(.28,.5,n),.13,0,T*.85); return p

def weeping(seed, h=6.5, w=5.):
    r = np.random.default_rng(seed); p = Plant(); p.tube([[0,0,-.2],[.1,0,1.4],[0,.1,h*.62]],[.27,.2,.13],8)
    for i in range(330):
        a = r.uniform(0,2*pi); q = math.sqrt(r.uniform(.02,1)); top = np.array([math.cos(a)*w*q*.72, math.sin(a)*w*q*.72, h*(1-.30*q*q)+r.normal()*.15]); u = np.array([math.cos(a),math.sin(a),0])
        end = r.uniform(.25,1.5) if q > .55 else h*r.uniform(.45,.7); s = np.linspace(0,1,26)
        P = top+u*(w*.32*np.sin(s*pi/2)*q)[:,None]; P[:,2] = top[2]+(end-top[2])*s**1.6
        if i % 6 == 0: p.tube([[0,.1,h*.55],top*[.5,.5,1]+[0,0,-.1],top],[.07,.04,.015],5)
        for k in range(3): n=26; p.cards(P+r.normal(size=(n,3))*.07, r.normal(size=(n,3))*.6+[0,0,-1.1]+u*.3, r.normal(size=(n,3)), r.uniform(.16,.3,n), .10, 0, (.6+.45*q)*r.uniform(.75,1.2,n))
    return p

def shrub(seed, w=1.2, h=1., n=3500, leaf=.12, flower=0.):
    r = np.random.default_rng(seed); p = Plant(); d = ball(r,n); d[:,2]=np.abs(d[:,2])*np.where(r.random(n)<.85,1,-.4); q = r.uniform(.5,1,n)**.5
    P = d*q[:,None]*[w/2,w/2,h*.62]+[0,0,h*.36]; D = d+r.normal(size=(n,3))*.5; p.cards(P,D,r.normal(size=(n,3)),leaf*r.uniform(.7,1.3,n),leaf*.45,0,.5+.6*q*r.uniform(.8,1.2,n))
    if flower:
        m = int(n*flower); i = r.choice(n,m,False); p.cards(P[i]+d[i]*.05,D[i],r.normal(size=(m,3)),leaf*1.1,leaf*1.0,2,r.uniform(.7,1.2,m))
    return p

def hedge(seed, L=3., w=1.7, h=1.5, n=9000):
    r = np.random.default_rng(seed); p = Plant(); f = r.random(n); P = np.stack([r.uniform(-L/2,L/2,n), r.uniform(-w/2,w/2,n), r.uniform(0,h,n)],1); N = np.zeros((n,3))
    a = f<.36; b=(f>=.36)&(f<.68); c=f>=.68; P[a,2]=h; N[a]=[0,0,1]; P[b,1]=-w/2; N[b]=[0,-1,0]; P[c,1]=w/2; N[c]=[0,1,0]
    P += N*r.normal(0,.05,n)[:,None]; p.cards(P,N*.7+r.normal(size=(n,3))*.6,r.normal(size=(n,3)),r.uniform(.07,.13,n),.05,0,r.uniform(.6,1.15,n))
    x0,x1,y0,y1=-L/2,L/2,-w/2+.07,w/2-.07; V=[(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0),(x0,y0,h-.06),(x1,y0,h-.06),(x1,y1,h-.06),(x0,y1,h-.06)]
    p.add(V,[(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],0,.3); return p

def hedge_block(seed, L, w, h, per=640, leaf=1.):
    """Clipped hedge with leaves on all five faces (metres); per = leaves per square metre."""
    r = np.random.default_rng(seed); p = Plant()
    for A, o, a, b, N in ((L*w,(0,0,h),(L,0,0),(0,w,0),(0,0,1)), (L*h,(0,-w/2,h/2),(L,0,0),(0,0,h),(0,-1,0)), (L*h,(0,w/2,h/2),(L,0,0),(0,0,h),(0,1,0)), (w*h,(-L/2,0,h/2),(0,w,0),(0,0,h),(-1,0,0)), (w*h,(L/2,0,h/2),(0,w,0),(0,0,h),(1,0,0))):
        n = max(8, int(A*per)); N = np.array(N, float); P = np.array(o, float)+r.uniform(-.5,.5,n)[:,None]*np.array(a, float)+r.uniform(-.5,.5,n)[:,None]*np.array(b, float)+N*r.normal(0,.045,n)[:,None]
        P[:,2] = np.maximum(P[:,2], .02); p.cards(P, N*.7+r.normal(size=(n,3))*.6, r.normal(size=(n,3)), leaf*r.uniform(.07,.13,n), leaf*.055, 0, r.uniform(.6,1.15,n)*(.75+.25*P[:,2]/h))
    e = .06; x, y = L/2-e, w/2-e; V = [(-x,-y,0),(x,-y,0),(x,y,0),(-x,y,0),(-x,-y,h-e),(x,-y,h-e),(x,y,h-e),(-x,y,h-e)]
    p.add(V,[(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],0,.42); return p

def cone(seed, h=1.9, w=.95, n=3000):
    """Clipped conical evergreen."""
    r = np.random.default_rng(seed); p = Plant(); p.tube([[0,0,0],[0,0,h*.5],[0,0,h*.9]], [.05,.04,.015], 6); q = 1-np.sqrt(r.random(n)); a = r.uniform(0,2*pi,n); u = np.stack([np.cos(a),np.sin(a),np.zeros(n)],1); rad = w/2*(1-q)**.85*np.minimum(1,(q+.04)*9)**.5
    P = u*(rad*r.uniform(.72,1.05,n))[:,None]+np.array([0,0,1])*(.12+q*(h-.12))[:,None]; p.cards(P, u+r.normal(size=(n,3))*.45+[0,0,.5], r.normal(size=(n,3)), r.uniform(.07,.14,n), .045, 0, r.uniform(.55,1.1,n)); return p

def platters(seed, R=2.4, n=6):
    """Victoria water-lily: rimmed platters up to six feet across, with a few white or pink flowers."""
    r = np.random.default_rng(seed); p = Plant(); done = []
    for _ in range(400):
        if len(done) >= n: break
        a, q = r.uniform(0,2*pi), math.sqrt(r.random())*R; s = r.uniform(.50,.92); c = (math.cos(a)*q, math.sin(a)*q)
        if any(math.hypot(c[0]-d[0],c[1]-d[1]) < s+d[2]+.06 for d in done): continue
        done.append((*c,s)); m = 36; t = np.linspace(0,2*pi,m+1); wob = 1+.012*np.sin(5*t+a); rows = [(0,.02,.95),(.35,.022,1.),(.70,.02,1.02),(.965,.02,1.05),(1.0,.05,.80),(1.015,.14*s**.5,.72)]
        V = [(c[0]+s*k*w*math.cos(x), c[1]+s*k*w*math.sin(x), z) for k,z,_ in rows for x,w in zip(t,wob)]; F = [(i*(m+1)+j,(i+1)*(m+1)+j,(i+1)*(m+1)+j+1,i*(m+1)+j+1) for i in range(3) for j in range(m)]; G = [(i*(m+1)+j,(i+1)*(m+1)+j,(i+1)*(m+1)+j+1,i*(m+1)+j+1) for i in (3,4) for j in range(m)]
        T = np.repeat([k[2] for k in rows], m+1)*r.uniform(.85,1.12); p.add(V,F,0,T); p.add(V,G,1,T)
        for k in range(12):                                      # ribs that quilt the leaf
            x = 2*pi*k/12+a; o = np.array([c[0],c[1],.024]); u = np.array([math.cos(x),math.sin(x),0]); v = np.array([-u[1],u[0],0])*.006; p.add([o-v,o+u*s*.95-v*.6,o+u*s*.95+v*.6,o+v],[(0,1,2,3)],0,.62)
    for i in range(3): a, q = r.uniform(0,2*pi), R*r.uniform(.5,1.05); bloom(p,(math.cos(a)*q,math.sin(a)*q,.10),.16,r,2,((7,.35,1.),(9,.8,1.),(9,1.25,.95)),.40)
    return p

def grass_clump(seed, h=1.5, rad=.7, n=420, w=.02):
    r = np.random.default_rng(seed); p = Plant(); a=r.uniform(0,2*pi,n); q=np.sqrt(r.random(n))*rad; B=np.stack([np.cos(a)*q,np.sin(a)*q,np.zeros(n)],1); H=h*r.uniform(.55,1.1,n)
    lean=np.stack([np.cos(a),np.sin(a),np.zeros(n)],1)*(q/rad*.35+.08)[:,None]+r.normal(size=(n,3))*[.12,.12,0]; U=unit(r.normal(size=(n,3))*[1,1,0]); k=5
    s=np.linspace(0,1,k+1); P=B[:,None]+lean[:,None]*(s[None,:,None]**1.8*H[:,None,None])+np.array([0,0,1])*(H[:,None]*(s-.16*s**3))[:,:,None]; W=(w*(1-.93*s**2))[None,:,None]*U[:,None]
    V=np.stack([P-W/2*1.6,P+W/2*1.6],2).reshape(-1,3); i,j=np.meshgrid(np.arange(n),np.arange(k),indexing='ij'); o=(i*(k+1)+j)*2; F=np.stack([o,o+1,o+3,o+2],-1).reshape(-1,4)
    p.add(V,F,0,np.repeat(np.tile(.45+.65*s,n),2)*np.repeat(r.uniform(.8,1.15,n),2*(k+1))); return p

def turf(seed, size=2., n=5200, h=.055):
    r=np.random.default_rng(seed); p=Plant(); B=np.stack([r.uniform(-size/2,size/2,n),r.uniform(-size/2,size/2,n),np.zeros(n)],1); p.cards(B,r.normal(size=(n,3))*[.35,.35,0]+[0,0,1],r.normal(size=(n,3)),h*r.uniform(.6,1.4,n),.011,0,r.uniform(.65,1.25,n)); return p

def frond(p, base, u, L, droop, n=34, lw=.42, up=.9, r=None, tint=1., width=.045):
    """Pinnate palm leaf: arching rachis with two rows of leaflets."""
    s=np.linspace(0,1,14); u=unit(u); P=base+u*(L*np.sin(s*1.35)/1.2)[:,None]*[1,1,0]+np.array([0,0,1])*(L*(up*s-droop*s**2.1))[:,None]; p.tube(P,np.linspace(.035,.006,14)*L/3,4,0,tint*.9)
    t=np.linspace(.14,.99,n); Q=np.stack([np.interp(t,s,P[:,i]) for i in range(3)],1); T=unit(np.stack([np.interp(t,s,np.gradient(P[:,i])) for i in range(3)],1)); S=unit(np.cross(T,[0,0,1.])); ll=lw*L*np.sin(np.clip(t*2.7+.35,0,pi))**.6*.55
    for g in (-1,1): D=S*g+T*.55+[0,0,-.28]; p.cards(Q,D+r.normal(size=D.shape)*.07,T,ll,width*L/3,0,tint*r.uniform(.75,1.15,n))

def palm(seed, h=12., L=3.6, k=22, trunk=.17):
    r=np.random.default_rng(seed); p=Plant(); b=r.normal(size=2)*.03*h; s=np.linspace(0,1,40); P=np.stack([b[0]*s**2,b[1]*s**2,h*s],1); p.tube(P,trunk*(1.15-.35*s)+np.where(np.arange(40)%2,.012,0),9)
    for i in range(k):
        a=i*2.39996; q=i/k; frond(p,P[-1],np.array([math.cos(a),math.sin(a),0]),L*r.uniform(.85,1.1),.35+1.0*q,38,.42,1.25-.95*q,r,.75+.4*(1-q))
    return p

def fanpalm(seed, h=7., k=26, L=1.7):
    r=np.random.default_rng(seed); p=Plant(); p.tube([[0,0,0],[.05,0,h*.5],[0,.05,h]],[.2,.17,.15],9)
    for i in range(k):
        a=i*2.4; q=i/k; u=np.array([math.cos(a)*math.cos(1.35-1.9*q),math.sin(a)*math.cos(1.35-1.9*q),math.sin(1.35-1.9*q)]); c=np.array([0,0,h])+u*L; p.tube([[0,0,h],c],[.02,.012],4,0); s=unit(np.cross(u,[0,0,1.])); n=24; t=np.linspace(-2.1,2.1,n)
        D=np.cos(t)[:,None]*u+np.sin(t)[:,None]*s+[0,0,-.12]; p.cards(np.repeat(c[None],n,0),D,np.cross(D,np.cross(u,s)),L*.75,.12,0,r.uniform(.75,1.15,n))
    return p

def banana(seed, h=2.8, k=9):
    r=np.random.default_rng(seed); p=Plant(); p.tube([[0,0,0],[0,0,h*.6]],[.13,.08],8,0,.8)
    for i in range(k):
        a=i*2.4+r.uniform(0,.5); u=np.array([math.cos(a),math.sin(a),0]); s=np.linspace(0,1,10); L=h*r.uniform(.6,.85); P=np.array([0,0,h*.55])+u*(L*.75*s**1.3)[:,None]+np.array([0,0,1])*(L*(1.15*s-.75*s**2.4))[:,None]; W=np.sin(np.clip(s*pi,0.05,pi-.02))**.55*L*.13; S=np.array([-u[1],u[0],0])
        V=np.stack([P-S*W[:,None]+[0,0,.04],P,P+S*W[:,None]+[0,0,.04]],1).reshape(-1,3); F=[(j*3+c,j*3+c+1,j*3+c+4,j*3+c+3) for j in range(9) for c in (0,1)]; p.add(V,F,0,np.repeat(r.uniform(.8,1.15),30))
    return p

def treefern(seed, h=3.):
    r=np.random.default_rng(seed); p=Plant(); p.tube([[0,0,0],[0,0,h]],[.14,.1],8)
    for i in range(18): a=i*2.4; frond(p,np.array([0,0,h]),np.array([math.cos(a),math.sin(a),0]),1.9*r.uniform(.85,1.1),.75,30,.5,.75,r,1.05,.09)
    return p

def disc(p, c, R, slot, tint, r, notch=True, cup=0., tilt=0., n=16):
    a0=r.uniform(0,2*pi); a=a0+np.linspace(.14 if notch else 0,2*pi-(.14 if notch else 0),n+1); ti=np.array([math.cos(a0),math.sin(a0)])*tilt
    V=[]; 
    for q in (0,.55,1.): V+= [(c[0]+R*q*math.cos(x),c[1]+R*q*math.sin(x),c[2]+cup*R*q*q+R*q*(math.cos(x)*ti[0]+math.sin(x)*ti[1])+(cup*R*.12*math.sin(5*x)*q)) for x in a]
    m=n+1; F=[(k*m+i,(k+1)*m+i,(k+1)*m+i+1,k*m+i+1) for k in (0,1) for i in range(n)]; p.add(V,F,slot,np.concatenate([np.full(m,tint*.85),np.full(m,tint),np.full(m,tint*1.1)]))

def bloom(p, c, R, r, slot=2, layers=((7,.25,1.),(8,.62,.95),(8,1.05,.8)), wid=.52):
    for k,(n,op,l) in enumerate(layers):
        for i in range(n):
            a=2*pi*(i+.5*(k%2))/n+r.normal()*.06; u=np.array([math.cos(a),math.sin(a),0]); S=np.array([-u[1],u[0],0]); s=np.linspace(0,1,7); el=op*(1-.25*s); P=np.asarray(c)+u*(R*l*np.sin(el)*s)[:,None]+np.array([0,0,1])*(R*l*np.cos(el)*s)[:,None]; W=R*wid*np.sin(np.clip(s*2.75+.2,0,pi))**.8*.5
            V=np.stack([P-S*W[:,None]+u*(W*.2)[:,None]*-1,P,P+S*W[:,None]-u*(W*.2)[:,None]],1).reshape(-1,3); F=[(j*3+q,j*3+q+1,j*3+q+4,j*3+q+3) for j in range(6) for q in (0,1)]; p.add(V,F,slot,np.repeat(s,3))
    n=26; d=ball(r,n)*[1,1,.4]+[0,0,.7]; p.cards(np.repeat(np.asarray(c,float)[None],n,0),d,r.normal(size=(n,3)),R*.3,R*.06,3,1.)

def lilies(seed, R=1.7, n=46, flowers=4):
    r=np.random.default_rng(seed); p=Plant(); done=[]
    for _ in range(n*12):
        if len(done)>=n: break
        a,q=r.uniform(0,2*pi),math.sqrt(r.random())*R; s=r.uniform(.11,.2); c=(math.cos(a)*q,math.sin(a)*q)
        if all(math.hypot(c[0]-d[0],c[1]-d[1])>(s+d[2])*.82 for d in done): done.append((*c,s)); disc(p,(*c,.012+.006*len(done)%.018),s,0,r.uniform(.75,1.2),r)
    for i in range(flowers): a,q=r.uniform(0,2*pi),r.uniform(.2,.9)*R; bloom(p,(math.cos(a)*q,math.sin(a)*q,.05),.13,r,2,((6,.3,1.),(8,.75,1.),(8,1.2,.95)),.34)
    return p

def lotus(seed, R=1.3, n=26, flowers=5, h=1.05):
    r=np.random.default_rng(seed); p=Plant()
    for i in range(n):
        a,q=r.uniform(0,2*pi),math.sqrt(r.random())*R; z=h*r.uniform(.35,.95); c=np.array([math.cos(a)*q,math.sin(a)*q,z]); p.tube([[c[0]*.9,c[1]*.9,-.2],c],[.012,.009],5,0,.8); disc(p,c,r.uniform(.2,.36),0,r.uniform(.85,1.2),r,False,.32,r.uniform(0,.3),20)
    for i in range(flowers):
        a,q=r.uniform(0,2*pi),r.uniform(.1,.95)*R; z=h*r.uniform(1.0,1.45); c=np.array([math.cos(a)*q,math.sin(a)*q,z]); p.tube([[c[0]*.9,c[1]*.9,-.2],c],[.012,.01],5,0,.9)
        if i%4==3: 
            t=np.linspace(0,2*pi,13); V=[(c[0]+w*math.cos(x),c[1]+w*math.sin(x),c[2]+zz) for w,zz in ((.01,0),(.055,.08),(.0,.085)) for x in t]; p.add(V,[(k*13+j,k*13+j+1,(k+1)*13+j+1,(k+1)*13+j) for k in (0,1) for j in range(12)],0,1.3)
        else: bloom(p,c,r.uniform(.15,.2),r)
    return p
