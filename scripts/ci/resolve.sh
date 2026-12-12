#!/usr/bin/env bash
# Use the same pinned Gentoo master and stage3 as the Rust reference overlay.
set -euo pipefail
portage=gentoo/portage@sha256:ce69e5b771bfe9404731e846b835346c34f2c82817ac3626f13af198689a1961
stage3=gentoo/stage3@sha256:d8536e52677e3efe4caf048ca588bc685bc2d24d7fdfc882de1cdc6d38c81d96
mode=$1
if [[ $mode == license-map ]]; then
  docker pull "$portage" >&2
  docker pull "$stage3" >&2
fi
master=$(docker create "$portage" /bin/true)
trap 'docker rm -v "$master" >/dev/null' EXIT
container=(docker run --rm --network none --user portage --volumes-from "$master:ro")
if [[ $mode == license-map ]]; then
  "${container[@]}" --entrypoint cat "$stage3" /var/db/repos/gentoo/metadata/license-mapping.conf
  exit
fi
[[ $mode == resolve && $# == 4 ]]
"${container[@]}" --mount "type=bind,src=$2,dst=/overlay,readonly" \
  "$stage3" /bin/bash -euo pipefail -c '
    export HOME=/tmp PORTAGE_CONFIGROOT=/tmp/oo7-config
    config="$PORTAGE_CONFIGROOT/etc/portage"
    mkdir -p "$config/repos.conf" "$config/package.accept_keywords" "$config/env"
    ln -s /var/db/repos/gentoo/profiles/default/linux/amd64/23.0/systemd "$config/make.profile"
    printf "%s\n" "[DEFAULT]" "main-repo = gentoo" "[gentoo]" "location = /var/db/repos/gentoo" "auto-sync = no" \
      "[oo7-overlay]" "location = /overlay" "masters = gentoo" "auto-sync = no" > "$config/repos.conf/oo7.conf"
    printf "=app-crypt/oo7-%s::oo7-overlay ~amd64\n" "$@" > "$config/package.accept_keywords/oo7"
    # Do not enable oo7-specific USE flags (especially test) on the entire dependency graph.
    printf "app-crypt/oo7 oo7-features\n" > "$config/package.env"
    for flags in "-pam -portal -systemd -test -debug" "pam portal systemd test -debug"; do
      features=-test
      [[ $flags != "pam portal systemd test -debug" ]] || features=test
      printf "FEATURES=%s\n" "$features" > "$config/env/oo7-features"
      printf "app-crypt/oo7 %s\n" "$flags" > "$config/package.use"
      for version; do
        printf "Resolving oo7 %s with USE=%s\n" "$version" "$flags"
        emerge --pretend --verbose --with-bdeps=y --autounmask=n --oneshot \
          "=app-crypt/oo7-$version::oo7-overlay"
      done
    done
  ' resolve "$3" "$4"
