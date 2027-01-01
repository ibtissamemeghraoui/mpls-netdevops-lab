import subprocess
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from nornir import InitNornir
from nornir.core.task import Result

env = Environment(loader=FileSystemLoader("."), trim_blocks=True,
                  undefined=StrictUndefined)

def deploy(task):
    config = env.get_template("router.j2").render(host=task.host)
    with open(f"generated/{task.host.name}.conf", "w") as f:
        f.write(config)
    p = subprocess.run(
        ["docker", "exec", "-i", f"clab-semaine4-{task.host.name}", "vtysh"],
        input=config, capture_output=True, text=True)
    errors = [l for l in (p.stdout + p.stderr).splitlines()
              if l.startswith("%") and "Can't open" not in l]
    failed = p.returncode != 0 or bool(errors)
    return Result(host=task.host, failed=failed,
                  result="\n".join(errors) or ("ERREUR" if failed else "OK"))

nr = InitNornir(
    inventory={"plugin": "SimpleInventory",
               "options": {"host_file": "hosts.yaml",
                           "defaults_file": "defaults.yaml"}},
    logging={"enabled": False})

results = nr.run(task=deploy)
for name, res in results.items():
    print(name, "->", res[0].result)
raise SystemExit(results.failed)
