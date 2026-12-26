.PHONY: install hooks seed start api worker-rss worker-ai dashboard test lint typecheck docker-up docker-down format-md format-md-check fix check quality audit tree git-log scan-image sonar coverage sonar-report scan-config

install:
	uv sync
	uv sync --extra dev

hooks:
	uv run pre-commit install --install-hooks

seed:
	uv run python scripts/seed_companies.py

api:
	uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

worker-rss:
	uv run python -m app.workers.rss_worker

worker-ai:
	uv run python -m app.workers.ai_worker

dashboard:
	uv run streamlit run app/dashboard/app.py --server.port 8501 --server.address 0.0.0.0

start: seed
	@echo "Start services in separate terminals:"
	@echo "  make api"
	@echo "  make worker-rss"
	@echo "  make worker-ai"
	@echo "  make dashboard"
	@echo ""
	@echo "Or use: make docker-up"

test:
	uv run pytest -q

lint:
	uv run ruff check --fix app tests scripts

typecheck:
	uv run mypy app

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down

# Markdown formatting (requires Node.js for npx)
format-md:
	npx --yes prettier@3.10.1 --write "**/*.md" --prose-wrap preserve

format-md-check:
	npx --yes prettier@3.10.1 --check "**/*.md" --prose-wrap preserve

# Runs every pre-commit hook (ruff, mypy, prettier, gitleaks, ...) then tests. Hooks that fix files fail the run. This is what CI runs.
check:
	uv run pre-commit run --all-files
	uv run pytest --tb=short -q \
		--cov=app \
		--cov-report=term-missing \
		--cov-report=xml:coverage.xml \
		--cov-fail-under=80
	@echo "check: all checks passed"

# Dependency audit of locked runtime deps. Fails on known vulnerabilities.
# Each ignore needs a reason and expiry in docs/DEVSECOPS.md. Re-check by 2027-01-01.
audit:
	uv export --frozen --no-dev --no-emit-project --no-hashes | uvx pip-audit==2.10.1 -r /dev/stdin --ignore-vuln CVE-2026-137940

# Auto-fix code, then verify everything. Stops at the first failure.
fix:
	uv run ruff check --fix app tests scripts
	uv run ruff format app tests scripts

quality:
	uv run pre-commit run --all-files
	@echo "quality: all checks passed"

# Project tree respecting .gitignore (saves to backup/tree.txt)
tree:
	@mkdir -p backup
	@command -v tree >/dev/null 2>&1 || { echo "tree is not installed. Install with: brew install tree / apt install tree / pacman -S tree"; exit 1; }
	@if tree --help 2>&1 | grep -q -- '--gitignore'; then 		tree --gitignore -a --dirsfirst -I '.git' | tee backup/tree.txt; 	else 		echo "Note: tree --gitignore not available (tree < 2.0). Using common excludes."; 		tree -a --dirsfirst -I '.git|__pycache__|*.pyc|.venv|venv|node_modules|dist|build|*.egg-info|.mypy_cache|.ruff_cache|.pytest_cache|.coverage|htmlcov|.tox|.eggs' | tee backup/tree.txt; 	fi

# Detailed git log with graph (saves to backup/git-log.txt)
# Usage: make git-log          (default 15 commits)
#        make git-log N=30     (custom number of commits)
N ?= 15
git-log:
	@mkdir -p backup
	git log --graph --pretty=format:'%Cred%h%Creset -%C(yellow)%d%Creset %s%n%Cgreen%ad %C(bold blue)<%an>%Creset%n%b' --date=relative -n $(N) | tee backup/git-log.txt

# Test coverage for Sonar. Writes backup/coverage.xml with paths relative to the repo root.
coverage:
	@mkdir -p backup
	uv run pytest --cov --cov-report=term --cov-report=xml:backup/coverage.xml -q

# Save SonarQube results as JSON under backup/. Shareable: contains no token.
# Needs SONAR_TOKEN and a finished analysis (make sonar).
sonar-report:
	@test -n "$$SONAR_TOKEN" || (echo "Set SONAR_TOKEN."; exit 1)
	@mkdir -p backup
	curl -sfS -u "$$SONAR_TOKEN:" "http://localhost:$(SONAR_PORT)/api/measures/component?component=nse-pulse&metricKeys=ncloc,coverage,bugs,vulnerabilities,code_smells,security_hotspots,duplicated_lines_density,reliability_rating,security_rating,sqale_rating" -o backup/sonar-measures.json
	curl -sfS -u "$$SONAR_TOKEN:" "http://localhost:$(SONAR_PORT)/api/qualitygates/project_status?projectKey=nse-pulse" -o backup/sonar-quality-gate.json
	@echo "Wrote backup/sonar-measures.json and backup/sonar-quality-gate.json"

# Trivy scan of a built image, using the sibling repo trivy-docker-scanner.
# Build first: docker compose build api. Fails on HIGH/CRITICAL, unfixed ignored.
TRIVY_DIR ?= ../trivy-docker-scanner
IMAGE ?= nse-pulse-api
scan-image:
	$(TRIVY_DIR)/scripts/scan.sh -s HIGH,CRITICAL -i -e 1 $(IMAGE)

# Trivy misconfig scan of the repo root (compose.yaml, Dockerfile). Report only.
# Image tag matches the sibling trivy-docker-scanner. Repo mounted read-only.
TRIVY_VERSION ?= 0.58.0
scan-config:
	docker run --rm -v "$(CURDIR):/src:ro" aquasec/trivy:$(TRIVY_VERSION) config --severity HIGH,CRITICAL --exit-code 0 --skip-dirs /src/.venv /src

# SonarQube scan against the local server in the sibling repo local-sonarqube.
# Needs SONAR_TOKEN in the environment. Not in CI: the server runs on the laptop.
SONAR_PORT ?= 9000
SONAR_SCANNER_IMAGE ?= sonarsource/sonar-scanner-cli:11
sonar: coverage
	@test -n "$$SONAR_TOKEN" || (echo "Set SONAR_TOKEN (create it in the local SonarQube UI)."; exit 1)
	docker run --rm --network host -e SONAR_HOST_URL=http://localhost:$(SONAR_PORT) -e SONAR_TOKEN -v "$(CURDIR):/usr/src" $(SONAR_SCANNER_IMAGE)
