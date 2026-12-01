.PHONY: test lint tf-check helm-check all

all: lint test tf-check helm-check

test:
	@for s in frontend orders payments; do (cd apps/$$s && pytest -q) || exit 1; done

lint:
	ruff check apps

tf-check:
	terraform fmt -check -recursive terraform
	@for d in terraform/bootstrap terraform/envs/dev terraform/modules/*; do \
	  terraform -chdir=$$d init -backend=false -input=false >/dev/null && terraform -chdir=$$d validate || exit 1; done
	tflint --recursive --config $(CURDIR)/.tflint.hcl --chdir terraform
	checkov -d terraform --framework terraform --config-file .checkov.yaml

helm-check:
	helm lint helm/microservice
	@for s in frontend orders payments; do helm template $$s helm/microservice -f gitops/values/dev/$$s.yaml >/dev/null || exit 1; done
