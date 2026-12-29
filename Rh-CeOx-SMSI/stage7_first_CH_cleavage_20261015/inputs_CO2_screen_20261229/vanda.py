"""PBS preparation and E0 reporting. No arguments: offline input checks only."""
from pathlib import Path
import os, csv, re, argparse, subprocess, math
os.chdir(Path(__file__).resolve().parent)
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('mode',nargs='?',default='check',choices=['check','prepare','submit','results'])
parser.add_argument('--b14',type=Path,help='B14 POTCAR already on the licensed cluster')
parser.add_argument('--batch',choices=['1','2','all'],default='1')
args=parser.parse_args()
table={'G_CO2':'1'}
with open('geometry.csv',encoding='utf-8-sig') as f:
    for row in csv.DictReader(f): table[row['job']]=row['batch']
selected=[Path('jobs')/n for n in table if args.batch in ('all',table[n])]
dates={'Rh':'04Feb2005','Ce':'23Dec2003','O':'08Apr2002','C':'08Apr2002'}
def require(ok,reason):
    if not ok: raise SystemExit(str(reason))
def parse_paw(path):
    data=path.read_bytes()
    blocks={}
    for block in re.findall(rb'.*?End of Dataset[^\n]*\n?',data,re.S):
        m=re.search(rb'TITEL\s*=\s*PAW_PBE\s+(\S+)\s+(\S+)',block)
        require(m,'Bad PAW header: '+str(path))
        el,date=[x.decode() for x in m.groups()]
        if el in dates: require(date==dates[el], 'PAW version mismatch: '+el)
        require(el not in blocks,'Duplicate element: '+el)
        blocks[el]=block
    require(blocks and data.strip()==b''.join(blocks.values()).strip(),path)
    return blocks
def check(p):
    lines=(p/'POSCAR').read_text().splitlines()
    elements=lines[5].split()
    nums=list(map(int,lines[6].split()))
    gas=p.name=='G_CO2'
    stoich={'A':(['Rh','O','C'],[36,2,1]),'B':(['Rh','Ce','O','C'],[36,4,8,1]),'C':(['Rh','Ce','O','C'],[36,2,5,1]),'G':(['C','O'],[1,2])}
    require((elements,nums)==stoich[p.name[0]],p)
    require(elements==(p/'POTCAR.spec').read_text().split(),p)
    require((p/'KPOINTS').read_text().splitlines()[3].split()==(['1','1','1'] if gas else ['4','4','1']),p)
    if not gas:
        atoms=[l.split() for l in lines[9:]]
        require(len(atoms)==sum(nums) and all(r[3:]==(['F']*3 if i<18 else ['T']*3) for i,r in enumerate(atoms)),p)
        zz=[float(r[2])*float(lines[4].split()[2]) for r in atoms]
        require(abs(min(zz))<1e-6 and float(lines[4].split()[2])-max(zz)>=15,p)
    for stage in (['B_relax'] if gas else ['A_spinSP','B_relax']):
        inc=dict([s.strip() for s in l.split('=',1)] for l in (p/('INCAR_stage'+stage)).read_text().splitlines() if '=' in l)
        require(inc['ISPIN']=='2' and inc['ENCUT']=='450',p)
        if stage=='B_relax': require(float(inc['EDIFFG'])==-.02,p)
        if 'Ce' in elements:
            require(inc['LDAUL']=='-1 3 -1 -1' and inc['LDAUU']=='0 5 0 0' and inc['LDAUJ']=='0 0 0 0',p)
            if stage=='A_spinSP':require(sum(int(q.split('*')[0]) if '*' in q else 1 for q in inc['MAGMOM'].split())==sum(nums),p)
        else: require('LDAU' not in inc,p)
    subprocess.run(['bash','-n',str(p/'job.pbs')],check=True)
    if (p/'POTCAR').exists():require(list(parse_paw(p/'POTCAR'))==elements,p)
    return elements
def energy(p):
    out=p/'OUTCAR_stageB_relax'
    osz=p/'OSZICAR_stageB_relax'
    if not out.is_file() or not osz.is_file() or not (p/'CONTCAR').is_file():return None
    with open(out,errors='replace') as fh:
        converged=False
        for l in fh:
            if 'reached required accuracy' in l:converged=True
    vals=re.findall(r'\bE0=\s*([-+0-9.Ee]+)',osz.read_text())
    if converged and vals and math.isfinite(float(vals[-1])):return float(vals[-1])
if args.mode=='results':
    ref={'A':-247.32369,'B':-329.56571,'C':-285.80999}
    gas=energy(Path('jobs/G_CO2'))
    with open('results.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['job','E0_eV','clean_eV','gas_eV','delta_E_eV','review'])
        for n in table:
            e=energy(Path('jobs')/n)
            r=ref.get(n[0])
            ok=None not in [r,e,gas]
            w.writerow([n,e,r,gas,round(e-r-gas,6) if ok else '', 'pending' if e is None else 'check geometry, SCF and moments'])
    print('results.csv');raise SystemExit
spec={p:check(p) for p in selected}
print('Checked',len(selected),'inputs. POTCAR present:',sum((p/'POTCAR').exists() for p in selected),flush=True)
if args.mode=='prepare':
    require(args.b14 and args.b14.is_file(),'Specify --b14 PATH/TO/POTCAR')
    blocks=parse_paw(args.b14)
    for p,els in spec.items():
        require(all(el in blocks for el in els),p)
        data=b''.join(blocks[el].rstrip(b'\r\n')+b'\n' for el in els)
        dest=p/'POTCAR'
        if not dest.exists():
            with dest.open('xb') as f:f.write(data)
        require(dest.read_bytes()==data and list(parse_paw(dest))==els,dest)
    print('PAW ready. No jobs submitted.')
if args.mode=='submit':
    for p in selected:
        require((p/'POTCAR').is_file(),'Missing POTCAR: '+str(p))
        require(not any((p/n).exists() for n in ['job.id','OUTCAR','OSZICAR','CONTCAR','INCAR']),'Prior job present: '+str(p))
    for p in selected:
        with (p/'job.id').open('x') as f:
            job=subprocess.check_output(['qsub','job.pbs'],cwd=p,universal_newlines=True).strip()
            f.write(job+'\n')
            print(p,job,flush=True)
