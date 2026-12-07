#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Replace the placeholder author details everywhere, once, before publishing.
#   ./set-identity.sh "Full Name" "email@address" github-username
# It replaces "Your Name", "you@example.com" and "yourname" (in the app id
# io.github.yourname.Sleepwatch and the github.com URLs) and renames the files
# whose names contain the app id. Run it from a clean copy; it only runs once.
# Hyphens in the username become underscores in the app id (AppStream rule),
# but stay as-is in the github.com web addresses.
set -eu
cd "$(dirname "$0")"

if [ $# -ne 3 ]; then
    echo 'usage: ./set-identity.sh "Full Name" "email@address" github-username' >&2
    exit 1
fi
NAME=$1 EMAIL=$2 USER_ID=$3
APP_USER=$(printf '%s' "$USER_ID" | tr - _)

case $USER_ID in
    *[!A-Za-z0-9-]*|'') echo "github username: letters, digits and - only" >&2; exit 1 ;;
esac
if ! grep -q 'you@example.com' debian/control; then
    echo "Placeholders already replaced; nothing to do." >&2
    exit 1
fi

FILES=$(grep -rl 'yourname\|Your Name\|you@example.com' \
        --exclude-dir=build --exclude-dir=dist --exclude-dir=.git \
        --exclude=set-identity.sh --exclude=PUBLISHING.md .)
# escape characters that are special in a sed replacement
esc() { printf '%s' "$1" | sed 's/[\\&|]/\\&/g'; }
for f in $FILES; do
    sed -i -e "s|Your Name|$(esc "$NAME")|g" \
           -e "s|you@example.com|$(esc "$EMAIL")|g" \
           -e "s|io\.github\.yourname|io.github.$APP_USER|g" \
           -e "s|yourname|$(esc "$USER_ID")|g" "$f"
done

for f in data/io.github.yourname.Sleepwatch.*; do
    mv "$f" "$(echo "$f" | sed "s|yourname|$APP_USER|")"
done

echo "Done. App id is now io.github.$APP_USER.Sleepwatch. Check with: git diff, make check, ./build-deb.sh"
