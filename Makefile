PYTHON ?= python3

.PHONY: install test lint security supply-chain oidc-demo-evidence manifests k8s-proof evidence-pack audit-verify embedding-benchmark run docker-up docker-down docker-smoke eval package

install:
	$(PYTHON) -m pip install -r requirements-dev.txt

test:
	pytest -q

lint:
	ruff check src tests

security:
	bandit -r src scripts
	pip-audit || true

supply-chain:
	PYTHONPATH=src $(PYTHON) scripts/generate_supply_chain_evidence.py

oidc-demo-evidence:
	PYTHONPATH=src $(PYTHON) scripts/validate_oidc_demo_config.py

manifests:
	PYTHONPATH=src $(PYTHON) scripts/validate_deployment_manifests.py

k8s-proof:
	PYTHONPATH=src $(PYTHON) scripts/k8s_runtime_proof.py

evidence-pack:
	PYTHONPATH=src $(PYTHON) scripts/generate_portfolio_evidence_pack.py

audit-verify:
	PYTHONPATH=src $(PYTHON) scripts/verify_audit_log.py

embedding-benchmark:
	PYTHONPATH=src $(PYTHON) scripts/run_embedding_benchmark.py --write-report

run:
	PYTHONPATH=src uvicorn llmops_rag.main:app --reload --host 0.0.0.0 --port 8000

docker-up:
	docker compose up --build

docker-down:
	docker compose down

docker-smoke:
	bash scripts/docker_compose_smoke.sh

eval:
	PYTHONPATH=src $(PYTHON) scripts/run_evals.py

package:
	bash scripts/build_and_package.sh
