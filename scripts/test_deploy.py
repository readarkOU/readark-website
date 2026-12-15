#!/usr/bin/env python3
"""deploy.sh ships the server config (deploy/nginx.conf, deploy/docker-compose.yml) from the deployed commit, not from
the working tree. Runs deploy.sh in dry-run mode (no network) inside a throwaway clone:  python3 scripts/test_deploy.py"""
import hashlib
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*a, cwd, env=None):
    return subprocess.run(a, cwd=cwd, env=env, capture_output=True, text=True)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        clone = os.path.join(tmp, "site")
        r = run("git", "clone", "-q", "--no-hardlinks", ROOT, clone, cwd=tmp)
        assert r.returncode == 0, r.stderr
        # the script under test is the one in this checkout, even if it is not committed yet
        with open(os.path.join(ROOT, "scripts", "deploy.sh")) as f, open(os.path.join(clone, "scripts", "deploy.sh"), "w") as g:
            g.write(f.read())
        committed = {}
        for name in ("docker-compose.yml", "nginx.conf"):
            data = subprocess.run(["git", "show", "HEAD:deploy/" + name], cwd=clone, capture_output=True).stdout
            committed[name] = hashlib.sha256(data).hexdigest()
            with open(os.path.join(clone, "deploy", name), "a") as f:   # uncommitted edit in the working tree
                f.write("\n# working tree only\n")
        # ssh and scp are replaced by failing stand-ins: whatever the script under test does, this test cannot
        # reach the server (a deploy.sh without dry-run support would otherwise really deploy).
        shim = os.path.join(tmp, "bin")
        os.mkdir(shim)
        for tool in ("ssh", "scp"):
            with open(os.path.join(shim, tool), "w") as f:
                f.write("#!/bin/sh\necho 'test: network tool called' >&2\nexit 97\n")
            os.chmod(os.path.join(shim, tool), 0o755)
        env = dict(os.environ, DEPLOY_DRY_RUN="1", PATH=shim + os.pathsep + os.environ["PATH"])
        r = run("bash", "scripts/deploy.sh", "HEAD", cwd=clone, env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        seen = dict(line.split()[1:3] for line in r.stdout.splitlines() if line.startswith("config "))
        assert seen == committed, "config must come from the commit, not the working tree: %r != %r" % (seen, committed)
        # a ref without the config files stops the deploy instead of shipping the working tree copy
        run("git", "rm", "-q", "deploy/nginx.conf", "-f", cwd=clone)
        run("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "no config", cwd=clone)
        r = run("bash", "scripts/deploy.sh", "HEAD", cwd=clone, env=env)
        assert r.returncode != 0 and "not in HEAD" in r.stderr, r.stdout + r.stderr
    print("deploy config test passed")


if __name__ == "__main__":
    sys.exit(main())
