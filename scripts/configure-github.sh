#!/usr/bin/env bash
# Configure Git identity for this repository and authenticate GitHub CLI.
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if ! command -v git >/dev/null; then echo "Git is required." >&2; exit 1; fi
read -r -p "Git author name: " author_name
read -r -p "Git author email (GitHub noreply address is fine): " author_email
if [[ -z "$author_name" || -z "$author_email" ]]; then echo "Name and email are required." >&2; exit 1; fi
git -C "$repo_dir" config --local user.name "$author_name"
git -C "$repo_dir" config --local user.email "$author_email"
printf 'Repository-local Git identity configured.\n'
if ! command -v gh >/dev/null; then
  printf 'GitHub CLI is not installed. Install it from https://cli.github.com/ and run gh auth login.\n'
  exit 0
fi
gh auth login
git -C "$repo_dir" config --local credential.https://github.com.helper "!gh auth git-credential"
gh auth status
