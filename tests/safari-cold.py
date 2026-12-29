"""Start Safari on a disposable, already booted iOS simulator. See tracking/web-ux.md."""
import argparse
from datetime import datetime
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import statistics
import subprocess
import threading
import time
from urllib.parse import urlparse


SITE = Path('build/site').resolve()
MIME = {'.html':'text/html', '.css':'text/css', '.mjs':'text/javascript',
        '.wasm':'application/wasm', '.png':'image/png', '.jpg':'image/jpeg'}


@contextmanager
def serve(live):
    calls = []
    if live:
        yield 'https://bloodmoonastro.com/app/',calls
        return

    class Files(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            path = urlparse(self.path).path
            calls.append(path)
            if path == '/app/':
                path = '/app/index.html'
            file = (SITE/path.lstrip('/')).resolve()
            if SITE not in file.parents or file.suffix not in MIME or not file.is_file():
                self.send_error(404)
                return
            body = file.read_bytes()
            self.send_response(200)
            self.send_header('Content-type',MIME[file.suffix])
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(('127.0.0.1',0),Files) as server:
        thread = threading.Thread(target=server.serve_forever,args=(.05,))
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}/app/',calls
        finally:
            server.shutdown()
            thread.join()


def crashes(device, since):
    folder = Path.home()/'Library/Logs/DiagnosticReports'
    for path in folder.glob('*WebContent*.ips'):
        if path.stat().st_mtime < since:
            continue
        report = path.read_text()
        if device not in report:
            continue
        # Older reports can be updated while Safari is running. Count
        # capture time, and fail closed for an unreadable diagnostic.
        stamp = json.loads(report.split('\n',1)[1])['captureTime']
        if datetime.strptime(stamp,'%Y-%m-%d %H:%M:%S.%f %z').timestamp() >= since:
            return True
    return False


def ready_nodes(tree):
    """Report only recognized roles, marker membership and geometry."""
    result = []
    for line in tree.splitlines():
        if 'Ready' not in line:
            continue
        role = re.search(r'\b(text|status|button|group|link|heading|switch|label) "', line)
        bounds = re.search(r'\((\d+),(\d+) (\d+)x(\d+)\)', line)
        result.append((role[1] if role else 'other', len(line), '"Ready"' in line,
                       'text "Ready"' in line, 'Local processing' in line,
                       bounds[0] if bounds else None))
    return result


def trial(args):
    def control(*params):
        command = ['node',args.runner,*params,'-d',args.device]
        result = subprocess.run(command,capture_output=True,timeout=12)
        if params[0]=='tap' and result.returncode:
            raise RuntimeError('Simulator did not dispatch the tap')
        return result.stdout.decode() if result.returncode==0 else ''

    def wait_for(*labels):
        began = time.monotonic()
        observed = []
        markers = ('Loading Orion', 'Processing', 'Cancel', 'Cannot load', 'Failed',
                   'Could not', 'Ready', 'Preview only · automatic stretch', 'offline')
        for _ in range(16):
            tree = control('ax','--refs','--text')
            # Log only known states of the test app, never a full screen tree.
            state = tuple(key for key in markers if key in tree) if tree else ('AX unavailable',)
            if not observed or state != observed[-1][1]:
                observed.append((round(time.monotonic()-began, 2), state))
            if 'A problem repeatedly' in tree:
                raise RuntimeError('Safari reported a failed page')
            if not args.live and '/engine.wasm' not in calls:
                continue
            if all(label in tree for label in labels):
                return tree
        missing=[x for x in labels if x not in tree]
        traffic = "live" if args.live else f"documents {calls.count('/app/')}, engines {calls.count('/engine.wasm')}"
        print('Ready nodes (role, length, exact label, exact text, privacy, bounds)', ready_nodes(tree))
        raise RuntimeError(f"Missing {missing}, {traffic}, states by elapsed seconds {observed}")

    # Terminate only MobileSafari in the explicitly named disposable simulator.
    cmd = ['xcrun','simctl']
    subprocess.run([*cmd,'terminate',args.device,'com.apple.mobilesafari'],
                   capture_output=True,timeout=15)
    with serve(args.live) as (url,calls):
        start = time.monotonic()
        subprocess.run([*cmd,'openurl',args.device,url],check=True,capture_output=True,timeout=15)
        tree = wait_for('text "Ready"', 'Orion.jpg', 'switch "Measure"',
                        'switch "Preview stretch" = "0"', args.revision)
        elapsed = time.monotonic()-start
        # Wait until Safari's opening animation has finished moving the
        # button. Tap once. A pending navigation can leave stale AX nodes.
        prior = None
        for _ in range(6):
            ref = re.search(r'(@e\d+) switch "Preview stretch" = "0" (\([^\n]+\))',tree)
            if ref and ref[2] == prior:
                break
            prior = ref[2] if ref else None
            tree = control('ax','--refs','--text')
        else:
            raise RuntimeError('Preview control did not settle')
        # Tap the reported center. Cached element references can expire
        # while MobileSafari finishes launching a new content process.
        screen = re.search(r'screen (\d+)x(\d+)',tree)
        bounds = re.fullmatch(r'\((\d+),(\d+) (\d+)x(\d+)\)',ref[2])
        if not screen or not bounds:
            raise RuntimeError('No simulator control bounds')
        x,y,w,h = map(int,bounds.groups())
        tx,ty = (x+w/2)/int(screen[1]),(y+h/2)/int(screen[2])
        if not (0 < tx < 1 and 0 < ty < 1 and w > 0 and h > 0):
            raise RuntimeError('Preview control outside the screen')
        control('tap',str(tx),str(ty))
        wait_for('switch "Preview stretch" = "1"', 'Preview only · automatic stretch',args.revision)
        if not args.live and (calls.count('/app/')!=1 or calls.count('/engine.wasm')!=1):
            raise RuntimeError(f"Document requests {calls.count('/app/')}, engine requests {calls.count('/engine.wasm')}")
        return elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('device',help='UDID of a disposable BloodMoon-Release-* simulator')
    parser.add_argument('runner',type=Path,help='Path to serve-sim-cli.js with its local server running')
    parser.add_argument('revision',help='Expected visible eight-character Git revision')
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--count',type=int,default=30)
    args = parser.parse_args()
    if args.count<1 or not re.fullmatch('[0-9a-f]{8}',args.revision):
        parser.error('Supply a positive trial count and short revision')
    info = json.loads(subprocess.check_output(['xcrun','simctl','list','devices','--json']))
    if not any(d['name'].startswith('BloodMoon-Release-') and d['udid']==args.device
               and d['state']=='Booted' for group in info['devices'].values() for d in group):
        parser.error('Expected an explicitly targeted, booted release simulator')
    since = time.time()
    times = []
    for i in range(args.count):
        times.append(trial(args))
        if crashes(args.device,since):
            raise RuntimeError('WebContent diagnostic on the test device')
        print(i+1,'ready and stretched',round(times[-1],3),flush=True)
    print('Seconds through AX observation including Safari launch, minimum, median, maximum',
          *(round(n,3) for n in (min(times),statistics.median(times),max(times))))


if __name__=='__main__':
    main()
