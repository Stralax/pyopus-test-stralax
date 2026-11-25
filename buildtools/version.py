#!/usr/bin/env python3
"""
Determine the PyOPUS version.

Usage:
  version.py              print the version (used by meson.build)
  version.py --dist       write the VERSION file into $MESON_DIST_ROOT
                          (used as a meson dist script when building an sdist)

The version is taken from
  1. the VERSION file in the source root (present in source distributions),
  2. otherwise from ``git describe`` using tags of the form vX.Y[.Z].

Version scheme (PEP 440):
  on tag v0.14, clean tree           -> 0.14
  20 commits after tag v0.14         -> 0.14.post20+g75e27a7
  uncommitted changes                -> 0.14.post20+g75e27a7.dirty
                                        0.14+g75e27a7.dirty  (on the tag)

Only versions built exactly on a tag from a clean tree can be uploaded
to PyPI (PyPI rejects local version labels, i.e. anything after +).
"""

import os
import re
import subprocess
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
versionFile = "VERSION"


def gitVersion(srcdir, dirtyCheck=True):
	cmd = ["git", "-C", srcdir, "describe", "--tags", "--long", "--match", "v[0-9]*", "--abbrev=7"]
	if dirtyCheck:
		cmd.append("--dirty")
	try:
		out = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()
	except (OSError, subprocess.CalledProcessError) as e:
		return None

	m = re.fullmatch(r"v(?P<tag>[0-9]+(?:\.[0-9]+)*)-(?P<dist>[0-9]+)-g(?P<hash>[0-9a-f]+)(?P<dirty>-dirty)?", out)
	if m is None:
		sys.exit(f"version.py: cannot parse git describe output '{out}'")

	version = m["tag"]
	local = []
	if int(m["dist"]) > 0:
		version += ".post" + m["dist"]
		local.append("g" + m["hash"])
	if m["dirty"]:
		if not local:
			local.append("g" + m["hash"])
		local.append("dirty")
	if local:
		version += "+" + ".".join(local)
	return version


def fileVersion(srcdir):
	path = os.path.join(srcdir, versionFile)
	if os.path.isfile(path):
		with open(path) as f:
			return f.read().strip()
	return None


if __name__ == "__main__":
	if len(sys.argv) > 1 and sys.argv[1] == "--dist":
		# Meson dist packs the last commit (git archive), so ignore uncommitted changes
		distRoot = os.environ["MESON_DIST_ROOT"]
		srcRoot = os.environ.get("MESON_SOURCE_ROOT", root)
		version = fileVersion(srcRoot) or gitVersion(srcRoot, dirtyCheck=False)
		if version is None:
			sys.exit("version.py: cannot determine version")
		with open(os.path.join(distRoot, versionFile), "w") as f:
			f.write(version + "\n")
	else:
		version = fileVersion(root) or gitVersion(root)
		if version is None:
			sys.exit(
				"version.py: cannot determine version. Build from a git checkout with tags "
				"or from a source distribution containing the VERSION file."
			)
		print(version)
