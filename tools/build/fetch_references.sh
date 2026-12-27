#!/usr/bin/env bash
# Keep third-party source checkouts outside the translation's tracked tree.
set -euo pipefail

cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
url=https://github.com/OpenMW/openmw.git
destination=references/openmw

mkdir -p references
if [[ ! -e "$destination" && ! -L "$destination" ]]; then
    git -c advice.detachedHead=false clone --depth 1 --branch stable "$url" "$destination"
else
    if [[ -L "$destination" || ! -d "$destination/.git" ]]; then
        echo "Refusing to replace $destination: expected an OpenMW checkout." >&2
        exit 1
    fi
    if [[ "$(git -C "$destination" remote get-url origin)" != "$url" ]]; then
        echo "Refusing to update $destination: unexpected origin." >&2
        exit 1
    fi
    # Untracked files, such as an editor's `.import` files, are safe: git's
    # checkout refuses to overwrite one.
    if [[ -n "$(git -C "$destination" status --porcelain --untracked-files=no)" ]]; then
        echo "Refusing to update $destination: save or remove local changes first." >&2
        exit 1
    fi
    git -C "$destination" fetch --depth 1 --no-tags origin refs/tags/stable
    git -C "$destination" checkout --detach FETCH_HEAD
fi

echo "OpenMW stable source: $destination"
git -C "$destination" log -1 --format='%H %s'
