#!/usr/bin/env bash
# Publish an updated release (default v1.1.0, the Journal of Biomechanics Open submission) to the existing
# GitHub repository, keeping its history and the earlier tag v1.0.0 unchanged.
#
# Usage, in the macOS Terminal or the VS Code terminal, from the source repository:
#   cd <root>/Code/knee-msfe
#   bash scripts/release/release_update.sh [tag] [owner] [repo]       # defaults: v1.1.0 MedEngLab knee-msfe
#
# Steps
#   1. export_release.py writes a clean, data-free copy to <root>/release/_export_<tag> (must not exist).
#   2. Checks the git copy at <root>/release/knee-msfe: on main, nothing uncommitted, tag not yet used,
#      origin set, and the remote has no commits that are missing locally.
#   3. Copies the export over the git copy (rsync --delete; .git kept), sets the repository URL in
#      CITATION.cff and refuses if a data-like file is present.
#   4. Shows what changes and asks for confirmation; nothing is committed or pushed before that.
#   5. Commits, makes the annotated tag, pushes main and the tag.
# The Zenodo DOI is still made at the proof stage, from <root>/release/knee-msfe:
#   bash scripts/release/publish_github.sh release <owner> <repo> <tag>
set -euo pipefail
TAG=${1:-v1.1.0}
OWNER=${2:-MedEngLab}
REPO=${3:-knee-msfe}

SRC=$(pwd)
[ -f "${SRC}/PAPER.md" ] && [ -f "${SRC}/scripts/release/export_release.py" ] || {
  echo "run this from <root>/Code/knee-msfe"; exit 1; }
ROOT=$(cd "${SRC}/../.." && pwd)
GITCOPY="${ROOT}/release/${REPO}"
EXPORT="${ROOT}/release/_export_${TAG}"
VERSION=${TAG#v}

grep -q "^version: ${VERSION}$" CITATION.cff || { echo "CITATION.cff version is not ${VERSION}; update it first"; exit 1; }

# 1. export
"${PYTHON:-python3}" scripts/release/export_release.py --dest "${EXPORT}" --work "${ROOT}/work"

# 2. checks on the git copy
cd "${GITCOPY}"
[ -d .git ] || { echo "${GITCOPY} is not a git repository"; exit 1; }
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "not on branch main"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "uncommitted changes in ${GITCOPY}; commit or discard them first"; exit 1; }
git rev-parse -q --verify "refs/tags/${TAG}" >/dev/null && { echo "tag ${TAG} exists already"; exit 1; }
git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/${OWNER}/${REPO}.git"
git fetch origin main --tags
[ "$(git rev-list --count HEAD..origin/main)" = "0" ] || { echo "origin/main has commits not in the local copy; pull first"; exit 1; }

# 3. copy the export over the working tree, keeping .git
rsync -a --delete --exclude '.git/' "${EXPORT}/" "${GITCOPY}/"
sed -i.bak "s#https://github.com/OWNER/${REPO}#https://github.com/${OWNER}/${REPO}#" CITATION.cff && rm -f CITATION.cff.bak
if find . -path ./.git -prune -o -type f \( -iname '*.c3d' -o -iname '*.trc' -o -iname '*.mot' -o -iname '*.sto' \
     -o -iname '*.zip' -o -iname '*.mat' -o -iname '*.osim' -o -iname '*.xlsx' \) -print | grep -q .; then
  echo "data-like files found; nothing committed. Restore with: git checkout -- . && git clean -fd"; exit 1
fi

# 4. review
git add -A
echo; echo "Changes for ${TAG} (A added, M modified, D deleted):"
git diff --cached --name-status
echo; git diff --cached --shortstat
read -r -p "Commit, tag ${TAG} and push to github.com/${OWNER}/${REPO}? [y/N] " ok
if [ "${ok}" != "y" ]; then
  git reset -q
  echo "Stopped. Undo the copied files with: cd ${GITCOPY} && git checkout -- . && git clean -fd"
  exit 1
fi

# 5. commit, tag, push
git commit -q -m "knee-msfe ${TAG}: force decomposition of all model variants and figures for the Journal of Biomechanics Open submission"
git tag -a "${TAG}" -m "State of the Journal of Biomechanics Open submission (${TAG})"
git push origin main
git push origin "${TAG}"
echo
echo "Pushed: https://github.com/${OWNER}/${REPO} (tag ${TAG}; v1.0.0 unchanged)."
echo "Export kept at ${EXPORT}; it can be deleted."
echo "Zenodo DOI at the proof stage: cd ${GITCOPY} && bash scripts/release/publish_github.sh release ${OWNER} ${REPO} ${TAG}"
