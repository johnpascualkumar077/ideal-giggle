.PHONY: help install dev lint format test coverage run clean

help: ## ヘルプを表示
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

install: ## 本番依存パッケージをインストール
	pip install -r requirements.txt

dev: ## 開発用の全依存パッケージをインストール
	pip install -e ".[dev]"

lint: ## Ruff でリント実行
	ruff check .

format: ## Ruff でコード整形
	ruff format .

test: ## pytest でテスト実行
	pytest

coverage: ## カバレッジ付きでテスト実行
	pytest --cov --cov-report=term-missing --cov-report=html

run: ## ゲームを起動
	python asteroid_game.py

clean: ## キャッシュ・ビルド成果物を削除
	rm -rf __pycache__ .pytest_cache .ruff_cache .coverage htmlcov dist build *.egg-info
