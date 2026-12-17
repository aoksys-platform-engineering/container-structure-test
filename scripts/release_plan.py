#!/usr/bin/env python3
"""Choose a downstream release tag without changing the source tree."""

import argparse
import os
import re
import subprocess


TAG = re.compile(r"^(v[0-9]+\.[0-9]+\.[0-9]+)-aoksys\.([1-9][0-9]*)$")


def plan_release(head, tags, releases, base_tag, requested_tag, tag_commit, is_ancestor):
    match = TAG.fullmatch(base_tag)
    if not match:
        raise ValueError("Invalid base tag in .github/release-request.txt")
    base = match.group(1)

    if requested_tag is not None:
        if not TAG.fullmatch(requested_tag):
            raise ValueError("Invalid requested release tag")
        if requested_tag in tags or requested_tag in releases:
            raise ValueError(f"Tag or release already exists: {requested_tag}")
        return requested_tag

    def matching_numbers(names):
        return [
            int(found.group(2))
            for name in names
            if (found := TAG.fullmatch(name)) and found.group(1) == base
        ]

    published = matching_numbers(releases)
    if published:
        previous_tag = f"{base}-aoksys.{max(published)}"
        if previous_tag not in tags:
            raise ValueError(f"Published release tag is missing: {previous_tag}")
        previous_commit = tag_commit(previous_tag)
        if previous_commit == head:
            return None
        if not is_ancestor(previous_commit, head):
            raise ValueError(f"{previous_tag} is not an ancestor of the release commit")
    numbers = matching_numbers(tags | releases)
    return f"{base}-aoksys.{max(numbers, default=0) + 1}"


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag")
    args = parser.parse_args()
    repo = os.environ["GH_REPO"]
    head = git("rev-parse", "HEAD")
    tags = set(git("tag", "--list").splitlines())
    releases = set(
        subprocess.check_output(
            ["gh", "api", "--paginate", f"repos/{repo}/releases?per_page=100",
             "--jq", ".[] | select(.draft == false) | .tag_name"],
            text=True,
        ).splitlines()
    )
    with open(".github/release-request.txt", encoding="utf-8") as file:
        base_tag = file.read().strip()

    def is_ancestor(ancestor, descendant):
        result = subprocess.run(["git", "merge-base", "--is-ancestor", ancestor, descendant])
        if result.returncode not in (0, 1):
            raise subprocess.CalledProcessError(result.returncode, result.args)
        return result.returncode == 0

    tag = plan_release(
        head, tags, releases, base_tag, args.tag,
        lambda name: git("rev-list", "-n", "1", name), is_ancestor,
    )
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        print(f"sha={head}", file=output)
        print(f"release={'true' if tag else 'false'}", file=output)
        if tag:
            print(f"tag={tag}", file=output)
    print(f"Release {tag} from {head}" if tag else "No changes since the latest release")


if __name__ == "__main__":
    main()
