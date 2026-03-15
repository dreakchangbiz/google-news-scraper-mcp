# Makefile for running the Google News scraper


.PHONY: install
install:
	pip install poetry==1.8.2
	poetry install


.PHONY: scrape
scrape:
	@if [ -z "$(TOPIC)" ]; then \
		echo "Error: An ID of a topic to scrape is required. Use make scrape TOPIC=<topic_id>"; \
		exit 1; \
	else \
		poetry run python -m google_news_scraper --topic=$(TOPIC); \
	fi


.PHONY: search
search:
	@if [ -z "$(QUERY)" ]; then \
		echo "Error: A search query is required. Use make search QUERY=<keywords>"; \
		exit 1; \
	else \
		ARGS="--query=$(QUERY)"; \
		if [ -n "$(SINCE_HOURS)" ]; then ARGS="$$ARGS --since-hours=$(SINCE_HOURS)"; fi; \
		if [ -n "$(WHEN)" ]; then ARGS="$$ARGS --when=$(WHEN)"; fi; \
		if [ -n "$(LIMIT)" ]; then ARGS="$$ARGS --limit=$(LIMIT)"; fi; \
		if [ -n "$(FORMAT)" ]; then ARGS="$$ARGS --format=$(FORMAT)"; fi; \
		if [ -n "$(OUTPUT)" ]; then ARGS="$$ARGS --output=$(OUTPUT)"; fi; \
		poetry run python -m google_news_scraper $$ARGS; \
	fi
