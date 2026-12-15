.PHONY: test demo grafico serve assets check clean

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara630 demo

grafico:
	./bin/ara630 grafico assets/grafico.svg

serve:
	./bin/ara630 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara630 grafico /tmp/grafico-630.svg
	diff assets/grafico.svg /tmp/grafico-630.svg

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
