#!/usr/bin/env bash
# Build a clean, single-commit public history for release Gate 2.
#
# Exports the committed tree at a ref WITHOUT any `_private` path, creates a NEW git
# repository in an empty output directory with one initial commit, and checks that no
# `_private` path exists anywhere in the new history. It never pushes and never adds a
# remote. See docs/maintainers/going_public.md for the full checklist.

set -euo pipefail

PRIVATE_NAME="_private"

usage() {
  cat <<'EOF'
Usage: scripts/make_public_tree.sh [options] OUTPUT_DIR [REF]

Export the tree at REF (default HEAD) without any `_private` path into OUTPUT_DIR,
initialize a new git repository there with a single initial commit, and verify that
no `_private` path is reachable in the new repository's history.

Nothing is pushed and no remote is added. OUTPUT_DIR must not exist or be empty, and
must be outside the source repository's working tree.

Options:
  --ref REF          Source ref to export (default: HEAD). Same as the second positional.
  --source DIR       Source repository (default: the repository containing the current
                     directory).
  --branch NAME      Branch name in the new repository (default: main).
  --message MSG      Commit message (default: "Initial public commit").
  --max-file-kb N    Report files larger than N KiB (default: 1024).
  --fail-on-large    Exit non-zero if any file is larger than --max-file-kb.
  -h, --help         Show this help.

Author and committer come from your git configuration or the usual environment
variables (GIT_AUTHOR_NAME, GIT_AUTHOR_EMAIL, GIT_COMMITTER_NAME,
GIT_COMMITTER_EMAIL). They become public: use the repository account handle and its
GitHub noreply address, not a personal name.

Example:
  GIT_AUTHOR_NAME=<handle> GIT_AUTHOR_EMAIL=<id+handle@users.noreply.github.com> \
  GIT_COMMITTER_NAME=<handle> GIT_COMMITTER_EMAIL=<id+handle@users.noreply.github.com> \
    scripts/make_public_tree.sh ../hygrisk-public v0.1.0-beta
EOF
}

die() {
  echo "ERROR: $*" >&2
  exit 1
}
say() { echo "==> $*"; }

ref="HEAD"
ref_set=0
source_dir=""
branch="main"
message="Initial public commit"
max_kb=1024
fail_on_large=0
out=""

while (($#)); do
  case "$1" in
    -h | --help)
      usage
      exit 0
      ;;
    --ref)
      [[ $# -ge 2 ]] || die "--ref needs a value"
      ref="$2"
      ref_set=1
      shift 2
      ;;
    --source)
      [[ $# -ge 2 ]] || die "--source needs a value"
      source_dir="$2"
      shift 2
      ;;
    --branch)
      [[ $# -ge 2 ]] || die "--branch needs a value"
      branch="$2"
      shift 2
      ;;
    --message)
      [[ $# -ge 2 ]] || die "--message needs a value"
      message="$2"
      shift 2
      ;;
    --max-file-kb)
      [[ $# -ge 2 ]] || die "--max-file-kb needs a value"
      [[ "$2" =~ ^[0-9]+$ ]] || die "--max-file-kb must be a whole number"
      max_kb="$2"
      shift 2
      ;;
    --fail-on-large)
      fail_on_large=1
      shift
      ;;
    --)
      shift
      break
      ;;
    -*) die "unknown option: $1 (see --help)" ;;
    *)
      if [[ -z "$out" ]]; then
        out="$1"
      elif ((ref_set == 0)); then
        ref="$1"
        ref_set=1
      else
        die "too many arguments (see --help)"
      fi
      shift
      ;;
  esac
done
while (($#)); do
  if [[ -z "$out" ]]; then
    out="$1"
  elif ((ref_set == 0)); then
    ref="$1"
    ref_set=1
  else
    die "too many arguments (see --help)"
  fi
  shift
done

[[ -n "$out" ]] || {
  usage >&2
  exit 2
}

# --- Source repository and ref ---------------------------------------------------------

if [[ -z "$source_dir" ]]; then
  source_dir="$(git rev-parse --show-toplevel 2>/dev/null)" || die "not inside a git repository; use --source DIR"
fi
src_top="$(git -C "$source_dir" rev-parse --show-toplevel 2>/dev/null)" || die "--source is not a git working tree: $source_dir"
commit="$(git -C "$src_top" rev-parse --verify --quiet "${ref}^{commit}")" || die "ref does not name a commit: $ref"

# --- Output directory ----------------------------------------------------------------

if [[ -e "$out" ]]; then
  [[ -d "$out" ]] || die "output path exists and is not a directory: $out"
  if [[ -n "$(ls -A -- "$out")" ]]; then
    die "output directory is not empty: $out (refusing to write into it)"
  fi
else
  # Resolve the would-be path before creating anything, so a refused run leaves no folder.
  parent="$(dirname -- "$out")"
  [[ -d "$parent" ]] || die "parent directory does not exist: $parent"
fi
if [[ -d "$out" ]]; then
  out_abs="$(cd -- "$out" && pwd -P)"
else
  out_abs="$(cd -- "$parent" && pwd -P)/$(basename -- "$out")"
fi
src_abs="$(cd -- "$src_top" && pwd -P)"
case "$out_abs/" in
  "$src_abs"/*) die "output directory is inside the source working tree ($src_abs); choose a path outside it" ;;
esac
mkdir -p -- "$out_abs"
trap 'echo "ERROR: a step failed; $out_abs may be partly written. Delete it before running again." >&2' ERR

# --- Author identity (from config or environment; nothing hard-coded) -----------------

# Checked inside the new repository, so the source repository's local config is not used.
git -c init.defaultBranch="$branch" init -q "$out_abs"
git -C "$out_abs" symbolic-ref HEAD "refs/heads/$branch"
if ! author_ident="$(git -C "$out_abs" var GIT_AUTHOR_IDENT 2>/dev/null)" \
  || ! committer_ident="$(git -C "$out_abs" var GIT_COMMITTER_IDENT 2>/dev/null)"; then
  rm -rf -- "$out_abs/.git"
  die "no author/committer identity: set user.name and user.email in your global git config, or export GIT_AUTHOR_NAME, GIT_AUTHOR_EMAIL, GIT_COMMITTER_NAME and GIT_COMMITTER_EMAIL"
fi

say "Source repository: $src_abs"
say "Source ref:        $ref -> $commit"
say "Output directory:  $out_abs"
if [[ -n "$(git -C "$src_top" status --porcelain 2>/dev/null)" ]]; then
  say "Note: the source working tree has uncommitted changes; they are NOT exported (only $ref is)."
fi

# --- Build a filtered index of REF in a temporary file and check it out --------------

tmp="$(mktemp -d "${TMPDIR:-/tmp}/make_public_tree.XXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
idx="$tmp/index"

GIT_INDEX_FILE="$idx" git -C "$src_top" read-tree "$commit"
total_before="$(GIT_INDEX_FILE="$idx" git -C "$src_top" ls-files | wc -l | tr -d ' ')"

# Every path with a `_private` component at any depth (top-level folder included).
GIT_INDEX_FILE="$idx" git -C "$src_top" ls-files -z -- \
  ":(glob)**/${PRIVATE_NAME}" ":(glob)**/${PRIVATE_NAME}/**" >"$tmp/private.lst"
removed="$(tr -cd '\0' <"$tmp/private.lst" | wc -c | tr -d ' ')"
if ((removed > 0)); then
  GIT_INDEX_FILE="$idx" git -C "$src_top" update-index --force-remove -z --stdin <"$tmp/private.lst"
fi
total_after="$(GIT_INDEX_FILE="$idx" git -C "$src_top" ls-files | wc -l | tr -d ' ')"
say "Tracked paths at $ref: $total_before; removed $removed under '${PRIVATE_NAME}'; exporting $total_after."

gitlinks="$(GIT_INDEX_FILE="$idx" git -C "$src_top" ls-files -s | awk '$1 == "160000" { print $4 }')"
[[ -z "$gitlinks" ]] || die "the tree contains submodules, which this script does not export: $gitlinks"

# Writes only the filtered entries; nothing under `_private` ever reaches the disk here.
GIT_INDEX_FILE="$idx" git -C "$src_top" checkout-index -a -f --prefix="$out_abs/"
GIT_INDEX_FILE="$idx" git -C "$src_top" ls-files -s >"$tmp/expected.lst"

# --- New repository, single commit -------------------------------------------------------

say "Author:    ${author_ident% * *}"
say "Committer: ${committer_ident% * *}"
# -f: add every exported file even if a .gitignore pattern in the tree would skip it.
git -C "$out_abs" add -A -f
# TZ=UTC: the commit time is public and a local UTC offset hints at where it was made.
TZ=UTC git -C "$out_abs" commit -q -m "$message"
say "Commit time recorded in UTC."
new_commit="$(git -C "$out_abs" rev-parse HEAD)"
say "Created commit $new_commit on branch '$branch' in $out_abs"

# --- Checks ------------------------------------------------------------------------------

fail=0
check_ok() { echo "    ok:   $*"; }
check_fail() {
  echo "    FAIL: $*"
  fail=1
}
say "Checks"

# 1. Same paths, modes and blob IDs as the filtered source tree.
git -C "$out_abs" ls-files -s >"$tmp/actual.lst"
if cmp -s "$tmp/expected.lst" "$tmp/actual.lst"; then
  check_ok "new tree matches $ref minus '${PRIVATE_NAME}' (paths, modes and content)"
else
  check_fail "new tree differs from $ref minus '${PRIVATE_NAME}' (check line endings, filters or .gitattributes):"
  diff "$tmp/expected.lst" "$tmp/actual.lst" | sed 's/^/          /' | head -n 20 || true
fi

# 2. git log --all -- _private returns nothing (the check named in the private README).
if [[ -z "$(git -C "$out_abs" log --all --format=%H -- "$PRIVATE_NAME")" ]]; then
  check_ok "git log --all -- ${PRIVATE_NAME} is empty"
else
  check_fail "git log --all -- ${PRIVATE_NAME} returned commits"
fi

# 3. No `_private` path component in the tree of any reachable commit.
hits=0
while read -r c; do
  n="$(git -C "$out_abs" ls-tree -r --name-only "$c" | grep -Ec "(^|/)${PRIVATE_NAME}(/|$)" || true)"
  hits=$((hits + n))
done < <(git -C "$out_abs" rev-list --all)
commits="$(git -C "$out_abs" rev-list --all | wc -l | tr -d ' ')"
if ((hits == 0)); then
  check_ok "no '${PRIVATE_NAME}' path in any of $commits commit(s)"
else
  check_fail "$hits '${PRIVATE_NAME}' path(s) found across $commits commit(s)"
fi

# 4. Exactly one commit, one ref, no remotes.
refs="$(git -C "$out_abs" for-each-ref --format='%(refname)')"
if [[ "$commits" == "1" && "$refs" == "refs/heads/$branch" ]]; then
  check_ok "one commit, one ref (refs/heads/$branch)"
else
  check_fail "expected one commit and one ref; found $commits commit(s) and refs: $(echo "$refs" | tr '\n' ' ')"
fi
if [[ -z "$(git -C "$out_abs" remote)" ]]; then
  check_ok "no remote configured (nothing was pushed)"
else
  check_fail "a remote is configured in the new repository"
fi

# 5. Large files (report; fatal only with --fail-on-large).
limit=$((max_kb * 1024))
large="$(git -C "$out_abs" ls-tree -r -l HEAD | awk -F '\t' -v lim="$limit" '{
  split($1, m, " ")
  if (m[4] != "-" && m[4] + 0 > lim) printf "          %s (%d KiB)\n", $2, m[4] / 1024
}')"
if [[ -z "$large" ]]; then
  check_ok "no file larger than ${max_kb} KiB"
elif ((fail_on_large)); then
  check_fail "files larger than ${max_kb} KiB:"
  echo "$large"
else
  echo "    note: files larger than ${max_kb} KiB (review that each is expected):"
  echo "$large"
fi

if ((fail)); then
  echo "RESULT: FAILED. Do not publish $out_abs." >&2
  exit 1
fi

cat <<EOF
RESULT: OK. Nothing was pushed.
Next (docs/maintainers/going_public.md):
  - run the guards in $out_abs (python scripts/check_guards.py, and --g1 with BANNED_STRINGS set);
  - review: git -C "$out_abs" show --stat HEAD
  - only then add the NEW public repository as a remote and push.
EOF
