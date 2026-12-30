.DEFAULT_GOAL := help
SHELL := /bin/bash

TERRAFORM_DOCS = quay.io/terraform-docs/terraform-docs:0.25.1@sha256:7b2a74a2b9a9e6af41200335da47b73a64c39a0edd5afb91bc921f0a77eae681
NODE = node:lts-alpine@sha256:5f34ae846dc28d3666d2929d94301a3cf79ca946c36f467525ee869dfb171e33

.PHONY: help
help:  ## Show this help
	@grep -hE '^[a-zA-Z_.-]+:.*?## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

.PHONY: docs
docs:  ## Write the inputs and outputs to the README
	docker run --rm --volume "$(CURDIR):/module" --user "$$(id -u):$$(id -g)" $(TERRAFORM_DOCS) /module

.PHONY: lint
lint:  ## Check format, types and documentation
	terraform fmt -recursive -check -diff
	docker run --rm --volume "$(CURDIR):/module:ro" $(TERRAFORM_DOCS) --output-check /module
	terraform init -input=false
	terraform validate

.PHONY: test
test:  ## Run tests, without an AWS account
	docker run --rm --volume "$(CURDIR):/module:ro" --workdir /module $(NODE) node --test tests/
	cd contact_form &&uv run --no-project --python 3.14 --with pytest==9.2.0 --with boto3==1.45.8 pytest -p no:cacheprovider
	terraform init -input=false
	terraform test
