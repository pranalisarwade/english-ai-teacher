install:
	python3 -m pip install --user -r requirements.txt

run:
	python3 app.py

docker-build:
	docker build -t english-agent .

docker-run:
	docker run --rm -p 5000:5000 --env-file .env english-agent

lint:
	python3 -m pyflakes . || true

test-import:
	python3 -c "import app; print('import ok')"
