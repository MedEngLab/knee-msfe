#!/usr/bin/env bash
# Put the exported release folder on GitHub. The Zenodo archive (DOI) is made later, at the proof stage.
#
# Usage, in the VS Code terminal, from the exported folder (<root>/release/knee-msfe):
#   bash scripts/release/publish_github.sh push    <github-user-or-org> [repo-name] [tag]
#   bash scripts/release/publish_github.sh release <github-user-or-org> [repo-name] [tag]   # proof stage
#
# push     checks for data files, sets the repository URL in CITATION.cff, makes the first commit and an
#          annotated tag (default v1.0.0, the state of the submitted manuscript), creates the public GitHub
#          repository with the GitHub CLI (gh) and pushes branch and tag. Without gh it stops after the
#          commit and prints the VS Code steps (Source Control > Publish to GitHub).
# release  proof stage: switch the repository ON at https://zenodo.org/account/settings/github/ first;
#          this then creates the GitHub release from the tag, which makes Zenodo archive it and issue the
#          DOI. Add the DOI to CITATION.cff and to the manuscript's data availability statement.
set -euo pipefail
MODE=${1:?usage: publish_github.sh push|release <github-user-or-org> [repo-name] [tag]}
OWNER=${2:?usage: publish_github.sh push|release <github-user-or-org> [repo-name] [tag]}
REPO=${3:-knee-msfe}
TAG=${4:-v1.0.0}

[ -f PAPER.md ] && [ -f CITATION.cff ] || { echo "run this from the exported release folder"; exit 1; }

case "${MODE}" in
push)
  if find . -path ./.git -prune -o -type f \( -iname '*.c3d' -o -iname '*.trc' -o -iname '*.mot' -o -iname '*.sto' \
       -o -iname '*.zip' -o -iname '*.mat' -o -iname '*.osim' -o -iname '*.xlsx' \) -print | grep -q .; then
    echo "data-like files found; refusing to publish"; exit 1
  fi
  sed -i.bak "s#https://github.com/OWNER/knee-msfe#https://github.com/${OWNER}/${REPO}#" CITATION.cff && rm -f CITATION.cff.bak
  if [ ! -d .git ]; then
    git init -b main
    git add -A
    git commit -m "knee-msfe ${TAG}: code, configurations and derived results for the Journal of Biomechanics submission"
  fi
  git tag -a "${TAG}" -m "State of the submitted manuscript (${TAG})" 2>/dev/null || echo "tag ${TAG} exists"
  if command -v gh >/dev/null 2>&1; then
    gh repo view "${OWNER}/${REPO}" >/dev/null 2>&1 || gh repo create "${OWNER}/${REPO}" --public --source . \
      --description "Open OpenSim pipeline for knee contact force: data checks and implant-blind EMG bounds (Grand Challenge data)"
    git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/${OWNER}/${REPO}.git"
    git push -u origin main
    git push origin "${TAG}"
    echo "Pushed: https://github.com/${OWNER}/${REPO} (tag ${TAG}). Zenodo: run 'release' at the proof stage."
  else
    cat <<MSG
Committed and tagged locally. GitHub CLI not found; finish in VS Code:
  1. Source Control view > "Publish Branch" (or "Publish to GitHub") > choose "public", name ${REPO}.
  2. Push the tag: Command Palette > "Git: Push Tags", or in the terminal: git push origin ${TAG}
MSG
  fi
  ;;
release)
  git rev-parse "${TAG}" >/dev/null 2>&1 || { echo "tag ${TAG} not found"; exit 1; }
  read -r -p "Repository switched ON at https://zenodo.org/account/settings/github/ ? [y/N] " ok
  [ "${ok}" = "y" ] || { echo "Switch it on first, then rerun."; exit 1; }
  if command -v gh >/dev/null 2>&1; then
    gh release create "${TAG}" --repo "${OWNER}/${REPO}" --title "knee-msfe ${TAG}" --notes-file PAPER.md
    echo "Release created; Zenodo issues the DOI within minutes (see the Zenodo GitHub page)."
  else
    echo "On github.com: ${OWNER}/${REPO} > Releases > Draft a new release > tag ${TAG} > Publish."
  fi
  ;;
*) echo "mode must be push or release"; exit 1 ;;
esac
