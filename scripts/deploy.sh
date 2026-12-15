#!/usr/bin/env bash
# Deploy readark.eu to the Contabo VPS.
#
#   bash scripts/deploy.sh          # ships HEAD
#   bash scripts/deploy.sh <ref>    # ships a branch or commit (site files and config both from that commit)
#
# Ships `git archive` of the commit (so .gitattributes export-ignore decides what goes:
# no signature page, no README, no deploy files) into /opt/readark/www/site, swapping the
# directory atomically. nginx runs in its own compose project there; Caddy (JuckBox's)
# proxies readark.eu to it. Nothing under /opt/juckbox is touched.
# /opt/readark/www/download (Atlas downloads, published from the Atlas repo) sits next to
# www/site, outside the swapped directory: only www/site, site.new and site.old are replaced.
set -euo pipefail

VPS="root@144.91.115.219"
KEY="$HOME/.ssh/juckbox_vps"
DIR=/opt/readark
REF="${1:-HEAD}"
cd "$(dirname "$0")/.."

commit=$(git rev-parse --short "$REF")
# Language consistency (Ömer, 10 Dec 2026): every page 100% in the selected language; a failing check stops the deploy.
python3 scripts/check_languages.py --ref "$REF" || { echo "deploy stopped: language check failed" >&2; exit 1; }
if ! git diff --quiet || ! git diff --cached --quiet; then
  echo "Note: uncommitted changes are not shipped (git archive reads the commit)." >&2
fi

# Config files come from the same commit as the site files (git show), never from the working tree: deploying a
# branch while another one is checked out used to leave the old nginx config live (12 Dec 2026).
CFG="$(mktemp -d)"; trap 'rm -rf "$CFG"' EXIT
for f in docker-compose.yml nginx.conf; do
  git show "$REF:deploy/$f" > "$CFG/$f" || { echo "deploy stopped: deploy/$f is not in $REF" >&2; exit 1; }
done
if [ -n "${DEPLOY_DRY_RUN:-}" ]; then   # no network: say what would be shipped (scripts/test_deploy.py)
  echo "dry run: commit $commit"
  for f in docker-compose.yml nginx.conf; do echo "config $f $(shasum -a 256 "$CFG/$f" | awk '{print $1}')"; done
  exit 0
fi

echo "→ config files"
ssh -i "$KEY" "$VPS" "mkdir -p $DIR/www"
# nginx.conf is bind-mounted into the container as a single file: write it in place (cat >), a rename would leave
# the container on the old copy.
for f in docker-compose.yml nginx.conf; do ssh -i "$KEY" "$VPS" "cat > $DIR/$f" < "$CFG/$f"; done

echo "→ site files: $commit"
git archive --format=tar "$REF" | ssh -i "$KEY" "$VPS" "
  set -e
  rm -rf $DIR/www/site.new && mkdir $DIR/www/site.new && tar -xf - -C $DIR/www/site.new
  echo '$commit' > $DIR/www/site.new/.commit
  rm -rf $DIR/www/site.old
  [ -d $DIR/www/site ] && mv $DIR/www/site $DIR/www/site.old || true
  mv $DIR/www/site.new $DIR/www/site && rm -rf $DIR/www/site.old"

echo "→ container"
ssh -i "$KEY" "$VPS" "cd $DIR && docker compose up -d --quiet-pull 2>&1 | tail -3 && docker exec readark-site nginx -t 2>&1 | tail -1 && docker exec readark-site nginx -s reload"

echo "→ check"
ssh -i "$KEY" "$VPS" "docker exec juckbox-caddy-1 wget -qO- --header='Host: readark.eu' http://readark-site/ | grep -o '<title>[^<]*' | head -1"
echo "✓ deployed $commit"
