run-preprocessor:
	@if [ -z "$(DATA_TYPE)" ]; then \
		echo "DATA_TYPE not specified. Running for prod and demo..."; \
		poetry run python src/emtp_anomaly_utils/run_preprocessor.py --data_type prod; \
		poetry run python src/emtp_anomaly_utils/run_preprocessor.py --data_type demo; \
	else \
		poetry run python src/emtp_anomaly_utils/run_preprocessor.py --data_type $(DATA_TYPE); \
	fi

streamlit-app:
	poetry run streamlit run streamlit/home.py

docker-local:
	docker build -t emtp-osapiens-outlier:latest .

docker-run:
	docker run -p 8501:8501 emtp-osapiens-outlier:latest

docker:
	docker buildx build --platform linux/amd64,linux/arm64 -t ghcr.io/adrianhagen/emtp-osapiens-outlier:latest --push .

coverage:
	coverage run -m pytest && coverage html && open -a "Google Chrome" htmlcov/index.html