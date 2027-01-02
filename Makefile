.PHONY: flash flash-init flash-check

flash flash-init flash-check:
	python3 scripts/flash.py $(if $(PR),--pr "$(PR)") $(if $(filter flash-init,$@),--manual) $(if $(filter flash-check,$@),--dry-run)
