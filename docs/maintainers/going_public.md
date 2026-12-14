# Going public (release Gate 2)

A checklist for the owner. The repository stays private while `_private/` exists in any commit. Deleting the folder in a normal commit is not enough: it stays in history. The public repository must start from a history that never contained `_private/`.

Helper: `scripts/make_public_tree.sh` (run it with `--help`). It never pushes.

## 1. Preconditions (all must hold before anything is made public)

Gate 2 (spec Test §T9 and canonical §O Gate 2):

1. Install smoke test passed on the owner's HA (canonical §O; Gate 1 passed before it).
2. G-1 (site strings, secret list) and G-5 (claim words) pass.
3. README sources list and climate evidence map present (D-21).
4. D-19 name checks done: O-15 (trademark searches: USPTO, CIPO, EUIPO, UKIPO) and O-16 (GitHub-wide repository and code search, app stores).
5. Apache-2.0 `LICENSE` and `NOTICE` committed (D-20).
6. Terms link live in README and NOTICE (O-17).
7. O-19 (`docs/examples/` privacy rule) settled; the register marks it Gate 2.

Every release tag, including the Gate 2 pre-release, also needs `release.yml` green:

8. No `NIR` label left in `core/const.py` (O-30, the over-ice prefactor and range, closed from WMO-No. 8 Annex 4.B).
9. EG-1 to EG-3 pass.
10. `python scripts/check_guards.py --release vX.Y.Z` passes (manifest version equals the tag).

If any item fails, stop. Do not create the public repository yet.

## 2. Choose where the public history lives

Recommended: a **new public repository**, pushed from a fresh single-commit history. The current private repository, with its full history, stays private as the archive.

- Option A (chosen, the owner 2026-12-01, company decision row 327; name updated 2026-12-13): a new repository `directivelabs/homedial-mold-risk`, matching the public name Homedial Mold Risk. `manifest.json` (`documentation`, `issue_tracker`), `const.py` (`README_URL`) and the VM kit manifest already point at `directivelabs/homedial-mold-risk`. Making it public is still the owner's own yes.
  - Before exporting, update every URL that names the repository in a normal commit in the private repository: `manifest.json` (`documentation`, `issue_tracker`), README links, `CLAUDE.md` §0, and any badge or HACS instructions.
- Option B (not chosen): keep the name `directivelabs/mold-watch` for the public repository.
  - First rename the private repository (for example to `mold-watch-private`), then create the new public repository with the old name. GitHub's redirect from the old name stops once the new repository exists.
  - Risk: every existing clone, session or tool whose `origin` still points at the old URL now points at the public repository. A plain `git push` of any branch from such a clone would publish the private history, `_private/` included. Update every remote first (`git remote set-url origin <private URL>`) and check with `git remote -v` everywhere before step 3.
- Not recommended: an orphan branch in the existing repository. Old commits stay reachable in the same repository through other branches, tags, pull request refs (`refs/pull/*`), forks and direct commit URLs, even after branches are deleted. Removing them needs GitHub support.

## 3. Build the clean history

1. In a clone of the private repository, check out the commit to publish (normally the tip of `main` after every precondition above is met).
2. Set the identity that will be public. Use the repository account handle and its GitHub noreply address, not a personal name:
   ```bash
   export GIT_AUTHOR_NAME=<handle> GIT_AUTHOR_EMAIL=<id+handle@users.noreply.github.com>
   export GIT_COMMITTER_NAME=<handle> GIT_COMMITTER_EMAIL=<id+handle@users.noreply.github.com>
   ```
3. Run the helper into an empty folder outside the clone:
   ```bash
   scripts/make_public_tree.sh ../hygrisk-public main
   ```
   - It exports the committed tree at the ref (uncommitted changes are not included), drops every path with a `_private` component, creates a new repository with one commit (time in UTC), and checks the result.
   - It refuses a non-empty or in-clone output folder. It adds no remote and pushes nothing.
   - Files over 1024 KiB are listed for review (`--max-file-kb N`, `--fail-on-large`).
4. Read the summary. It must end with `RESULT: OK`.

## 4. Verify the new history (in the output folder)

1. `git log --all -- _private` prints nothing.
2. No `_private` path in any commit:
   ```bash
   git rev-list --all | while read -r c; do git ls-tree -r --name-only "$c"; done | grep -E '(^|/)_private(/|$)' || echo "none"
   ```
3. Guards G-2 to G-8 (Python 3.13, as in CI):
   ```bash
   python scripts/check_guards.py
   ```
4. G-1 with the real list, on the working tree. Keep the list in a file outside both repositories (mode 600), never on the command line, and delete it afterwards:
   ```bash
   BANNED_STRINGS="$(cat /path/outside/repo/banned.txt)" python scripts/check_guards.py --g1
   ```
   G-1 prints file and line only, never the term.
5. G-1 over every commit, not only the working tree. `git grep` over all revisions prints `commit:path` only, never the term (`-l`). It matches whole words, as G-1 does, and skips `docs/examples/` and binary files, as G-1 does:
   ```bash
   git grep -l -I -w -F -f /path/outside/repo/banned.txt $(git rev-list --all) -- . ':(exclude)docs/examples/' || echo "none"
   ```
   With one commit this equals step 4, but run it anyway; it is the check that matters if more commits are added before the first push.
6. Commit metadata (author, committer, message) against the same list, counting only:
   ```bash
   git log --all --format='%an%n%ae%n%cn%n%ce%n%B' | grep -c -w -F -f /path/outside/repo/banned.txt || true
   ```
   The count must be 0.
7. Optional full run: `pytest tests/core -q` and `pytest tests/ha -q` in the output folder (the tree must work without `_private/`).
8. Review the file list once by eye: `git show --stat HEAD`.

If any step fails, fix it in the private repository, commit there, delete the output folder and start again at section 3.

## 5. Publish

1. Create the new repository on GitHub, empty (no README, license or .gitignore from GitHub). Keep it private until step 4 of this section.
2. In the output folder: `git remote add origin <new URL>` then `git push -u origin main`.
3. Set up the repository (section 6) and let CI run. All workflows, including `guards-private.yml` (G-1), must be green.
4. Make it public. Tag the pre-release (for example `v0.1.0-beta`) so `release.yml` runs.
5. Check on GitHub that the repository shows one commit and only the expected branches and tags.

## 6. Things that do not carry over (redo in the new repository)

- Description, topics (for example `home-assistant`, `hacs`, `integration`) and issues enabled (HACS checks; Gate 1 list).
- Actions secret `BANNED_STRINGS` (G-1 fails without it).
- Dependabot: alerts and security updates settings (the `.github/dependabot.yml` file carries over; the settings do not).
- Branch protection or rulesets, required checks, merge queue (`guards-private.yml` runs on `merge_group`), Actions permissions.
- Labels, for example `evidence-needed`.
- Open issues: re-create the ones still open, for example any open register item that has an issue. Do not copy text that names the first site.
- Releases and tags: none exist in the new history; create them fresh.
- HACS: the custom-repository URL changes if the repository name or owner changes. On the owner's HA (only with the owner's OK), remove the old custom repository in HACS and add the new URL. The domain `dlabs_hygrisk` does not change.
- Local clones: clone the new public repository fresh for future work. Do not add it as a remote to a clone of the private repository.

## 7. After going public

- Keep the private repository private, as the archive. Do not push to it from the public clone, or the reverse.
- From now on, work in the public repository. `_private/` content never goes into it.
- Optional clean-up in the public repository: the guard script and `pyproject.toml` mention `_private` by name (scan exclusions). They are harmless; remove them only with a normal reviewed PR.
