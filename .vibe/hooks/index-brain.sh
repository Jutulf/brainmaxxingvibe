#!/bin/sh
# index-brain.sh — post_tool hook
#
# Rebuilds brain/index.md when a tool adds or removes vault files. The index is
# link-only: one bare [[wikilink]] per note, no generated descriptions.
#
# Vibe spawns this for every tool call it matches, with the call's JSON payload
# on stdin. Anything written to stdout is read as a hook result, so this stays
# silent.

set -u
export LC_ALL=C

# Cheap gate: skip the walk when the call cannot have touched the vault.
payload=$(cat)
case "$payload" in
    *brain/*) ;;
    *) exit 0 ;;
esac

root=$(pwd)
while [ -n "$root" ]; do
    [ -f "$root/brain/index.md" ] && break
    [ "$root" = "/" ] && exit 0
    root=$(dirname "$root")
done

BRAIN_DIR="$root/brain"
INDEX="$BRAIN_DIR/index.md"

# Every note except the root index, as vault-relative paths without .md.
# Sub-indexes such as plans/index.md stay in the list: the root index is the
# entry point Vibe injects at startup, so everything must stay reachable from it.
disk=$(cd "$root" && find brain -name '*.md' -type f ! -path 'brain/index.md' \
    | sed 's|^brain/||; s|\.md$||' \
    | sort)

indexed=$(sed -n 's/.*\[\[\([^]]*\)\]\].*/\1/p' "$INDEX" | sort)

# Nothing added or removed — leave the file alone.
[ "$disk" = "$indexed" ] && exit 0

emit_links() {
    while IFS= read -r f; do
        [ -n "$f" ] && printf -- '- [[%s]]\n' "$f"
    done
}

# Capitalize a section name without GNU sed's \U.
section_header() {
    first=$(printf '%s' "$1" | cut -c1 | tr '[:lower:]' '[:upper:]')
    rest=$(printf '%s' "$1" | cut -c2-)
    printf '%s%s' "$first" "$rest"
}

sections=$(printf '%s\n' "$disk" | grep '/' | sed 's|/.*||' | sort -u)
top=$(printf '%s\n' "$disk" | grep -v '/' || true)

{
    printf '# Brain\n'
    for section in $sections; do
        inside=$(printf '%s\n' "$disk" | grep -E "^${section}/" || true)
        printf '\n## %s\n' "$(section_header "$section")"
        # A section's own top-level note (principles.md) leads the section.
        printf '%s\n' "$top" | grep -qx "$section" && printf -- '- [[%s]]\n' "$section"
        [ -n "$inside" ] && printf '%s\n' "$inside" | emit_links
    done

    # Top-level notes that are not a section's entry point.
    standalone=""
    if [ -n "$top" ]; then
        if [ -n "$sections" ]; then
            standalone=$(printf '%s\n' "$top" | grep -vxF "$sections" || true)
        else
            standalone=$top
        fi
    fi
    if [ -n "$standalone" ]; then
        printf '\n## Other\n'
        printf '%s\n' "$standalone" | emit_links
    fi
} > "$INDEX"

exit 0
