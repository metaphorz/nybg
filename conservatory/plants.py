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

def palm(seed, h=12., L=3.6, k=22, trunk=.17, lean=0., shaft=0., swell=0., stiff=0., width=.045):
    """Feather palm. lean: sideways sweep of the trunk (m); shaft: green crownshaft (m); swell: bulge of the trunk; stiff: fronds held straighter."""
    r=np.random.default_rng(seed); p=Plant(); b=r.normal(size=2)*.03*h+[lean,0]; s=np.linspace(0,1,40); P=np.stack([b[0]*s**2,b[1]*s**2,h*s],1); p.tube(P,trunk*(1.15-.35*s+swell*np.sin(np.clip(s*1.6,0,1)*pi)**2)+np.where(np.arange(40)%2,.012,0),9)
    if shaft: t=np.linspace(0,1,6); p.tube(P[-1]+np.array([0,0,1.])*(shaft*(t-.15))[:,None], trunk*np.array([.95,1.05,1.0,.85,.6,.3]), 9, 0, .62)
    top=P[-1]+[0,0,shaft*.8]
    for i in range(k):
        a=i*2.39996; q=i/k; frond(p,top,np.array([math.cos(a),math.sin(a),0]),L*r.uniform(.85,1.1),(.35+1.0*q)*(1-.55*stiff),38,.42,1.25-.95*q*(1-.3*stiff),r,.75+.4*(1-q),width)
    return p

def fanpalm(seed, h=7., k=26, L=1.7, trunk=.2, skirt=0.):
    """Fan palm. skirt: length (m) of the thatch of dead leaves hanging below the crown, as on Washingtonia."""
    r=np.random.default_rng(seed); p=Plant(); p.tube([[0,0,0],[.05,0,h*.5],[0,.05,h]],[trunk,trunk*.85,trunk*.75],9)
    if skirt:
        n=260; a=np.random.default_rng(seed+1).uniform(0,2*pi,n); z=h-np.random.default_rng(seed+2).uniform(0,skirt,n); u=np.stack([np.cos(a),np.sin(a),np.zeros(n)],1)
        p.cards(u*trunk*.8+np.array([0,0,1.])*z[:,None], u*.35+[0,0,-1.], np.cross(u,[0,0,1.]), L*.55, .16, 1, 1.5)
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

# ---------------------------------------------------------------- desert forms
def _profile(n=12, tip=.16):
    """Stations along a stem and the radius factor at each: parallel sides, then a domed tip."""
    s=np.concatenate([np.linspace(0,1-tip,n-5,endpoint=False), 1-tip*np.array([1.,.62,.32,.12,0.])]); return s, np.where(s<1-tip, 1., np.sqrt(np.maximum(1-((s-(1-tip))/tip)**2, .003)))

def ribbed(p, P, R, ribs=12, depth=.14, slot=0, tint=1.):
    """Fluted stem along the polyline P: ridges pale, furrows dark."""
    P=np.asarray(P,float); T=unit(np.gradient(P,axis=0)); A=[unit(np.cross(T[0],[1.,0,0] if abs(T[0,2])>.9 else [0,0,1.]))]
    for t in T[1:]: A.append(unit(A[-1]-t*(A[-1]@t)))                # carry the section along the stem without twisting it
    A=np.array(A); B=np.cross(T,A); n=ribs*4; a=np.linspace(0,2*pi,n,endpoint=False); f=1+depth*np.cos(ribs*a); R=np.broadcast_to(np.asarray(R,float),(len(P),))[:,None,None]
    V=(P[:,None]+R*f[None,:,None]*(np.cos(a)[None,:,None]*A[:,None]+np.sin(a)[None,:,None]*B[:,None])).reshape(-1,3)
    i,j=np.meshgrid(np.arange(len(P)-1),np.arange(n),indexing='ij'); k=(j+1)%n
    p.add(V, np.stack([i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j],-1).reshape(-1,4), slot, np.tile(tint*(.62+.52*(.5+.5*np.cos(ribs*a))),len(P)))

def columnar(seed, h=4., r=.17, ribs=12, arms=2, clump=1, depth=.14):
    """Column cactus. arms > 0: a saguaro-like trunk with upturned arms; clump > 1: organ-pipe stems from one base."""
    g=np.random.default_rng(seed); p=Plant()
    for c in range(clump):
        o=np.zeros(3) if clump==1 else np.array([*(g.normal(size=2)*r*1.6*math.sqrt(clump)),0.]); hh=h*(1 if clump==1 else g.uniform(.5,1.)); l=o[:2]*(.25 if clump>1 else 0); s,f=_profile(14,1.1*r/hh)
        P=o+np.stack([l[0]*s**1.5,l[1]*s**1.5,hh*s],1); ribbed(p,P,r*f*(1-.12*np.cos(s*3.)),ribs,depth,0,g.uniform(.9,1.1))
    for i in range(arms if clump==1 else 0):
        a=g.uniform(0,2*pi)+i*2.4; u=np.array([math.cos(a),math.sin(a),0]); z=h*g.uniform(.38,.62); d=r*g.uniform(3.2,4.6); up=h*g.uniform(.25,.42); t,fa=_profile(16,.8*r/(up+d)); t=t[:,None]
        Q=(1-t)**2*np.array([0,0,z])+2*t*(1-t)*(np.array([0,0,z-.05])+u*d*1.25)+t*t*(np.array([0,0,z+up])+u*d); ribbed(p,Q,r*.72*fa,ribs-2,depth,0,g.uniform(.9,1.1))
    return p

def barrel(seed, r=.3, h=.44, ribs=20):
    """Barrel cactus with a ring of yellow flowers at the crown."""
    g=np.random.default_rng(seed); p=Plant(); s=np.linspace(0,1,11); R=r*np.sin(np.clip(.25+s*2.75,0,pi))**.55; R[-1]=r*.06; ribbed(p,np.stack([s*0,s*0,h*s**.85],1),R,ribs,.11,0,1.)
    n=7; a=np.linspace(0,2*pi,n,endpoint=False)+g.uniform(0,1); u=np.stack([np.cos(a),np.sin(a),np.zeros(n)],1); p.cards(u*r*.22+[0,0,h*.99],u*.6+[0,0,1.],np.cross(u,[0,0,1.]),r*.34,r*.26,2,1.); return p

def _pad(p, c, u, v, L, W, tint):
    """One flat oval joint of a prickly pear, standing on c along u."""
    a=np.linspace(0,2*pi,15)[:-1]; nrm=np.cross(u,v); V=[]
    for q,b in ((0.,.06),(.6,.045),(1.,0.)): V+=[c+u*(L*.5-L*.5*q*math.cos(x)*(1-.12*math.cos(x)))+v*(W*.5*q*math.sin(x))+nrm*b*L for x in a]
    F=[(k*14+j,(k+1)*14+j,(k+1)*14+(j+1)%14,k*14+(j+1)%14) for k in (0,1) for j in range(14)]; p.add(V,F,0,np.concatenate([np.full(28,tint),np.full(14,tint*.8)]))

def opuntia(seed, n=22, L=.34, flowers=5):
    """Prickly pear: oval pads stacked edge on edge."""
    g=np.random.default_rng(seed); p=Plant(); pads=[]
    for i in range(n):
        if i<3: a=g.uniform(0,2*pi); c=np.array([math.cos(a),math.sin(a),0])*L*.35; u=unit(np.array([math.cos(a)*.3,math.sin(a)*.3,1.])); v=unit(np.cross(u,g.normal(size=3))); ln=L*g.uniform(1.,1.25)
        else:
            k=int(g.integers(len(pads))*g.uniform(.4,1)); pc,pu,pv,pl=pads[k]; t=g.uniform(-.9,.9); c=pc+pu*pl*(.93-.2*abs(t))+pv*pl*.36*t; u=unit(pu*math.cos(t*.9)+pv*math.sin(t*.9)+g.normal(size=3)*.22+[0,0,.25]); v=unit(np.cross(u,np.cross(pu,pv)+g.normal(size=3)*.6)); ln=L*g.uniform(.7,1.05)
        pads.append((c,u,v,ln)); _pad(p,c,u,v,ln,ln*.72,g.uniform(.85,1.15))
    for c,u,v,ln in pads[-flowers:]: q=c+u*ln; d=unit(u+g.normal(size=(5,3))*.5); p.cards(np.repeat(q[None],5,0),d,g.normal(size=(5,3)),ln*.2,ln*.16,2,1.)
    return p

def rosette(seed, n=34, L=.9, w=.15, droop=.5, stem=0., spike=0., fold=.22, heads=1):
    """Agave, aloe or yucca: thick tapering leaves spiralled round a point. stem lifts the head on a trunk
    (tree aloes, yuccas); spike adds a flower stalk; droop > 0 arches the outer leaves down, < 0 curls them up."""
    g=np.random.default_rng(seed); p=Plant(); tops=[np.array([0,0,stem])]
    if stem: p.tube([[0,0,0],[g.normal()*.03,g.normal()*.03,stem*.5],tops[0]],[w*1.5,w*1.25,w*1.1],8,1)
    for hd in range(1,heads):
        a=hd*2.4; c=np.array([math.cos(a)*stem*.28,math.sin(a)*stem*.28,stem*g.uniform(.8,1.02)]); p.tube([[0,0,stem*.5],c*[.7,.7,.82],c],[w*1.1,w*.95,w*.9],7,1); tops.append(c)
    for hd, top in enumerate(tops):
        m=n if heads==1 else int(n*.7)
        for i in range(m):
            a=i*2.39996+hd; q=(i+.5)/m; el=1.42-1.32*q; ln=L*(.5+.5*q)*g.uniform(.88,1.08); u=np.array([math.cos(a),math.sin(a),0]); S=np.array([-u[1],u[0],0]); k=7; s=np.linspace(0,1,k)
            e=el-droop*q*s**1.5; d=np.diff(s,prepend=0)*ln; C=top+u*np.cumsum(d*np.cos(e))[:,None]+np.array([0,0,1.])*np.cumsum(d*np.sin(e))[:,None]; W=w*(1-s)**.55*(.75+.25*q)*.5
            V=np.stack([C-S*W[:,None]+[0,0,1.]*np.array([fold])*W[:,None]*2,C,C+S*W[:,None]+[0,0,1.]*np.array([fold])*W[:,None]*2],1).reshape(-1,3); F=[(j*3+c,j*3+c+1,j*3+c+4,j*3+c+3) for j in range(k-1) for c in (0,1)]
            p.add(V,F,0,np.repeat((.62+.5*s)*g.uniform(.88,1.12),3))
        if spike:
            z=top+[0,0,spike]; p.tube([top,z],[.022,.012],5,0,.9); m2=46; t=g.uniform(.62,1.,m2); a=g.uniform(0,2*pi,m2); u=np.stack([np.cos(a),np.sin(a),np.zeros(m2)],1)
            p.cards(top+np.array([0,0,1.])*(spike*t)[:,None]+u*.02, u+[0,0,-.9], np.cross(u,[0,0,1.]), .11, .035, 2, g.uniform(.7,1.1,m2))
    return p

def euphorbia(seed, h=3.2, r=.065, ribs=4, k=8):
    """Candelabra euphorbia: a woody trunk and tiers of winged arms that turn up to one level."""
    g=np.random.default_rng(seed); p=Plant(); z0=h*.38; p.tube([[0,0,0],[.02,0,z0*.6],[0,0,z0+h*.2]],[r*2.3,r*1.9,r*1.3],8,1)
    def arm(base, u, out, top, rad, lv):
        t,f=_profile(14,1.3*rad/max(top-base[2]+out,.3)); t=t[:,None]; e=np.array([base[0]+u[0]*out, base[1]+u[1]*out, top]); Q=(1-t)**2*base+2*t*(1-t)*(base+u*out*1.1+[0,0,-.05])+t*t*e; ribbed(p,Q,rad*f,ribs,.42,0,g.uniform(.9,1.1))
        if lv:
            for j in range(2): b=Q[int(g.integers(5,9))]; a=math.atan2(u[1],u[0])+g.uniform(-1.3,1.3); arm(b,np.array([math.cos(a),math.sin(a),0]),out*g.uniform(.4,.6),top*g.uniform(.94,1.02),rad*.85,lv-1)
    for i in range(k): a=i*2.4+g.uniform(0,.4); arm(np.array([0,0,z0+h*.2*i/k]),np.array([math.cos(a),math.sin(a),0]),h*g.uniform(.16,.3),h*g.uniform(.9,1.),r,1)
    s,f=_profile(14,1.3*r/(h*.85-z0)); ribbed(p,np.stack([s*0,s*0,z0+h*.15+(h*.85-z0)*s],1),r*f,ribs,.42,0,1.)
    return p

# ---------------------------------------------------------------- rain forest and water
def kapok(seed, h=12., spread=5.5, n=9000):
    """Kapok: plank buttresses, a clean grey bole and a flat crown on level limbs."""
    g=np.random.default_rng(seed); p=Plant(); rt=h*.036; p.tube([[0,0,-.2],[0,0,h*.35],[.05,0,h*.72],[0,.05,h*.84]],[rt*1.25,rt,rt*.8,rt*.45],12)
    for i in range(7):                                                # buttress planks
        a=2*pi*i/7+g.uniform(-.25,.25); u=np.array([math.cos(a),math.sin(a),0]); S=np.array([-u[1],u[0],0]); H=h*g.uniform(.14,.22); R=h*g.uniform(.10,.16); t=np.linspace(0,1,8)
        rho=rt*.8+(R-rt*.8)*(1-t)**2.2; th=.05+.10*(1-t); V=np.concatenate([np.stack([u*a_+S*sg*b_/2+[0,0,z_] for a_,b_,z_ in zip(rho,th,H*t)]) for sg in (-1,1)]+[np.stack([u*rt*.3+[0,0,z_] for z_ in H*t])])
        F=[(j,j+1,16+j+1,16+j) for j in range(7)]+[(8+j,16+j,16+j+1,8+j+1) for j in range(7)]+[(j,8+j,8+j+1,j+1) for j in range(7)]; p.add(V,F,1,1.)
    blobs=[]
    for i in range(9):
        a=i*2.4+g.uniform(0,.5); z=h*g.uniform(.70,.84); e=np.array([math.cos(a),math.sin(a),0])*spread*g.uniform(.55,1.)+[0,0,z+h*g.uniform(.02,.1)]; b=np.array([0,0,z-h*.04]); p.tube([b,(b+e)/2+[0,0,.25],e],[rt*.42,rt*.26,.03],6)
        blobs+=[(e,spread*g.uniform(.24,.34)),((b+e)/2+[0,0,.5],spread*g.uniform(.18,.26))]
    blobs.append((np.array([0,0,h*.9]),spread*.34)); m=n//len(blobs)
    for c,s in blobs:
        d=ball(g,m); d[:,2]=np.abs(d[:,2])*np.where(g.random(m)<.7,1,-.5); q=g.uniform(.5,1.,m)**.6; P=c+d*s*q[:,None]*[1,1,.5]
        for k in range(3): D=unit(d*[1,1,.2]+g.normal(size=(m,3))*.8+[0,0,-.3]); p.cards(P,D,g.normal(size=(m,3)),g.uniform(.16,.26,m),.06,0,.55+.55*q*g.uniform(.8,1.2,m))   # palmate leaflets
    return p

def papaya(seed, h=3.4, k=13):
    """Papaya: one soft trunk, a head of long-stalked lobed leaves, fruit under the crown."""
    g=np.random.default_rng(seed); p=Plant(); p.tube([[0,0,0],[.03,0,h*.5],[0,0,h]],[.10,.075,.055],8,1,1.6)
    for i in range(k):
        a=i*2.4; q=i/k; u=np.array([math.cos(a),math.sin(a),0]); c=np.array([0,0,h])+u*(.55+.35*q)+[0,0,.45-.75*q]; p.tube([[0,0,h-.05],c],[.014,.009],4,0); disc(p,c,g.uniform(.24,.34),0,g.uniform(.85,1.15),g,False,-.25,.25*q,14)
    for i in range(5): a=i*1.3; p.tube([[.07*math.cos(a),.07*math.sin(a),h-.42-.05*i],[.08*math.cos(a),.08*math.sin(a),h-.26-.05*i]],[.05,.035],6,0,.8)
    return p

def aroid(seed, n=11, h=1.3, R=.34):
    """Elephant ear / taro: big heart-shaped blades hanging from upright stalks."""
    g=np.random.default_rng(seed); p=Plant()
    for i in range(n):
        a=g.uniform(0,2*pi); q=math.sqrt(g.random())*.35; z=h*g.uniform(.5,1.); c=np.array([math.cos(a)*(q+z*.28),math.sin(a)*(q+z*.28),z]); p.tube([[math.cos(a)*q,math.sin(a)*q,0],c*[.8,.8,.75],c],[.02,.015,.01],5,0,.8); disc(p,c,R*g.uniform(.7,1.2),0,g.uniform(.85,1.2),g,True,-.3,.45,14)
    return p

def vine(seed, L=3., drop=1.8, n=2200):
    """A swag of climbing vine: a leafy rope along x with strands hanging from it."""
    g=np.random.default_rng(seed); p=Plant(); x=g.uniform(-L/2,L/2,n); top=g.random(n)<.45; z=np.where(top,g.normal(0,.10,n),-g.uniform(0,1,n)**1.7*drop*(.35+.65*np.abs(np.sin(x*2.3+seed)))); y=g.normal(0,.12,n)
    p.cards(np.stack([x,y,z],1),g.normal(size=(n,3))*.6+[0,0,-.8],g.normal(size=(n,3)),g.uniform(.09,.17,n),.085,0,g.uniform(.6,1.2,n))
    p.tube([[-L/2,0,0],[0,0,-.06],[L/2,0,0]],[.018,.018,.018],4,1); return p

def bromeliad(seed, n=18, L=.42):
    """Low rosette with a red flower spike: the ground layer of the rain forest houses."""
    return rosette(seed, n, L, .07, -.25, 0., L*1.1, .3)
