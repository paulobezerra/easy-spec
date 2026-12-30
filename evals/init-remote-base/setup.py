import subprocess


def git(*args):
    subprocess.run(["git", *args], check=True, capture_output=True)


git("init", "-q", "--bare", "-b", "main", "../remote.git")
git("remote", "add", "origin", "../remote.git")
git("push", "-q", "origin", "main")
git("remote", "set-head", "origin", "main")
