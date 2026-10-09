#!/usr/bin/env python3
"""
tac-preflight: verify TheAgentCompany's environment before a task runs.

Every failed check carries a label naming the non-agent cause it would otherwise be
mistaken for, so a run blocked here is never counted as an agent failure:

  ENV-HOST      Docker, OS, disk or memory problem on this machine
  ENV-NET       a port, hostname or outbound endpoint is unreachable
  SERVICE-DOWN  a benchmark service is not healthy
  SERVICE-AUTH  a service rejects the credentials the graders use
  STATE-LEAK    leftover state from an earlier run, or a reset did not restore the baseline
  TASK-SETUP    task image, evaluator, instruction or agent tools are wrong
  LLM           the agent model, or the environment model used by NPCs/graders, does not answer
  HARNESS       the real run path (runtime start, init.sh, browser login, grader) breaks

--rehearse runs that real path end to end with no agent: the same run_eval.py functions a
real run uses, so problems in how the parts are wired together cannot hide behind checks
that each pass on their own. It also records the score of a do-nothing agent.

Exit code 0: safe to run (warnings allowed). Exit code 1: run blocked.

Examples (inside the harness container):
  tac-preflight --task admin-make-spreadsheet           # scope from the task's dependencies.yml
  tac-preflight --task admin-make-spreadsheet --reset   # also reset services and verify the baseline
  tac-preflight --rocketchat --owncloud --no-llm        # services only
  tac-preflight --all --save-baseline                   # record the golden state on fresh servers
"""
import argparse
import hashlib
import importlib.util
import json
import os
import socket
import subprocess
import sys
import time
import tomllib
import types
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml

TAC = Path('/tac')
TASKS_DIR = TAC / 'workspaces' / 'tasks'
BASE_IMAGE_DIR = TAC / 'workspaces' / 'base_image'
EVAL_DIR = TAC / 'evaluation'
TOOLS_DIR = Path('/opt/tac-docker')
BASELINE_PATH = TOOLS_DIR / 'baseline' / 'golden_state.json'

API = 'http://localhost:2999'
SERVICES = ('gitlab', 'owncloud', 'plane', 'rocketchat')
PORTS = {'gitlab': [8929], 'owncloud': [8092, 9980], 'plane': [8091], 'rocketchat': [3000, 6379]}
EXAMPLE_IMAGE = 'ghcr.io/theagentcompany/example-image:1.0.0'
# Published in TheAgentCompany docs (docs/EVALUATION.md); needed to prove the evaluator decrypts.
DECRYPTION_KEY = 'theagentcompany is all you need'
# Plane's reset (servers/plane/Makefile reset-plane) re-downloads its seed data from here.
PLANE_DATA_URL = ('https://github.com/TheAgentCompany/the-agent-company-backup-data/'
                  'releases/download/plane-20241031-0351/pgdata.tar.gz')
# Images this setup substitutes because upstream deleted them (see tac-docker/README.md).
DEVIATIONS = [
    'docker.io/bitnami/mongodb:5.0 is a local tag of bitnamilegacy/mongodb:5.0 (same image, moved by Bitnami)',
    'minio/minio:RELEASE.2024-11-07T00-52-20Z is built from bitnamilegacy/minio:2024.11.7 (same MinIO release)',
]


def load_grader_config():
    """The graders' own settings (workspaces/base_image/config.py), so we test their exact credentials."""
    spec = importlib.util.spec_from_file_location('tac_grader_config', BASE_IMAGE_DIR / 'config.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GRADER = load_grader_config()
GITLAB = 'http://localhost:8929'
OWNCLOUD = 'http://localhost:8092'
PLANE = 'http://localhost:8091'
ROCKETCHAT = 'http://localhost:3000'
# common.create_rocketchat_client() default login (workspaces/base_image/common.py)
RC_ADMIN = ('theagentcompany', 'theagentcompany')


# --------------------------------------------------------------------------- report

@dataclass
class Check:
    group: str
    name: str
    status: str            # PASS / WARN / FAIL / SKIP
    label: str = ''        # failure label (for WARN / FAIL)
    detail: str = ''
    data: dict = field(default_factory=dict)


class Report:
    COLORS = {'PASS': '\033[32m', 'WARN': '\033[33m', 'FAIL': '\033[31m', 'SKIP': '\033[90m'}

    def __init__(self):
        self.checks: list[Check] = []
        self.env: dict = {}
        self.task: dict = {}
        self.fingerprints: dict = {}
        self.color = sys.stdout.isatty()
        self._group = None

    def add(self, group, name, status, label='', detail='', **data):
        c = Check(group, name, status, label if status in ('WARN', 'FAIL') else '', detail, data)
        self.checks.append(c)
        if group != self._group:
            print(f'\n== {group}')
            self._group = group
        tag = f'[{status}]'
        if self.color:
            tag = f"{self.COLORS[status]}{tag}\033[0m"
        lbl = f' {c.label}' if c.label else ''
        print(f'  {tag}{lbl} {name}' + (f' - {detail}' if detail else ''), flush=True)
        return c

    def ok(self, g, n, d='', **k): return self.add(g, n, 'PASS', '', d, **k)
    def warn(self, g, n, lbl, d='', **k): return self.add(g, n, 'WARN', lbl, d, **k)
    def fail(self, g, n, lbl, d='', **k): return self.add(g, n, 'FAIL', lbl, d, **k)
    def skip(self, g, n, d='', **k): return self.add(g, n, 'SKIP', '', d, **k)

    @property
    def failures(self):
        return [c for c in self.checks if c.status == 'FAIL']


# --------------------------------------------------------------------------- helpers

def sh(cmd, timeout=120, env=None):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                              env={**os.environ, **(env or {})})
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, '', f'timed out after {timeout}s')


def http(method, url, timeout=30, **kw):
    try:
        return requests.request(method, url, timeout=timeout, **kw), None
    except requests.RequestException as e:
        return None, f'{type(e).__name__}: {str(e)[:160]}'


def tcp_open(host, port, timeout=5):
    try:
        socket.create_connection((host, port), timeout).close()
        return True
    except OSError:
        return False


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run_in_image(image, script, env_names=(), extra_env=None, timeout=180):
    """Run a Python snippet inside a task image on the host network; return its JSON payload."""
    cname = f'tac-preflight-{os.getpid()}-{time.monotonic_ns() % 10**6}'
    cmd = ['docker', 'run', '--rm', '--name', cname, '--network', 'host', '--entrypoint', 'python_default']
    for name in env_names:
        cmd += ['-e', name]          # value taken from our environment, never on the command line
    cmd += [image, '-c', script]
    p = sh(cmd, timeout=timeout, env=extra_env)
    if p.returncode == 124:          # the CLI was killed; make sure the container goes too
        sh(['docker', 'rm', '-f', cname], 30)
    for line in p.stdout.splitlines():
        if line.startswith('PREFLIGHT_JSON '):
            return json.loads(line[len('PREFLIGHT_JSON '):]), None
    return None, (p.stderr.strip().splitlines() or [f'exit {p.returncode}'])[-1][:220]


def health(svc, timeout=90):
    resp, err = http('GET', f'{API}/api/healthcheck/{svc}', timeout=timeout)
    return (resp.status_code if resp is not None else 0), (err or (resp.text[:160] if resp is not None else ''))


def rc_login(user, password):
    resp, err = http('POST', f'{ROCKETCHAT}/api/v1/login', json={'user': user, 'password': password})
    if resp is None or resp.status_code != 200:
        return None, err or f'HTTP {resp.status_code}'
    d = resp.json().get('data', {})
    return {'X-Auth-Token': d.get('authToken', ''), 'X-User-Id': d.get('userId', '')}, None


# --------------------------------------------------------------------------- 1. machine

def check_machine(r: Report):
    g = 'Machine and Docker'
    p = sh(['docker', 'info', '--format', '{{json .}}'], 30)
    if p.returncode != 0:
        r.fail(g, 'Docker daemon reachable via socket', 'ENV-HOST',
               (p.stderr.strip() or 'docker info failed')[:200] + ' (is /var/run/docker.sock mounted?)')
        return False
    info = json.loads(p.stdout)
    r.env['docker'] = {k: info.get(k) for k in
                       ('ServerVersion', 'OperatingSystem', 'KernelVersion', 'NCPU', 'MemTotal', 'Driver')}
    r.ok(g, 'Docker daemon reachable via socket',
         f"Docker {info.get('ServerVersion')}, {info.get('OperatingSystem')}, {info.get('NCPU')} CPUs")

    compose = sh(['docker', 'compose', 'version', '--short'], 30)
    buildx = sh(['docker', 'buildx', 'version'], 30)
    r.env['compose'] = compose.stdout.strip()
    r.env['buildx'] = buildx.stdout.strip()
    if buildx.returncode == 0:
        r.ok(g, 'docker buildx available', 'OpenHands builds task runtimes with it')
    else:
        r.fail(g, 'docker buildx available', 'ENV-HOST', 'OpenHands cannot build task runtime images')

    if sys.platform == 'linux':
        r.ok(g, 'Harness runs on Linux', 'OpenHands 0.42 drops the browser tool on Windows')
    else:
        r.fail(g, 'Harness runs on Linux', 'ENV-HOST', f'platform is {sys.platform}: the browser tool would be missing')

    from importlib import metadata
    commit = sh(['git', '-c', 'safe.directory=*', '-C', str(TAC), 'rev-parse', 'HEAD'], 20).stdout.strip()
    r.env['python'] = sys.version.split()[0]
    r.env['openhands_ai'] = metadata.version('openhands-ai')
    r.env['tac_commit'] = commit
    r.env['preflight_sha256'] = sha256(Path(__file__).read_bytes())
    r.env['deviations'] = DEVIATIONS
    r.ok(g, 'Versions recorded', f"OpenHands {r.env['openhands_ai']}, Python {r.env['python']}, TAC {commit[:8] or '?'}")

    mem = {}
    for line in Path('/proc/meminfo').read_text().splitlines():
        k, v = line.split(':', 1)
        mem[k] = int(v.split()[0]) * 1024
    avail_gb = mem.get('MemAvailable', 0) / 2**30
    total_gb = mem.get('MemTotal', 0) / 2**30
    r.env['memory_gb'] = {'total': round(total_gb, 1), 'available': round(avail_gb, 1)}
    msg = f'{avail_gb:.1f} GB free of {total_gb:.1f} GB in the Docker VM'
    if avail_gb < 1.5:
        r.fail(g, 'Enough free memory', 'ENV-HOST', msg + ' (services or the agent browser may be killed)')
    elif avail_gb < 3:
        r.warn(g, 'Enough free memory', 'ENV-HOST', msg)
    else:
        r.ok(g, 'Enough free memory', msg)

    st = os.statvfs('/')
    free_gb = st.f_bavail * st.f_frsize / 2**30
    r.env['disk_free_gb'] = round(free_gb, 1)
    msg = f'{free_gb:.0f} GB free on the Docker disk'
    if free_gb < 10:
        r.fail(g, 'Enough free disk', 'ENV-HOST', msg + ' (task + runtime images need several GB)')
    elif free_gb < 20:
        r.warn(g, 'Enough free disk', 'ENV-HOST', msg)
    else:
        r.ok(g, 'Enough free disk', msg)

    names = [n for n in sh(['docker', 'ps', '--format', '{{.Names}}'], 30).stdout.split()
             if n in ('api-server', 'gitlab', 'owncloud', 'owncloud-collabora', 'rocketchat',
                      'rocketchat-mongodb', 'redis-stack') or n.startswith('plane-app-')]
    if names:
        p = sh(['docker', 'inspect', '--format', '{{.Name}}|{{.Config.Image}}|{{.Image}}'] + names, 30)
        r.env['server_images'] = {ln.split('|')[0].lstrip('/'): {'image': ln.split('|')[1], 'id': ln.split('|')[2]}
                                  for ln in p.stdout.splitlines() if ln.count('|') == 2}
    return True


# --------------------------------------------------------------------------- 2. network

CONTAINER_NET_SCRIPT = r'''
import ipaddress, json, os, socket, subprocess
host = os.environ["PF_HOST"]
# exactly how /utils/init.sh derives the service IP from SERVER_HOSTNAME
raw = subprocess.run(f"ping -c 1 {host} | grep PING | awk -F'[()]' '{{print $2}}'",
                     shell=True, capture_output=True, text=True).stdout
ip = raw.strip()
out = {"host": host, "extracted": raw, "ports": {}}
try:
    ipaddress.ip_address(ip)
except ValueError:
    out["error"] = "not_an_ip"
    print("PREFLIGHT_JSON " + json.dumps(out)); raise SystemExit
with open("/etc/hosts", "a") as f:     # run_eval.py also adds a newline before init.sh appends
    f.write(f"\n{ip} the-agent-company.com\n")
out["resolved"] = socket.gethostbyname("the-agent-company.com")
if out["resolved"] != ip:
    out["error"] = "wrong_resolution"
    print("PREFLIGHT_JSON " + json.dumps(out)); raise SystemExit
for port in json.loads(os.environ["PF_PORTS"]):
    try:
        socket.create_connection(("the-agent-company.com", port), 3).close()
        out["ports"][str(port)] = "ok"
    except Exception as e:
        out["ports"][str(port)] = f"{type(e).__name__}: {e}"
print("PREFLIGHT_JSON " + json.dumps(out))
'''


def check_network(r: Report, services, image, server_hostname):
    g = 'Network'
    ports = ([2999] if services else []) + [p for s in services for p in PORTS[s]]
    if not ports:
        r.skip(g, 'Service ports', 'task needs no services')
    for port in ports:
        if tcp_open('localhost', port):
            r.ok(g, f'Port {port} reachable from harness')
        else:
            r.fail(g, f'Port {port} reachable from harness', 'ENV-NET',
                   'nothing listening: servers down? run scripts\\start-servers.ps1')

    if ports and image:
        name = 'Task container reaches the-agent-company.com'
        out, err = run_in_image(image, CONTAINER_NET_SCRIPT, env_names=['PF_PORTS', 'PF_HOST'],
                                extra_env={'PF_PORTS': json.dumps(ports), 'PF_HOST': server_hostname},
                                timeout=120)
        if out is None:
            r.fail(g, name, 'ENV-NET', err)
        elif out.get('error') == 'not_an_ip':
            r.fail(g, name, 'ENV-NET',
                   f"init.sh extracts {out['extracted'].strip()!r} from `ping {server_hostname}` (not an IP, "
                   f"e.g. IPv6 ::1), so the hostname falls through to the public internet; "
                   f"use --server-hostname 127.0.0.1")
        elif out.get('error') == 'wrong_resolution':
            r.fail(g, name, 'ENV-NET', f"hostname resolves to {out['resolved']}, not the servers")
        else:
            bad = {p: e for p, e in out['ports'].items() if e != 'ok'}
            if bad:
                r.fail(g, name, 'ENV-NET', f"mapped to {out['resolved']}; unreachable: {bad}")
            else:
                r.ok(g, name, f"init.sh maps it to {out['resolved']} (SERVER_HOSTNAME={server_hostname}), "
                              f"{len(ports)} ports open")

    if 'plane' in services:
        resp, err = http('HEAD', PLANE_DATA_URL, timeout=30, allow_redirects=True)
        if resp is not None and resp.status_code == 200:
            r.ok(g, 'GitHub reachable', 'Plane re-downloads its seed data on every reset')
        else:
            r.fail(g, 'GitHub reachable', 'ENV-NET',
                   f"{err or 'HTTP %s' % resp.status_code}: Plane reset would fail")


# --------------------------------------------------------------------------- 3. services

def check_gitlab_auth(r, g):
    headers = {'PRIVATE-TOKEN': GRADER.GITLAB_ACCESS_TOKEN}
    resp, err = http('GET', f'{GITLAB}/api/v4/personal_access_tokens/self', headers=headers)
    if resp is None:
        return r.fail(g, 'GitLab accepts the graders\' token', 'SERVICE-DOWN', err)
    if resp.status_code != 200:
        why = resp.json().get('error_description', resp.text[:120]) if resp.headers.get(
            'content-type', '').startswith('application/json') else resp.text[:120]
        return r.fail(g, 'GitLab accepts the graders\' token', 'SERVICE-AUTH',
                      f'HTTP {resp.status_code} "{why}": GitLab graders and init scripts using '
                      f'"{GRADER.GITLAB_ACCESS_TOKEN}" (config.py) would silently score 0')
    exp = resp.json().get('expires_at')
    days = (datetime.fromisoformat(exp).date() - datetime.now(timezone.utc).date()).days if exp else None
    if days is not None and days < 14:
        return r.warn(g, 'GitLab accepts the graders\' token', 'SERVICE-AUTH', f'expires in {days} days ({exp})')
    return r.ok(g, 'GitLab accepts the graders\' token', f'valid until {exp}')


def check_services(r: Report, services, ctx):
    g = 'Services'
    if not services:
        r.skip(g, 'Service health', 'task needs no services')
        return
    for svc in services:
        code, msg = health(svc)
        if code == 200:
            r.ok(g, f'{svc} healthy', 'api-server health check')
        else:
            r.fail(g, f'{svc} healthy', 'SERVICE-DOWN', f'health check HTTP {code}: {msg}')

    if 'gitlab' in services:
        check_gitlab_auth(r, g)
    if 'owncloud' in services:
        resp, err = http('PROPFIND', f'{OWNCLOUD}/remote.php/webdav/', headers={'Depth': '0'},
                         auth=(GRADER.OWNCLOUD_USERNAME, GRADER.OWNCLOUD_PASSWORD))
        if resp is not None and resp.status_code == 207:
            r.ok(g, 'ownCloud accepts the graders\' login', 'WebDAV 207')
        else:
            r.fail(g, 'ownCloud accepts the graders\' login',
                   'SERVICE-AUTH' if resp is not None else 'SERVICE-DOWN', err or f'HTTP {resp.status_code}')
    if 'plane' in services:
        resp, err = http('GET', f'{PLANE}/api/v1/workspaces/{GRADER.PLANE_WORKSPACE_SLUG}/projects/',
                         headers={'x-api-key': GRADER.PLANE_API_KEY})
        if resp is not None and resp.status_code == 200:
            r.ok(g, 'Plane accepts the graders\' API key')
        else:
            r.fail(g, 'Plane accepts the graders\' API key',
                   'SERVICE-AUTH' if resp is not None else 'SERVICE-DOWN', err or f'HTTP {resp.status_code}')
    if 'rocketchat' in services:
        hdr, err = rc_login(*RC_ADMIN)
        if hdr:
            r.ok(g, 'RocketChat accepts the graders\' login')
        else:
            r.fail(g, 'RocketChat accepts the graders\' login', 'SERVICE-AUTH', err)
        try:
            import redis
            rc = redis.Redis(host='localhost', port=6379, password='theagentcompany', socket_timeout=5)
            r.ok(g, 'NPC store (Redis) answers', f'{rc.dbsize()} keys')
        except Exception as e:
            r.fail(g, 'NPC store (Redis) answers', 'SERVICE-DOWN', str(e)[:160])

    npcs = ctx.get('npcs') or []
    if npcs:
        creds = json.loads((BASE_IMAGE_DIR / 'npc' / 'npc_credential.json').read_text(encoding='utf-8'))
        bad = []
        for name in npcs:
            c = creds.get(name)
            if not c:
                bad.append(f'{name}: no credentials')
                continue
            hdr, err = rc_login(c['username'], c['password'])
            if not hdr:
                bad.append(f'{name}: {err}')
        if bad:
            r.fail(g, f'NPC coworkers can log in ({len(npcs)})', 'SERVICE-AUTH', '; '.join(bad)[:240])
        else:
            r.ok(g, f'NPC coworkers can log in ({len(npcs)})', ', '.join(npcs))


# --------------------------------------------------------------------------- 4. clean state

def fp_gitlab():
    def collect(headers):
        projects, page = [], 1
        while True:
            resp, err = http('GET', f'{GITLAB}/api/v4/projects?per_page=100&page={page}&order_by=id',
                             headers=headers)
            if resp is None or resp.status_code != 200:
                return None
            batch = resp.json()
            projects += batch
            if len(batch) < 100:
                break
            page += 1
        out = {}
        for p in projects:
            pid = p['id']
            c, _ = http('GET', f'{GITLAB}/api/v4/projects/{pid}/repository/commits?per_page=1', headers=headers)
            m, _ = http('GET', f'{GITLAB}/api/v4/projects/{pid}/merge_requests?state=all&per_page=1', headers=headers)
            i, _ = http('GET', f'{GITLAB}/api/v4/projects/{pid}/issues?state=all&per_page=1', headers=headers)
            out[p['path_with_namespace']] = {
                'head': (c.json()[0]['id'] if c is not None and c.status_code == 200 and c.json() else None),
                'merge_requests': (m.headers.get('X-Total') if m is not None else None),
                'issues': (i.headers.get('X-Total') if i is not None else None),
            }
        return out

    fp = {'public': collect({})}
    tok = collect({'PRIVATE-TOKEN': GRADER.GITLAB_ACCESS_TOKEN})
    if tok is not None:
        fp['all'] = tok
    return fp


def fp_owncloud():
    body = ('<?xml version="1.0"?><d:propfind xmlns:d="DAV:"><d:prop>'
            '<d:getcontentlength/><d:resourcetype/></d:prop></d:propfind>')
    resp, err = http('PROPFIND', f'{OWNCLOUD}/remote.php/webdav/', timeout=120, data=body,
                     headers={'Depth': 'infinity'}, auth=(GRADER.OWNCLOUD_USERNAME, GRADER.OWNCLOUD_PASSWORD))
    if resp is None or resp.status_code != 207:
        return None
    ns = {'d': 'DAV:'}
    files = {}
    for el in ET.fromstring(resp.content).findall('d:response', ns):
        href = requests.utils.unquote(el.findtext('d:href', '', ns))
        size = el.findtext('.//d:getcontentlength', None, ns)
        files[href] = int(size) if size else 'dir'
    return {'files': files}


def fp_plane():
    H = {'x-api-key': GRADER.PLANE_API_KEY}
    base = f'{PLANE}/api/v1/workspaces/{GRADER.PLANE_WORKSPACE_SLUG}'
    resp, _ = http('GET', f'{base}/projects/', headers=H)
    if resp is None or resp.status_code != 200:
        return None
    data = resp.json()
    out = {}
    for p in (data.get('results', data) if isinstance(data, dict) else data):
        issues, cursor = [], None
        while True:
            url = f"{base}/projects/{p['id']}/issues/?per_page=100" + (f'&cursor={cursor}' if cursor else '')
            ir, _ = http('GET', url, headers=H)
            if ir is None or ir.status_code != 200:
                issues = None
                break
            j = ir.json()
            issues += j.get('results', [])
            if not j.get('next_page_results'):
                break
            cursor = j.get('next_cursor')
        rows = None if issues is None else sorted(
            json.dumps([i.get('name'), i.get('state'), i.get('priority'), sorted(i.get('assignees') or []),
                        sorted(i.get('labels') or []), i.get('start_date'), i.get('target_date')])
            for i in issues)
        counts = {}
        for kind in ('cycles', 'modules'):
            cr, _ = http('GET', f"{base}/projects/{p['id']}/{kind}/", headers=H)
            if cr is not None and cr.status_code == 200:
                cj = cr.json()
                counts[kind] = len(cj.get('results', cj) if isinstance(cj, dict) else cj)
        out[p.get('identifier') or p['id']] = {
            'issues': None if rows is None else len(rows),
            'issues_digest': None if rows is None else sha256('\n'.join(rows).encode())[:16],
            **counts,
        }
    return out


def fp_rocketchat():
    hdr, _ = rc_login(*RC_ADMIN)
    if not hdr:
        return None
    rooms, _ = http('GET', f'{ROCKETCHAT}/api/v1/rooms.adminRooms?count=1000', headers=hdr)
    users, _ = http('GET', f'{ROCKETCHAT}/api/v1/users.list?count=1000', headers=hdr)
    if rooms is None or users is None or rooms.status_code != 200 or users.status_code != 200:
        return None
    rmap = {}
    for x in rooms.json().get('rooms', []):
        key = x.get('name') or ','.join(sorted(x.get('usernames') or []))
        rmap[f"{x.get('t')}:{key}"] = x.get('msgs')
    return {'rooms': rmap, 'users': sorted(u.get('username') for u in users.json().get('users', []))}


def fp_redis():
    try:
        import redis
        rc = redis.Redis(host='localhost', port=6379, password='theagentcompany', socket_timeout=10)
        groups = {}
        for key in rc.scan_iter(count=1000):
            k = key.decode(errors='replace')
            prefix = k.rsplit(':', 1)[0] if ':' in k else k
            groups[prefix] = groups.get(prefix, 0) + 1
        return {'key_groups': groups}
    except Exception:
        return None


FINGERPRINTS = {'gitlab': fp_gitlab, 'owncloud': fp_owncloud, 'plane': fp_plane,
                'rocketchat': fp_rocketchat, 'redis': fp_redis}


def state_components(services):
    comps = list(services)
    if 'rocketchat' in services:
        comps.append('redis')   # NPC profiles live here; reset together with RocketChat
    return comps


def diff(a, b, path='', out=None):
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a:
                out.append(f'{path}{k}: added')
            elif k not in b:
                out.append(f'{path}{k}: missing')
            else:
                diff(a[k], b[k], f'{path}{k}.', out)
    elif a != b:
        out.append(f'{path.rstrip(".")}: {str(a)[:40]} -> {str(b)[:40]}')
    return out


def compare(comp, base, cur):
    if comp == 'gitlab':   # token view is optional (absent while the token is expired)
        base = {k: v for k, v in base.items() if k in cur}
        cur = {k: v for k, v in cur.items() if k in base}
    return diff(base, cur)


def reset_service(r, g, svc):
    t0 = time.time()
    resp, err = http('POST', f'{API}/api/reset-{svc}', timeout=1800)
    if resp is None or resp.status_code >= 400:
        r.fail(g, f'Reset {svc}', 'SERVICE-DOWN', err or f'HTTP {resp.status_code}')
        return False
    if svc in ('plane', 'rocketchat'):          # these resets run in the background
        drop_deadline = time.time() + 90
        while time.time() < drop_deadline and health(svc, 20)[0] == 200:
            time.sleep(5)
    deadline = time.time() + 1200
    while time.time() < deadline:
        if health(svc, 60)[0] == 200:
            if svc == 'gitlab':   # the reset restored the image's expired root-token
                sh(['bash', '/opt/tac-docker/harness/renew_gitlab_token.sh'], 600)
            r.ok(g, f'Reset {svc}', f'healthy again after {time.time() - t0:.0f}s')
            return True
        time.sleep(10)
    r.fail(g, f'Reset {svc}', 'SERVICE-DOWN', 'not healthy 20 min after reset')
    return False


def check_state(r: Report, services, ctx, args):
    g = 'Clean state'
    p = sh(['docker', 'ps', '--format', '{{.Names}}|{{.Image}}'], 30)
    leftovers = [ln.split('|')[0] for ln in p.stdout.splitlines()
                 if ln.startswith('openhands-runtime')
                 or ('ghcr.io/theagentcompany/' in ln and '-image:' in ln and '/servers-' not in ln)]
    if leftovers:
        r.fail(g, 'No leftover task or agent containers', 'STATE-LEAK',
               f'{leftovers}: their NPC bots could still answer the new task')
    else:
        r.ok(g, 'No leftover task or agent containers')

    task = ctx.get('task')
    if task:
        out_dir = Path(args.outputs_path)
        old = out_dir / f'eval_{task}-image.json'
        if old.exists():
            r.warn(g, 'No old result for this task', 'STATE-LEAK', f'{old} exists: tac-run-eval will skip the task')
        else:
            r.ok(g, 'No old result for this task')
        shared = Path(os.environ.get('TAC_SHARED_DIR', '/tmp/tac-shared'))
        stale = [f.name for f in shared.glob(f'*{task}-image*')] if shared.is_dir() else []
        if stale:
            r.warn(g, 'Shared dir has no stale files', 'STATE-LEAK', f'{stale} (left by an interrupted run)')

    comps = state_components(services)
    if not comps:
        r.skip(g, 'Service state vs golden baseline', 'task needs no services')
        return

    if args.reset:
        for svc in services:
            reset_service(r, g, svc)

    baseline = json.loads(BASELINE_PATH.read_text()) if BASELINE_PATH.exists() else {}
    if args.save_baseline:
        saved = {}
        for comp in comps:
            fp = FINGERPRINTS[comp]()
            if fp is None:
                r.fail(g, f'Record {comp} baseline', 'SERVICE-DOWN', 'could not read service state')
                continue
            saved[comp] = fp
            r.fingerprints[comp] = fp
        baseline.setdefault('components', {}).update(saved)
        baseline['recorded_at'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
        baseline['server_images'] = r.env.get('server_images', {})
        BASELINE_PATH.parent.mkdir(parents=True, exist_ok=True)
        BASELINE_PATH.write_text(json.dumps(baseline, indent=1, sort_keys=True))
        r.ok(g, f'Golden baseline saved ({", ".join(saved)})', str(BASELINE_PATH))
        return

    base = baseline.get('components', {})
    for comp in comps:
        name = f'{comp} state matches golden baseline'
        if comp not in base:
            r.warn(g, name, 'STATE-LEAK', 'no baseline recorded: run tac-preflight --all --save-baseline')
            continue
        # async resets (RocketChat restore, NPC reload) may still be finishing: retry for a while
        deadline = time.time() + (300 if args.reset else 0)
        while True:
            cur = FINGERPRINTS[comp]()
            diffs = None if cur is None else compare(comp, base[comp], cur)
            if (cur is not None and not diffs) or time.time() >= deadline:
                break
            time.sleep(15)
        if cur is not None:
            r.fingerprints[comp] = cur
        if cur is None:
            r.fail(g, name, 'SERVICE-DOWN', 'could not read service state')
        elif not diffs:
            r.ok(g, name, 'identical' + (' after reset' if args.reset else ''))
        elif args.reset:
            r.fail(g, name, 'STATE-LEAK', f'{len(diffs)} differences after reset: ' + '; '.join(diffs[:4]))
        else:
            r.warn(g, name, 'STATE-LEAK', f'{len(diffs)} differences (task init resets it; use --reset '
                   'to verify): ' + '; '.join(diffs[:3]))


# --------------------------------------------------------------------------- 5. task and models

TASK_IMAGE_SCRIPT = r'''
import base64, hashlib, json, os
out = {"missing": []}
for p in ["/utils/init.sh", "/utils/eval.py", "/utils/evaluator.py.enc", "/utils/dependencies.yml",
          "/instruction/task.md"]:
    if not os.path.exists(p):
        out["missing"].append(p)
try:
    raw = open("/instruction/task.md", "rb").read()
    out["task_md_sha256"] = hashlib.sha256(raw).hexdigest()
    letters = [c for c in raw.decode("utf-8") if c.isalpha()]
    out["bengali_fraction"] = round(sum("ঀ" <= c <= "৿" for c in letters) / max(len(letters), 1), 3)
except Exception as e:
    out["task_md_error"] = str(e)
try:   # same key handling as /utils/eval.py, but never written to disk
    from cryptography.fernet import Fernet
    key = (os.environ["DECRYPTION_KEY"].encode() + b"\0" * 32)[:32]
    plain = Fernet(base64.urlsafe_b64encode(key)).decrypt(open("/utils/evaluator.py.enc", "rb").read())
    compile(plain, "evaluator.py", "exec")
    out["evaluator"] = "ok" if b"def grade_checkpoints" in plain else "no grade_checkpoints()"
except Exception as e:
    out["evaluator"] = f"{type(e).__name__}: {e}"
try:
    out["dependencies"] = open("/utils/dependencies.yml").read()
except Exception:
    pass
from importlib import metadata
out["versions"] = {}
for pkg in ("litellm", "sotopia", "rocketchat_API"):
    try:
        out["versions"][pkg] = metadata.version(pkg)
    except Exception:
        pass
print("PREFLIGHT_JSON " + json.dumps(out))
'''

# The graders' LLM path: common.llm_complete() with the task image's own LiteLLM
GRADER_LLM_SCRIPT = r'''
import json, os, time, litellm
t = time.time()
r = litellm.completion(api_key=os.environ["LITELLM_API_KEY"], base_url=os.environ["LITELLM_BASE_URL"],
                       model=os.environ["LITELLM_MODEL"],
                       messages=[{"role": "user", "content": "Reply with the single word OK."}])
print("PREFLIGHT_JSON " + json.dumps({"seconds": round(time.time() - t, 1),
                                      "reply": (r.choices[0].message.content or "")[:40]}))
'''

# The NPC path: npc/run_one_npc.py -> sotopia "custom/<model>@<base_url>" (OpenAI-compatible)
NPC_LLM_SCRIPT = r'''
import json, os, time
os.environ["CUSTOM_API_KEY"] = os.environ["LITELLM_API_KEY"]
m = os.environ["LITELLM_MODEL"]
m = m[7:] if m.startswith("openai/") else m
from sotopia.generation_utils.generate import obtain_chain
chain = obtain_chain(f"custom/{m}@{os.environ['LITELLM_BASE_URL']}", "Reply with the single word {word}.",
                     ["word"], temperature=0.0, max_retries=1)
t = time.time()
out = chain.invoke({"word": "OK"})
print("PREFLIGHT_JSON " + json.dumps({"seconds": round(time.time() - t, 1), "reply": str(out.content)[:40]}))
'''


def language_of(fraction):
    return 'bn' if fraction is not None and fraction > 0.3 else 'en'


def agent_tool_names(image, task):
    """The tool list OpenHands will register, built from run_eval.get_config (the real run config)."""
    import warnings
    warnings.filterwarnings('ignore')   # OpenHands' pydub import is noisy and irrelevant here
    sys.path.insert(0, str(EVAL_DIR))
    import run_eval
    import openhands.agenthub  # noqa: F401  registers CodeActAgent
    from openhands.controller.agent import Agent
    from openhands.core.config import LLMConfig
    cfg = run_eval.get_config(image, f'{task}-image', '/tmp', LLMConfig())
    agent_cls = Agent.get_cls(cfg.default_agent)
    stub = types.SimpleNamespace(config=cfg.get_agent_config(cfg.default_agent), llm=None)
    names = [t['function']['name'] for t in agent_cls._get_tools(stub)]
    return names, cfg


def ensure_image(image, no_pull):
    """Pull the task image if missing; returns an error string or None."""
    if sh(['docker', 'image', 'inspect', image], 30).returncode == 0:
        return None
    if no_pull:
        return f'{image} not pulled (--no-pull)'
    print(f'pulling {image} ...', flush=True)
    p = sh(['docker', 'pull', image], 1800)
    return None if p.returncode == 0 else f'pull failed: {p.stderr.strip()[-160:]}'


def init_env_received(image, hostname):
    """Run the exact command run_eval.init_task_env() builds, with init.sh swapped for `env`
    and dummy LLM values, and return the variables init.sh would actually receive."""
    import logging
    import warnings
    warnings.filterwarnings('ignore')
    sys.path.insert(0, str(EVAL_DIR))
    import run_eval
    from openhands.core.config import LLMConfig
    captured = {}

    class CaptureRuntime:
        def run_action(self, action):
            captured['cmd'] = action.command
            return types.SimpleNamespace(exit_code=0)

    oh_logger = logging.getLogger('openhands')
    level = oh_logger.level
    oh_logger.setLevel(logging.ERROR)
    try:
        run_eval.init_task_env(CaptureRuntime(), hostname,
                               LLMConfig(model='pf-model', base_url='http://pf-base', api_key='pf-key'))
    finally:
        oh_logger.setLevel(level)
    cmd = captured['cmd'].replace('bash /utils/init.sh', 'env').replace('sudo ', '')
    p = sh(['docker', 'run', '--rm', '--entrypoint', 'bash', image, '-c', cmd], 120)
    seen = dict(ln.split('=', 1) for ln in p.stdout.splitlines() if '=' in ln)
    want = {'SERVER_HOSTNAME': hostname, 'LITELLM_API_KEY': 'pf-key',
            'LITELLM_BASE_URL': 'http://pf-base', 'LITELLM_MODEL': 'pf-model'}
    return [k for k, v in want.items() if seen.get(k) != v]


def check_task(r: Report, ctx, args):
    g = 'Task and agent'
    task, image = ctx.get('task'), ctx['image']
    if not task:
        r.skip(g, 'Task image', f'no --task given; using {image} for container checks')
    if ctx.get('image_error'):
        r.fail(g, 'Task image present', 'ENV-NET' if 'pull failed' in ctx['image_error'] else 'TASK-SETUP',
               ctx['image_error'])
        return False
    p = sh(['docker', 'image', 'inspect', '--format', '{{.Id}}|{{join .RepoDigests ","}}', image], 30)
    img_id, digests = (p.stdout.strip().split('|') + [''])[:2]
    r.task.update({'name': task, 'image': image, 'image_id': img_id, 'repo_digests': digests})
    r.ok(g, 'Task image present', f'{image} ({img_id[7:19]})')

    out, err = run_in_image(image, TASK_IMAGE_SCRIPT, env_names=['DECRYPTION_KEY'],
                            extra_env={'DECRYPTION_KEY': DECRYPTION_KEY})
    if out is None:
        r.fail(g, 'Task image contents', 'TASK-SETUP', err)
        return False
    r.task['image_versions'] = out.get('versions', {})
    if out['missing']:
        r.fail(g, 'Task files present', 'TASK-SETUP', f"missing {out['missing']}")
    else:
        r.ok(g, 'Task files present', 'init.sh, eval.py, evaluator, instruction')
    if out.get('evaluator') == 'ok':
        r.ok(g, 'Evaluator decrypts and compiles', 'grade_checkpoints() found')
    else:
        r.fail(g, 'Evaluator decrypts and compiles', 'TASK-SETUP', out.get('evaluator', 'unknown'))

    if task and out.get('dependencies') is not None:
        image_deps = sorted(yaml.safe_load(out['dependencies']) or [])
        if image_deps != sorted(ctx['repo_deps']):
            r.warn(g, 'Image dependencies match repo', 'TASK-SETUP',
                   f'image {image_deps} vs repo {sorted(ctx["repo_deps"])}: scope follows the image')
        r.task['dependencies'] = image_deps

    # instruction actually given to the agent: the image's, or an override (e.g. a Bangla translation)
    if args.instruction:
        raw = Path(args.instruction).read_bytes()
        letters = [c for c in raw.decode('utf-8') if c.isalpha()]
        frac = round(sum('ঀ' <= c <= '৿' for c in letters) / max(len(letters), 1), 3)
        instr = {'source': args.instruction, 'sha256': sha256(raw), 'bengali_fraction': frac}
    else:
        instr = {'source': '/instruction/task.md (image)', 'sha256': out.get('task_md_sha256'),
                 'bengali_fraction': out.get('bengali_fraction')}
    instr['language'] = language_of(instr['bengali_fraction'])
    r.task['instruction'] = instr
    detail = f"{instr['language']} ({instr['bengali_fraction']:.0%} Bengali letters), sha256 {str(instr['sha256'])[:12]}"
    if args.lang and args.lang != instr['language']:
        r.fail(g, 'Instruction language', 'TASK-SETUP', f'expected {args.lang}, got {detail}')
    else:
        r.ok(g, 'Instruction language', detail)

    try:
        names, cfg = agent_tool_names(image, task or 'example')
        r.task['agent_tools'] = names
        r.task['max_iterations'] = cfg.max_iterations
        r.task['max_budget_per_task'] = cfg.max_budget_per_task
        if 'browser' in names:
            r.ok(g, 'Agent tools registered', ', '.join(names))
        else:
            r.fail(g, 'Agent tools registered', 'TASK-SETUP', f'browser tool missing: {names}')
        r.ok(g, 'Run budget recorded', f'max_iterations={cfg.max_iterations}, max_budget=${cfg.max_budget_per_task}')
    except Exception as e:
        r.fail(g, 'Agent tools registered', 'TASK-SETUP', f'{type(e).__name__}: {str(e)[:160]}')

    name = 'init.sh receives SERVER_HOSTNAME and LLM settings'
    try:
        missing = init_env_received(image, args.server_hostname)
        if missing:
            r.fail(g, name, 'TASK-SETUP',
                   f'run_eval.py init command drops {missing}: hostname mapping and NPCs would break')
        else:
            r.ok(g, name, 'checked with the real run_eval.py command')
    except Exception as e:
        r.fail(g, name, 'TASK-SETUP', f'{type(e).__name__}: {str(e)[:160]}')
    return True


def check_llms(r: Report, ctx, args):
    g = 'Models'
    if args.no_llm:
        r.skip(g, 'LLM checks', '--no-llm')
        return
    path = EVAL_DIR / 'config.toml'
    if not path.exists():
        r.fail(g, 'config.toml present', 'LLM', f'{path} missing')
        return
    llm = tomllib.loads(path.read_text(encoding='utf-8')).get('llm', {})
    sections = {}
    for role, name in (('agent', args.agent_llm_config), ('env', args.env_llm_config)):
        sec = llm.get(name)
        if not sec:
            r.fail(g, f'[llm.{name}] configured', 'LLM', 'section missing in config.toml')
        elif any(str(sec.get(k, '')).strip() in ('', 'REPLACE_ME') for k in ('model', 'api_key')):
            r.fail(g, f'[llm.{name}] configured', 'LLM', 'model or api_key still a placeholder')
        else:
            sections[role] = sec
            r.task.setdefault('models', {})[role] = sec['model']
            r.ok(g, f'[llm.{name}] configured', sec['model'])

    if 'agent' in sections:
        import litellm
        sec = sections['agent']
        t0 = time.time()
        try:
            resp = litellm.completion(model=sec['model'], base_url=sec.get('base_url') or None,
                                      api_key=sec['api_key'], timeout=120, num_retries=0, max_tokens=64,
                                      messages=[{'role': 'user', 'content': 'Reply with the single word OK.'}])
            r.ok(g, 'Agent LLM answers', f'{time.time() - t0:.1f}s, reply {str(resp.choices[0].message.content)[:20]!r}')
        except Exception as e:
            r.fail(g, 'Agent LLM answers', 'LLM', f'{type(e).__name__}: {str(e)[:180]}')
        window = sec.get('max_input_tokens')
        if not window:
            try:
                window = litellm.get_model_info(sec['model']).get('max_input_tokens')
            except Exception:
                window = None
        r.task['agent_context_window'] = window
        if window:
            r.ok(g, 'Agent context window known', f'{window} tokens')
        else:
            r.warn(g, 'Agent context window known', 'LLM',
                   'unknown: set max_input_tokens in config.toml so context overflow can be told apart')

    if 'env' in sections:
        sec = sections['env']
        if not sec.get('base_url'):
            r.fail(g, 'Environment LLM base_url set', 'LLM',
                   'run_eval.py passes LITELLM_BASE_URL=None to the task container without it')
            return
        env = {'LITELLM_API_KEY': sec['api_key'], 'LITELLM_BASE_URL': str(sec['base_url']),
               'LITELLM_MODEL': sec['model']}
        names = list(env)
        out, err = run_in_image(ctx['image'], GRADER_LLM_SCRIPT, names, env, timeout=240)
        if out:
            r.ok(g, 'Env LLM answers graders (task image LiteLLM)', f"{out['seconds']}s, reply {out['reply'][:20]!r}")
        else:
            r.fail(g, 'Env LLM answers graders (task image LiteLLM)', 'LLM', err)
        out, err = run_in_image(ctx['image'], NPC_LLM_SCRIPT, names, env, timeout=240)
        name = 'Env LLM answers NPCs (sotopia, OpenAI-compatible)'
        if out:
            r.ok(g, name, f"{out['seconds']}s, reply {out['reply'][:20]!r}")
        elif ctx.get('npcs'):
            r.fail(g, name, 'LLM', f'{err}: NPC coworkers would stay silent')
        else:
            r.warn(g, name, 'LLM', f'{err} (this task has no NPCs)')


# --------------------------------------------------------------------------- 6. rehearsal

def obs_tail(obs, n=3):
    lines = [ln for ln in str(getattr(obs, 'content', '') or '').splitlines()
             if ln.strip() and not ln.startswith('[')]
    return ' | '.join(lines[-n:])[:260]


def reset_jobs_running():
    """Reset jobs the api-server is still running in background threads (make/mongorestore/compose)."""
    p = sh(['docker', 'top', 'api-server'], 20)
    return [ln.split(None, 7)[-1][:80] for ln in p.stdout.splitlines()[1:]
            if any(k in ln for k in ('make reset', 'restore.sh', 'mongorestore', 'docker compose', 'setup.sh'))]


def check_rehearsal(r: Report, ctx, args):
    """Drive run_eval.py's own functions exactly as a real run does, minus the agent."""
    import logging
    import shutil
    import warnings
    warnings.filterwarnings('ignore')
    g = 'Rehearsal (real run path, no agent)'
    os.chdir(EVAL_DIR)                       # get_llm_config_arg() reads ./config.toml
    sys.path.insert(0, str(EVAL_DIR))
    import run_eval
    from openhands.core.config import get_llm_config_arg
    from openhands.utils.async_utils import call_async_from_sync
    # OpenHands logs every command at INFO, including init's env LLM key: keep that out
    logging.getLogger('openhands').setLevel(logging.WARNING)

    agent_llm = get_llm_config_arg(args.agent_llm_config)
    env_llm = get_llm_config_arg(args.env_llm_config)
    image = ctx['image']
    short = image.split('/')[-1].split(':')[0]
    shared = Path(os.environ.get('TAC_SHARED_DIR', '/tmp/tac-shared')) / f'rehearsal-{os.getpid()}'
    shared.mkdir(parents=True, exist_ok=True)
    runtime = None
    last = {}
    try:
        t0 = time.time()
        try:
            config = run_eval.get_config(image, short, str(shared), agent_llm)
            runtime = run_eval.create_runtime(config)
            call_async_from_sync(runtime.connect)
        except Exception as e:
            r.fail(g, 'Agent runtime starts', 'HARNESS', f'{type(e).__name__}: {str(e)[:220]}')
            return
        r.ok(g, 'Agent runtime starts', f'ready after {time.time() - t0:.0f}s')

        real_run_action = runtime.run_action

        def recording(action):
            last['obs'] = real_run_action(action)
            return last['obs']
        runtime.run_action = recording

        t0 = time.time()
        try:
            run_eval.init_task_env(runtime, args.server_hostname, env_llm)
        except AssertionError:
            o = last.get('obs')
            r.fail(g, 'Task setup (init.sh) succeeds', 'HARNESS',
                   f"exit {getattr(o, 'exit_code', '?')}: {obs_tail(o)}")
            return
        r.ok(g, 'Task setup (init.sh) succeeds', f'{time.time() - t0:.0f}s, services reset by the task itself')

        # init.sh asks api-server to reset services, but RocketChat/Plane resets run in background
        # threads and init.sh's own health wait can pass before they even start. The agent starts
        # right after init.sh returns, so measure how long the resets keep running after that.
        t_ret = time.time()
        jobs = reset_jobs_running()
        seen = list(jobs)
        while jobs and time.time() - t_ret < 900:
            time.sleep(2)
            jobs = reset_jobs_running()
            seen += [j for j in jobs if j not in seen]
        lag = time.time() - t_ret
        r.task['reset_lag_after_init_s'] = round(lag, 1)
        if seen:
            r.fail(g, 'Service resets done when setup returns', 'HARNESS',
                   f'resets kept running {lag:.0f}s after init.sh returned ({"; ".join(seen[:2])}): '
                   f'the agent would start on a half-reset environment')
        else:
            r.ok(g, 'Service resets done when setup returns')

        npcs = ctx.get('npcs') or []
        if npcs:
            from openhands.events.action import CmdRunAction
            time.sleep(5)
            obs = runtime.run_action(CmdRunAction(
                command="ps -eo comm=,args= | awk '$1 ~ /^python/ && /run_one_npc[.]py/' | wc -l"))
            try:
                alive = int(str(obs.content).strip().splitlines()[0])
            except (ValueError, IndexError):
                alive = -1
            r.task['npc_processes_alive'] = alive
            if alive == len(npcs):
                r.ok(g, f'NPC coworkers running after setup ({alive}/{len(npcs)})')
            else:
                r.fail(g, f'NPC coworkers running after setup ({alive}/{len(npcs)})', 'HARNESS',
                       'NPC processes died during setup: coworkers would never answer')

        deps = run_eval.load_dependencies(runtime)
        # same as run_eval.py: on a failed login, run init again and retry once
        try:
            run_eval.pre_login(runtime, deps, save_screenshots=False)
            login_note = ''
        except Exception as first:
            try:
                run_eval.init_task_env(runtime, args.server_hostname, env_llm)
                run_eval.pre_login(runtime, deps, save_screenshots=False)
                login_note = f' (second try, as run_eval.py does; first failed: {str(first)[:80]})'
            except Exception as e:
                r.fail(g, 'Browser logs in to the services', 'HARNESS',
                       f'failed twice, as a real run would: {type(e).__name__}: {str(e)[:160]}')
                return
        r.ok(g, 'Browser logs in to the services', (', '.join(deps) or 'none needed') + login_note)

        (shared / f'traj_{short}.json').write_text('[]')
        try:
            run_eval.run_evaluator(runtime, env_llm, f'/outputs/traj_{short}.json', f'/outputs/eval_{short}.json')
        except AssertionError:
            r.fail(g, 'Grader runs on the handed-over trajectory', 'HARNESS', obs_tail(last.get('obs')))
            return
        result_file = shared / f'eval_{short}.json'
        if not result_file.exists():
            r.fail(g, 'Grader runs on the handed-over trajectory', 'HARNESS',
                   'result never reached the harness: shared dir not shared with the runtime')
            return
        result = json.loads(result_file.read_text())
        score = result.get('final_score', {})
        r.task['do_nothing_score'] = score
        r.ok(g, 'Grader runs on the handed-over trajectory',
             f"{len(result.get('checkpoints', []))} checkpoints, result returned through the shared dir")
        if score.get('result'):
            r.warn(g, 'Do-nothing agent scores 0', 'TASK-SETUP',
                   f"grader gives {score['result']}/{score.get('total')} with no agent action: report it "
                   f"as this task's trivial baseline")
        else:
            r.ok(g, 'Do-nothing agent scores 0', f"0/{score.get('total')}")
    finally:
        if runtime is not None:
            name = getattr(runtime, 'container_name', None)
            try:
                runtime.close()
            except Exception:
                pass
            if name:
                sh(['docker', 'rm', '-f', name], 60)
        shutil.rmtree(shared, ignore_errors=True)


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--task', help='task name, e.g. admin-make-spreadsheet (scope comes from its dependencies.yml)')
    for svc in SERVICES:
        ap.add_argument(f'--{svc}', action='store_true', help=f'include {svc}')
    ap.add_argument('--all', action='store_true', help='include all four services')
    ap.add_argument('--reset', action='store_true', help='reset in-scope services, then verify the golden baseline')
    ap.add_argument('--save-baseline', action='store_true', help='record the current state as the golden baseline')
    ap.add_argument('--rehearse', action='store_true',
                    help='run the real harness path (runtime, init.sh, browser login, grader) with no agent')
    ap.add_argument('--agent-llm-config', default='agent')
    ap.add_argument('--env-llm-config', default='env')
    ap.add_argument('--no-llm', action='store_true', help='skip model checks')
    ap.add_argument('--instruction', help='instruction file the agent will get, if it replaces the image\'s task.md')
    ap.add_argument('--lang', choices=['en', 'bn'], help='fail unless the instruction is in this language')
    ap.add_argument('--version', default='1.0.0', help='task image version')
    ap.add_argument('--server-hostname', default='127.0.0.1',
                    help='SERVER_HOSTNAME given to init.sh (localhost breaks when it resolves to IPv6)')
    ap.add_argument('--no-pull', action='store_true', help='do not pull a missing task image')
    ap.add_argument('--outputs-path', default=str(EVAL_DIR / 'outputs'))
    ap.add_argument('--json-out', help='report path (default: <outputs>/preflight/<name>_<time>.json)')
    args = ap.parse_args()

    r = Report()
    ctx = {'task': args.task}
    services = {s for s in SERVICES if getattr(args, s)} | (set(SERVICES) if args.all else set())
    if args.task:
        tdir = TASKS_DIR / args.task.removesuffix('-image')
        ctx['task'] = tdir.name
        if not tdir.is_dir():
            print(f'Unknown task: {tdir.name} (no {tdir})')
            return 1
        ctx['repo_deps'] = yaml.safe_load((tdir / 'dependencies.yml').read_text(encoding='utf-8')) or []
        services |= set(ctx['repo_deps'])
        if (tdir / 'scenarios.json').exists():
            ctx['npcs'] = list(json.loads((tdir / 'scenarios.json').read_text(encoding='utf-8')))
            services.add('rocketchat')
        ctx['image'] = f'ghcr.io/theagentcompany/{tdir.name}-image:{args.version}'
    else:
        ctx['image'] = EXAMPLE_IMAGE
        if not services:
            services = set(SERVICES)
    services = [s for s in SERVICES if s in services]

    started = datetime.now(timezone.utc)
    print(f"TheAgentCompany preflight  {started.isoformat(timespec='seconds')}")
    print(f"task: {ctx['task'] or '-'}   services: {', '.join(services) or 'none'}"
          f"{'   npcs: ' + ', '.join(ctx['npcs']) if ctx.get('npcs') else ''}"
          f"{'   (with reset)' if args.reset else ''}")

    if check_machine(r):
        ctx['image_error'] = ensure_image(ctx['image'], args.no_pull)
        check_network(r, services, None if ctx['image_error'] else ctx['image'], args.server_hostname)
        check_services(r, services, ctx)
        check_state(r, services, ctx, args)
        if not args.save_baseline:
            check_task(r, ctx, args)
            check_llms(r, ctx, args)
            if args.rehearse:
                if r.failures:
                    r.skip('Rehearsal (real run path, no agent)', 'Rehearsal', 'skipped: earlier checks failed')
                elif args.no_llm:
                    r.skip('Rehearsal (real run path, no agent)', 'Rehearsal', 'needs the LLM config (--no-llm given)')
                else:
                    check_rehearsal(r, ctx, args)

    fails = r.failures
    warns = [c for c in r.checks if c.status == 'WARN']
    labels = sorted({c.label for c in fails})
    verdict = 'PASSED' if not fails else 'FAILED'
    report = {
        'verdict': verdict, 'failed_labels': labels,
        'started': started.isoformat(timespec='seconds'),
        'finished': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'args': vars(args), 'scope': services, 'npcs': ctx.get('npcs', []),
        'environment': r.env, 'task': r.task,
        'baseline_sha256': sha256(BASELINE_PATH.read_bytes()) if BASELINE_PATH.exists() else None,
        'state_fingerprints': r.fingerprints,
        'checks': [asdict(c) for c in r.checks],
    }
    out = Path(args.json_out) if args.json_out else (
        Path(args.outputs_path) / 'preflight' / f"{ctx['task'] or 'scope'}_{started.strftime('%Y%m%dT%H%M%SZ')}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, default=str))

    print()
    if not fails:
        print(f'PREFLIGHT PASSED: environment verified ({len(r.checks)} checks, {len(warns)} warnings)')
    else:
        print(f'PREFLIGHT FAILED: {len(fails)} environment issue(s) [{", ".join(labels)}]. '
              'Do not count this run as an agent failure.')
        for c in fails:
            print(f'  - {c.label}: {c.name}: {c.detail}')
    print(f'report: {out}')
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
