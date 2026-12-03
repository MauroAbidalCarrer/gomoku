.PHONY: all sync clean fclean re ensure-uv

all: sync

ensure-uv:
	@if ! command -v uv >/dev/null 2>&1 && [ ! -x "$(HOME)/.local/bin/uv" ]; then \
		echo "Installing uv..."; \
		curl -LsSf https://astral.sh/uv/install.sh | sh; \
	fi

sync: ensure-uv
	@export PATH="$(HOME)/.local/bin:$(HOME)/.cargo/bin:$$PATH"; 
	uv sync

clean:
	@echo "Cleaning generated files..."
	@find . -type d ( -name "pycache" -o -name ".pytest_cache" -o -name ".ruff_cache" -o -name ".mypy_cache" ) -prune -exec rm -rf {} +
	@find . -type f ( -name ".pyc" -o -name ".pyo" ) -delete
	@rm -rf .coverage htmlcov build dist ./*.egg-info

fclean: clean
	@echo "Removing virtual environment..."
	@rm -rf .venv

re: fclean all