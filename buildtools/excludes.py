#!/usr/bin/env python3
"""
List files and directories below a directory that match exclude patterns.
Used by meson.build to compute exclude_files/exclude_directories for
install_subdir() because meson accepts only exact paths there.

Usage:
  excludes.py files|dirs <directory> <pattern> [<pattern> ...]

Patterns are fnmatch-style. A pattern containing / is matched against the
path relative to <directory>, a pattern without / against the name only.
Matching directories are not descended into. Output is one relative path
per line, always with / as separator.

The result is computed when meson configures the build. Files added later
that match a pattern are excluded only after meson reconfigures
(see INSTALL.md).
"""

import fnmatch
import os
import sys


def matches(relpath, name, patterns):
	for p in patterns:
		if fnmatch.fnmatchcase(relpath if "/" in p else name, p):
			return True
	return False


def scan(top, filePatterns, dirPatterns):
	files, dirs = [], []
	for dirpath, dirnames, filenames in os.walk(top):
		reldir = os.path.relpath(dirpath, top).replace(os.sep, "/")
		reldir = "" if reldir == "." else reldir + "/"
		kept = []
		for d in sorted(dirnames):
			if matches(reldir + d, d, dirPatterns):
				dirs.append(reldir + d)
			else:
				kept.append(d)
		dirnames[:] = kept
		for f in sorted(filenames):
			if matches(reldir + f, f, filePatterns):
				files.append(reldir + f)
	return files, dirs


if __name__ == "__main__":
	if len(sys.argv) < 3 or sys.argv[1] not in ("files", "dirs"):
		sys.exit(__doc__)
	kind, top, patterns = sys.argv[1], sys.argv[2], sys.argv[3:]
	if kind == "files":
		result, _ = scan(top, patterns, [])
	else:
		_, result = scan(top, [], patterns)
	for r in result:
		print(r)
