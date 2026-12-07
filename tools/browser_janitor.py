"""Make sure test browsers never outlive the script that started them.

On 2026-12-04 21 headless browsers (chromedriver + ~200 chromium processes) were left
running after test scripts ended, and the class server lagged (load 62 on 8 cores).

How it works:
- chromedriver starts in its own process group, so killing the group also kills every
  chromium it started (killing chromedriver alone leaves chromium behind).
- the group is killed when the script ends (atexit), and on Ctrl+C, SIGTERM or SIGHUP.
- each group is written down in /tmp/pq-test-browsers/<group>, with the script's pid.
  A script killed with SIGKILL can't clean up, so the next script that starts a browser
  kills any group whose script is gone.
"""
import atexit, os, signal

FOLDER = "/tmp/pq-test-browsers"
_groups = set()


def _kill_group(pgid):
    try:
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    try:
        os.remove(os.path.join(FOLDER, str(pgid)))
    except FileNotFoundError:
        pass


def _alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def sweep():
    """Kill the browsers of test scripts that died without closing them."""
    try:
        names = os.listdir(FOLDER)
    except FileNotFoundError:
        return
    for name in names:
        try:
            owner = int(open(os.path.join(FOLDER, name)).read().strip())
            pgid = int(name)
        except (ValueError, OSError):
            continue
        if not _alive(owner):
            _kill_group(pgid)


def _end_all():
    for pgid in list(_groups):
        forget(pgid)


def _on_signal(signum, frame):
    raise SystemExit(128 + signum)      # runs atexit, so the browsers are closed


def watch(proc):
    """Call right after Popen(..., start_new_session=True) of chromedriver."""
    if not _groups:
        sweep()
        atexit.register(_end_all)
        for sig in (signal.SIGTERM, signal.SIGHUP):
            if signal.getsignal(sig) in (signal.SIG_DFL, None):
                signal.signal(sig, _on_signal)
    os.makedirs(FOLDER, exist_ok=True)
    with open(os.path.join(FOLDER, str(proc.pid)), "w") as f:
        f.write(str(os.getpid()))
    _groups.add(proc.pid)


def forget(pgid):
    """Kill everything in this chromedriver's group (chromedriver and its browsers)."""
    _groups.discard(pgid)
    _kill_group(pgid)
