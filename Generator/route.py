import math as m,csv,json,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sin,cos,pi=m.sin,m.cos,m.pi
D=2.5
G=[480,640,780,860,920,960,940,820]
alts=[2449+sum(G[:i]) for i in range(9)]
turn=[0,1160,2460,3390,4670,6020,7040,8080,9090,10180,11440,12380,13770,15120,16240,17170,18300,19720,21150,22030,23070,24000]
def bearing(s):
 j=next(k for k in range(len(turn)-1) if turn[k+1]>=s)
 t=(s-turn[j])/(turn[j+1]-turn[j])
 a=(71+4*sin(j*1.3))*((-1)**(j+1))*m.tanh(3.55*sin(pi*t))
 return m.radians(a+3.1*sin(s/119)+1.7*sin(s/61))
def delta(s):
 j=int(s//3000)
 k=int(s//750)%4
 q=s%750
 q=min(q,750-q)
 w=(1-cos(pi*max(0,min(1,(q-19)/46))))*.5
 offset=(.05,-.045,.02,-.025)[(k+j)%4]
 return w*(1+offset)*G[j]/(4*(750-38-46))
gainFactor=480/sum(D*delta((i+.5)*D) for i in range(1200))
x,y,z=0,-3200,0
P=[(x,y,z)]
for i in range(9600):
 s=(i+.5)*D
 b=bearing(s)
 a=delta(s)*gainFactor
 h=D*m.sqrt(1-a*a)
 x+=h*sin(b);z+=h*cos(b);y+=a*D
 P.append((x,y,z))
dx,dz=x*.5,z*.5
data=[]
for i,(x,y,z) in enumerate(P):
 s=i*D;b=bearing(s)
 q=min(s%750,750-s%750)
 w=2.2+.28*sin(s/113)+.18*cos(s/46)
 if q<=42:
  cap=14 if min(s,24000-s)<45 else 7 if min(s%3000,3000-s%3000)<45 else 4.7
  w=w+(cap-w)*.5*(1+cos(pi*max(0,q-14)/28))
 data.append([s,x-dx,y,z-dz,5649+y,sin(b),cos(b),w])
def ang(p,q):
 return m.degrees(m.atan2(q[1]-p[1],m.hypot(q[0]-p[0],q[2]-p[2])))
def vec(p,f):
 return [p[1]+p[6]*p[7]*f,p[2],p[3]-p[5]*p[7]*f]
def norm(p,q,r):
 u=[q[i]-p[i] for i in range(3)]
 v=[r[i]-p[i] for i in range(3)]
 n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
 return m.degrees(m.atan2(m.hypot(n[0],n[2]),n[1]))
nrm=[]
for p,q in zip(data,data[1:]):
 a,b,c,d=vec(p,-1),vec(p,1),vec(q,-1),vec(q,1)
 nrm.extend([norm(a,c,b),norm(b,c,d)])
assert max(nrm)<25
def dist(p,q):return m.dist(p[1:4],q[1:4])
stats={'surface_m':sum(dist(p,q) for p,q in zip(data,data[1:])), 'plan_m':sum(m.hypot(p[1]-q[1],p[3]-q[3])for p,q in zip(data,data[1:])), 'gain_m':sum(max(0,q[2]-p[2])for p,q in zip(data,data[1:])), 'lateral_m':[min(p[1] for p in data),max(p[1]for p in data)],'longitudinal_m':[-dz,dz],'width_min_m':min(p[7]*2 for p in data),'max_grade_deg':max(ang(p[1:4],q[1:4]) for p,q in zip(data,data[1:])),'max_surface_deg':max(nrm),'straight_m':dist(data[0],data[-1]),'triangles':len(nrm)}
print(stats)
for p in data[::1200]:print([round(x,1) for x in p])
for fn,rows in [('Route',data),('Stations',data[::300])]:
 with open(fn+'.csv','w',newline='') as f:
  w=csv.writer(f)
  w.writerow(['distance_m','x','y','z','altitude_m','forward_x','forward_z','halfwidth_m'])
  for row in rows:w.writerow([round(x,6) for x in row])
json.dump(stats,open('metrics.json','w'),indent=2)
