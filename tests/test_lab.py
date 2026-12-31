import subprocess
import time
import pytest

def run(node, *cmd):
    return subprocess.run(["docker", "exec", f"clab-semaine4-{node}", *cmd],
                          capture_output=True, text=True)

def ping(node, ip):
    return run(node, "ping", "-c", "2", "-W", "1", ip).returncode == 0

def wait_ping(node, ip, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        if ping(node, ip):
            return True
        time.sleep(5)
    return False

@pytest.mark.parametrize("node,ip", [
    ("ce-a1", "192.168.2.10"),
    ("ce-a1", "192.168.2.20"),
    ("ce-b1", "192.168.2.10"),
])
def test_connectivite(node, ip):
    assert wait_ping(node, ip)

def test_isolation():
    # les deux VPN doivent marcher, sinon l'échec ne prouve rien
    assert wait_ping("ce-a1", "192.168.2.20")
    assert wait_ping("ce-b1", "192.168.2.10")
    assert not ping("ce-b1", "192.168.2.20")
