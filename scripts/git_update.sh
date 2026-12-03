#!/bin/bash
# Bump the semantic version tag (vMAJOR.MINOR.PATCH) on the current commit
# and expose it to GitHub Actions as the step output `new-tag`.
#
# Usage: git_update.sh -v [major|minor|patch]
#
# - With no existing tags, the first release is INITIAL_VERSION (v0.1.0),
#   whatever the bump type. After that, versions are bumped from the highest tag.
# - If the current commit already has a version tag (e.g. a re-run),
#   that tag is reused instead of creating a new one.

set -euo pipefail

BUMP=""
INITIAL_VERSION="v0.1.0"

usage() {
  echo "Usage: $0 -v [major|minor|patch]" >&2
  exit 1
}

while getopts "v:" flag; do
  case "${flag}" in
    v) BUMP=${OPTARG} ;;
    *) usage ;;
  esac
done

case "$BUMP" in
  major|minor|patch) ;;
  *) echo "No version type or incorrect type specified (https://semver.org/)." >&2; usage ;;
esac

set_output() {
  echo "Version: $1"
  if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    echo "new-tag=$1" >> "$GITHUB_OUTPUT"
  fi
}

# Make sure we have the full history and all tags (actions/checkout is shallow by default).
if [[ "$(git rev-parse --is-shallow-repository)" == "true" ]]; then
  git fetch --prune --unshallow --tags --quiet
else
  git fetch --prune --tags --quiet
fi

TAG_PATTERN='^v[0-9]+\.[0-9]+\.[0-9]+$'

# If this commit is already tagged with a version, reuse it (idempotent re-runs).
EXISTING_TAG=$(git tag --points-at HEAD | grep -E "$TAG_PATTERN" | sort -V | tail -n1 || true)
if [[ -n "$EXISTING_TAG" ]]; then
  echo "Commit already tagged with $EXISTING_TAG, not creating a new tag."
  set_output "$EXISTING_TAG"
  exit 0
fi

# Highest existing version tag across the repo (not just the nearest ancestor).
CURRENT_VERSION=$(git tag --list 'v*' | grep -E "$TAG_PATTERN" | sort -V | tail -n1 || true)
if [[ -z "$CURRENT_VERSION" ]]; then
  NEW_TAG="$INITIAL_VERSION"
  echo "No version tags found, first release is $NEW_TAG"
else
  echo "Current version: $CURRENT_VERSION"
  IFS='.' read -r MAJOR MINOR PATCH <<< "${CURRENT_VERSION#v}"

  case "$BUMP" in
    major) MAJOR=$((MAJOR + 1)); MINOR=0; PATCH=0 ;;
    minor) MINOR=$((MINOR + 1)); PATCH=0 ;;
    patch) PATCH=$((PATCH + 1)) ;;
  esac

  NEW_TAG="v${MAJOR}.${MINOR}.${PATCH}"
  echo "($BUMP) updating $CURRENT_VERSION to $NEW_TAG"
fi

git tag "$NEW_TAG"
# Push only the new tag. If a concurrent run already pushed it, this fails and stops the job.
git push origin "$NEW_TAG"

set_output "$NEW_TAG"
