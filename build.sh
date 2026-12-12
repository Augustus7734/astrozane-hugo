#!/usr/bin/env bash
# Cloudflare Pages build command:  bash build.sh
# Cloudflare clones the repo shallowly; fetch the full history so each page's
# "Last updated" date comes from the last commit that actually changed it.
set -e
if [ "$(git rev-parse --is-shallow-repository)" = "true" ]; then
  git fetch --unshallow
fi
git config core.quotepath false
hugo "$@"
