"""Read-only PBS Pro snapshot. Run with python3 -B - < snapshot.py."""
import datetime
import json
import math
import os
import pwd
import re
import stat
import subprocess
import sys
import time

UID = os.getuid()
ACCOUNT = pwd.getpwuid(UID)
USER = ACCOUNT.pw_name
ROOTS = (os.path.realpath(ACCOUNT.pw_dir), os.path.realpath('/scratch/' + USER))
JOB = re.compile(r'^(\d+(?:\[\d*\])?)(?:\.[\w.-]*)?\*?$')
ENERGY = re.compile(rb'^\s*(\d+)\s+F=\s*\S+\s+E0=\s*([+\d.Ee-]+)', re.M)


def query(*args):
    result = subprocess.run(['qstat'] + list(args), stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=45, check=True,
                            env=dict(os.environ, LC_ALL='C'))
    if not result.stdout.strip() and result.stderr.strip():
        raise ValueError('ambiguous response')
    return result.stdout.decode('utf8', 'replace')


def table(text):
    # Parse from both ends so truncated usernames and blank fields do not shift state.
    jobs = {}
    header = False
    for line in text.splitlines():
        cols = line.split()
        if not cols or re.fullmatch(r'[\s=-]+', line):
            continue
        if re.match(r'^Job\s+ID\b', line.strip(), re.I):
            header = True
            continue
        if not header and (line.rstrip().endswith(':') or "Req'd" in line):
            continue
        match = JOB.fullmatch(cols[0])
        if not header or not match or len(cols) < 5 or not re.fullmatch('[A-Z]', cols[-2]):
            raise ValueError('unknown PBS row')
        jid = match.group(1)
        if jid in jobs or len(jobs) >= 256:
            raise ValueError('ambiguous or oversized queue')
        jobs[jid] = dict(id=jid, name=None, state=cols[-2], walltime=None)
    if text.strip() and not header:
        raise ValueError('missing header')
    return jobs


def owned(path, kind):
    info = os.lstat(path)
    return info.st_uid == UID and kind(info.st_mode)


def tails(folder):
    root = os.path.realpath(folder)
    if not any(root.startswith(base + '/') for base in ROOTS):
        return []
    if not owned(root, stat.S_ISDIR) or not owned(root + '/INCAR', stat.S_ISREG):
        return []
    images = ['%02d' % n for n in range(16)] if os.path.isdir(root + '/00') else ['']
    out = []
    for image in images:
        try:
            directory = os.path.join(root, image)
            if image and not owned(directory, stat.S_ISDIR):
                continue
            path = os.path.join(directory, 'OSZICAR')
            if not owned(path, stat.S_ISREG):
                continue
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, 'rb') as f:
                info = os.fstat(fd)
                if not stat.S_ISREG(info.st_mode) or info.st_uid != UID:
                    continue
                f.seek(max(0, info.st_size - 65536))
                matches = ENERGY.findall(f.read(65536))
            row = dict(image=image or None, age_s=max(0, int(time.time() - info.st_mtime)))
            if matches:
                step, value = matches[-1]
                if len(step) < 12 and math.isfinite(float(value)):
                    row.update(step=int(step), E0_eV=float(value))
            out.append(row)
        except (OSError, ValueError):
            continue
    return out


def snapshot():
    try:
        jobs = table(query('-u', USER))
    except FileNotFoundError:
        sys.exit(31)
    except (OSError, subprocess.SubprocessError):
        sys.exit(33)
    except ValueError:
        sys.exit(34)
    data = dict(version=1, user=USER, jobs=list(jobs.values()),
                utc=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    if not jobs:
        return data
    # Never return raw qstat -f output, user environment, paths or file contents.
    ids = sorted(jobs, key=lambda jid: jobs[jid]['state'] != 'R')[:48]
    matched = set()
    try:
        details = json.loads(query('-f', '-F', 'json', *ids))['Jobs']
        for key, record in details.items():
            jid = key.split('.')[0]
            if jid not in ids or record.get('Job_Owner', '').split('@')[0] != USER:
                continue
            job = jobs[jid]
            name = record.get('Job_Name', '')
            wall = record.get('resources_used', {}).get('walltime', '')
            job['name'] = name[:100] if isinstance(name, str) else None
            job['walltime'] = wall if re.fullmatch(r'\d+:\d\d:\d\d', str(wall)) else None
            matched.add(jid)
            if job['state'] == record.get('job_state') == 'R':
                variables = record.get('Variable_List', {})
                if isinstance(variables, str):
                    variables = dict(s.split('=', 1) for s in variables.split(',') if '=' in s)
                folder = variables.get('PBS_O_WORKDIR')
                if isinstance(folder, str) and os.path.isabs(folder):
                    try:
                        rows = tails(folder)
                        if rows:
                            job['vasp'] = rows
                    except (OSError, ValueError):
                        pass
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError):
        data['partial'] = True
    if len(matched) != len(jobs):
        data['partial'] = True
    return data


if __name__ == '__main__':
    print(json.dumps(snapshot(), separators=(',', ':'), allow_nan=False))
