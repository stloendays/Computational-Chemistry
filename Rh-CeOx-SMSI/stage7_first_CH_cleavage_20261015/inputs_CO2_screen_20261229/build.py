import numpy as np
def read(name):
    lines=open('src/'+name+'.vasp').read().splitlines()
    cell=np.array([l.split() for l in lines[2:5]],float)
    nums=list(map(int,lines[6].split()))
    arr=[l.split() for l in lines[9:9+sum(nums)]]
    pos=np.array([a[:3] for a in arr],float)
    if lines[8].lower().startswith('d'):pos=pos@cell
    pos[:,2]-=min(pos[:,2])
    return cell,pos,[a[3:6] for a in arr],nums
from pathlib import Path
from itertools import product
import csv, shutil, re
ROOT=Path(__file__).resolve().parent
import os
os.chdir(ROOT)
out=Path("jobs")
out.mkdir(exist_ok=False)
shutil.copytree('src/gas',out/'G_CO2')
rows=[]
z=np.array([0.,0.,1.])
x=np.array([1.,0.,0.])
y=np.array([0.,1.,0.])
def molecule(c,u,angle=180,r=1.176,w=z):
    t=np.radians(angle/2)
    u=u/np.linalg.norm(u)
    assert abs(w@u)<1e-5
    return np.array([c+r*(np.cos(t)*w+s*np.sin(t)*u) for s in (1,-1)]+[c])
def emit(name,ads,desc,batch=1):
    m=name[0]
    cell,p,flags,nums=read(m)
    assert sum(f==['F']*3 for f in flags)==18 and nums[0]==36
    assert abs(np.linalg.norm(cell[0])-8.1103017069)<1e-7
    vac=cell[2,2]-max(ads[:,2].max(),p[:,2].max())
    assert vac>=15
    shifts=np.array([[i,j,0] for i,j in product(range(-2,3),repeat=2)])@cell
    d=np.linalg.norm(ads[:,None,None,:]-p[None,:,None,:]+shifts,axis=-1).min(2)
    print(name,'vac',round(vac,2), 'O1/O2/C nearest',[(int(a.argmin()),round(float(a.min()),2)) for a in d])
    assert d.min()>= (1.28 if 'CO3' in name else 2.0)
    v=ads[:2]-ads[2]
    lengths=np.linalg.norm(v,axis=1)
    angle=np.degrees(np.arccos(np.clip(v[0]@v[1]/np.prod(lengths),-1,1)))
    syms=['Rh','Ce','O','C'] if m!='A' else ['Rh','O','C']
    ns=nums[:-1]+[nums[-1]+2,1] if m!='A' else [36,2,1]
    root=out/name
    root.mkdir()
    fmt=lambda a:' '.join('%20.15f'%b for b in a)
    lines=[name,'1.0',*map(fmt,cell),' '.join(syms),' '.join(map(str,ns)),'Selective dynamics','Direct']
    coords=np.vstack([p,ads])@np.linalg.inv(cell)
    lines += [fmt(q)+'  '+' '.join(f) for q,f in zip(coords,flags+[['T']*3]*3)]
    (root/'POSCAR').write_text('\n'.join(lines)+'\n')
    (root/'KPOINTS').write_text(name+'\n0\nGamma\n4 4 1\n0 0 0\n')
    (root/'POTCAR.spec').write_text('\n'.join(syms)+'\n')
    for tag,src in [('stageA_spinSP','spin'),('stageB_relax','relax')]:
        template=Path('src',src).read_text().split('\n',1)[1]
        inc='SYSTEM = '+name+' | '+tag+'\n'+template
        if m!='A':
            inc+='LDAU = .TRUE.\nLDAUTYPE = 2\nLDAUL = -1 3 -1 -1\nLDAUU = 0 5 0 0\nLDAUJ = 0 0 0 0\nLMAXMIX = 6\n'
            if src=='spin':
                inc+='MAGMOM = 36*0 '+('-1 1 -1 -1 9*0' if m=='B' else '1 1 6*0')+'\n'
        (root/('INCAR_'+tag)).write_text(inc)
    job=re.sub('#PBS -N .*','#PBS -N co2_'+name.split('_')[0],Path('src/slab.pbs').read_text())
    (root/'job.pbs').write_text(job)
    rows.append([name,batch,desc,len(coords),round(vac,3),round(d.min(),3),round(angle,2),*np.round(lengths,4),len(p),len(p)+1,len(p)+2])
_,a,_,_=read('A')
emit('A01_linear_top',molecule(a[27]+3.15*z,x),'Rh27 顶位平躺')
emit('A02_bent_bridge',molecule((a[27]+a[30])/2+1.92*z,x,135,1.25),'Rh27–Rh30 桥位，C 朝下')
emit('A03_bent_top',molecule(a[27]+2.09*z,y,140,1.23),'Rh27 顶位弯曲，沿 y',2)
_,b,_,_=read('B')
emit('B17_linear_O43',read('B17')[1][-3:],'O43 上方平躺，沿用 B17')
def end_on(ce,u,tilt=0):
    upward=z*np.cos(tilt)+u*np.sin(tilt)
    u=u*np.cos(tilt)-z*np.sin(tilt)
    o=ce+2.32*upward
    c=o+1.23*(0.6*u+0.8*upward)
    # O-C-O = 140 degrees, molecular axis tilted away from Ce
    t=np.arctan2(.8,.6)-np.radians(40)
    return np.array([o,c+1.21*(np.cos(t)*u+np.sin(t)*upward),c])
emit('B21_end_Ce38',end_on(b[38],y),'Ce38 单端 O 配位，倾斜弯曲')
emit('B20_CO3_O43',read('B20')[1][-3:],'O43 碳酸盐候选，沿用 B20',2)
_,c,_,_=read('C')
emit('C01_linear_Rh34',molecule(c[34]+3.0*z,y),'周界 Rh34 上方平躺')
# Choose an accessible perimeter Rh with one adsorbate oxygen facing Ce36.
emit('C02_bent_edge',molecule(c[34]+2.06*z,y,135,1.24),'周界 Rh34，O 指向 Ce36')
u=c[36]-c[40]; u[2]=0; u/=np.linalg.norm(u)
emit('C03_end_Ce36',end_on(c[36],u,.48),'团簇 Ce36 单端 O 配位')
emit('C04_CO3_O40',molecule(c[40]+1.30*z,np.array([1.,1.,0.]),120,1.27),'顶氧 O40 碳酸盐候选',2)
with open('geometry.csv','w',encoding='utf-8-sig') as f:
    w=csv.writer(f)
    w.writerow('job batch site atoms vacuum_A min_ads_slab_A OCO_deg CO1_A CO2_A O1_index O2_index C_index'.split())
    w.writerows(rows)
