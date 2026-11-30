#!/usr/bin/env bash
# Clean-clone audit: clones the public repo into a fresh folder, installs, builds, seeds and tests it, then checks the
# submission checklist (section 12) files exist. Prints PASS/FAIL per item and exits non-zero on any failure.
# Usage:  bash scripts/audit_clean_clone.sh [repo-url] [work-dir]
# Needs: git, python 3.11+, node 20+, a PostgreSQL reachable at DATABASE_URL (default postgresql+psycopg://postgres@localhost:5433).
set -u
REPO="${1:-https://github.com/chaya-coder/Agriconnect.git}"
DIR="${2:-$(mktemp -d)/agriconnect-audit}"
FAIL=0
ok()   { echo "PASS  $1"; }
bad()  { echo "FAIL  $1"; FAIL=1; }
chk()  { if eval "$2" >/dev/null 2>&1; then ok "$1"; else bad "$1"; fi; }

git clone --depth 50 "$REPO" "$DIR" >/dev/null 2>&1 && ok "clone $REPO" || { bad "clone"; exit 1; }
cd "$DIR" || exit 1

echo "--- checklist: files required by the submission rules ---"
for f in README.md STATUS.md CLAUDE.md LANGUAGES.md .env.example backend/requirements.txt frontend/package.json docker-compose.yml \
         docs/API.md docs/openapi.json docs/explain docs/DEMO_SCRIPT.md docs/QA.md backend/seed.py backend/alembic/versions/0001_initial_schema.py \
         backend/app/fairdeal.py backend/app/agent.py backend/app/forecast.py scripts/translate_nllb.py; do
  chk "exists: $f" "test -e '$f'"
done
chk "no .env tracked"                 "! git ls-files | grep -E '(^|/)\.env$'"
chk "no private keys tracked"         "! git grep -nIE -- '-----BEGIN [A-Z ]*PRIVATE KEY' "
chk "no hf_/ghp_/sk- tokens tracked"  "! git grep -nIE '(hf_[A-Za-z0-9]{30,}|ghp_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9]{20,})'"
chk "multiple commits (not one dump)" "[ \$(git log --oneline | wc -l) -ge 5 ]"

echo "--- backend: install + tests on real PostgreSQL ---"
python -m venv .venv >/dev/null 2>&1
PY=".venv/bin/python"; [ -x "$PY" ] || PY=".venv/Scripts/python"
"$PY" -m pip install -q -r backend/requirements.txt >/dev/null 2>&1 && ok "pip install -r backend/requirements.txt" || bad "pip install"
export DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://postgres@localhost:5433/agriconnect_audit}"
( cd backend && "../$PY" -c "print('ok')" >/dev/null )
if (cd backend && ../"$PY" -m pytest tests -q -x >/tmp/audit_pytest.log 2>&1); then ok "backend tests ($(grep -E 'passed' /tmp/audit_pytest.log | tail -1))"; else bad "backend tests (see /tmp/audit_pytest.log)"; fi

echo "--- frontend: install + type-check + production build ---"
( cd frontend && npm ci >/dev/null 2>&1 ) && ok "npm ci" || bad "npm ci"
( cd frontend && npx tsc --noEmit >/dev/null 2>&1 ) && ok "tsc --noEmit" || bad "tsc"
( cd frontend && npm run build >/dev/null 2>&1 ) && ok "next build" || bad "next build"

echo "--- seed ---"
( cd backend && "../$PY" seed.py >/dev/null 2>&1 ) && ok "python seed.py (demo data loads)" || bad "seed"

echo
[ "$FAIL" = 0 ] && echo "AUDIT RESULT: ALL CHECKS PASSED" || echo "AUDIT RESULT: FAILURES ABOVE"
exit $FAIL
