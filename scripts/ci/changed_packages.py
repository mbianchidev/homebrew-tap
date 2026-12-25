"""Print the package definitions whose lifecycle CI must run, as a JSON array."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

HARNESS = {
    ".github/workflows/ci.yml",
    "scripts/ci/livecheck.rb",
    "scripts/ci/package_updates.py",
    "scripts/ci/setup-python.sh",
    "scripts/ci/test-packages.rb",
}
PACKAGE_SCRIPTS = {
    "scripts/ci/killswitch.rb": "Casks/killswitch.rb",
    "scripts/ci/sendbox.py": "Formula/sendbox.rb",
}


def git(root, *arguments):
    return subprocess.run(
        ("git", "-C", str(root), *arguments), check=True, stdout=subprocess.PIPE, text=True,
    ).stdout


def all_packages(root):
    return sorted(
        path.relative_to(root).as_posix()
        for directory in ("Formula", "Casks") for path in (root / directory).rglob("*.rb")
    )


def changed_packages(root, base):
    packages = all_packages(root)
    changed = set(git(root, "diff", "--name-only", "--no-renames", "-z", base, "HEAD").split("\0"))
    if changed & HARNESS:
        return packages

    exceptions = git(root, "diff", "--unified=0", base, "HEAD", "--", "audit_exceptions")
    excepted = set(re.findall(r'^[+-]\s*"([^"]+)"', exceptions, re.MULTILINE))
    selected = changed | {PACKAGE_SCRIPTS[path] for path in changed & PACKAGE_SCRIPTS.keys()}
    return [path for path in packages if path in selected or Path(path).stem in excepted]


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="only packages changed since this revision; default: every package")
    options = parser.parse_args(arguments)
    root = Path.cwd()
    try:
        packages = changed_packages(root, options.base) if options.base else all_packages(root)
    except subprocess.CalledProcessError as error:
        print(f"Could not compare HEAD with {options.base}: {error}", file=sys.stderr)
        return 1
    print(json.dumps(packages))
    return 0


if __name__ == "__main__":
    sys.exit(main())
