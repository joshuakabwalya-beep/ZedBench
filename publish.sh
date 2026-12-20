set -eu
cd "$(dirname "$0")"
python -m unittest -q
gh auth status --hostname github.com || gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
owner=$(gh api user --jq .login)
test "$owner" = joshuakabwalya-beep || { echo 'Check GitHub account'; exit 1; }
test -d .git || { echo "Run from a Git clone"; exit 1; }
git config user.name 'Josua Kalenga Bwalya'
git config user.email "281859119+$owner@users.noreply.github.com"
git add README.md LICENSE .gitignore bench.py test_bench.py questions.tsv publish.sh docs/index.html
git diff --cached --quiet || git commit -m 'Publish ZedBench pilot'
test "$(git remote get-url origin)" = "https://github.com/$owner/ZedBench.git" || exit 1
git push -u origin main
