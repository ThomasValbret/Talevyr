"""Small root-CLI helpers for beta maintenance, with no application imports."""
import json
import subprocess

SERVICES = ('talevyr-beta-controller.timer', 'talevyr-beta-controller.service', 'talevyr-beta.service', 'talevyr-beta-provider.service', 'talevyr-beta-contributions.service')

def stop_order():
    """Stop admission consumers before their transports, retaining tuple API."""
    return ('talevyr-beta-contributions.service',)+SERVICES[:-1]


def command(args, **kwargs):
    kwargs.setdefault('timeout', 120)
    return subprocess.run(args, capture_output=True, text=True, check=False, **kwargs)


def invoke(run, args, **kwargs):
    """Do not persist subprocess stdout/stderr: it may contain private configuration."""
    try:
        result = run(list(args), **kwargs)
        return result, None
    except Exception as exc:
        return None, {'operation': args[0], 'exceptionType': type(exc).__name__}


def active(run, name):
    result, error = invoke(run, ['systemctl', 'is-active', '--quiet', name])
    if error or result.returncode not in (0, 3, 4):
        raise RuntimeError('Service state unavailable')
    return result.returncode == 0


def docker_info(run, name):
    result, error = invoke(run, ['docker', 'inspect', name])
    if error:
        raise RuntimeError('Container inspection unavailable')
    if result.returncode:
        # Missing is an expected provisioning state, not an empty arbitrary inspect.
        if 'no such' in (result.stderr or '').lower():
            return None
        raise RuntimeError('Container inspection failed')
    rows = json.loads(result.stdout or '[]')
    return rows[0] if rows else None


def attempt(run, args, errors, phase, **kwargs):
    result, error = invoke(run, args, **kwargs)
    if error or result.returncode:
        from branch_demo.regie import clean_technical_error
        errors.append({'phase': phase, 'component': args[-1],
                       'reason': clean_technical_error((result.stderr or '')[:2000]) if result else None,
                       'returncode': result.returncode if result else None,
                       **(error or {})})
        return False
    return True
