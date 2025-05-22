run-preprocessor:
	poetry run python src/emtp_anomaly_utils/run_preprocessor.py --data_type $(DATA_TYPE)

streamlit-app:
	poetry run streamlit run streamlit/home.py

docker-build:
	docker build -t ghcr.io/adrianhagen/emtp-osapiens-outlier:latest .

docker-push:
	docker push ghcr.io/adrianhagen/emtp-osapiens-outlier:latest

docker-build-push: docker-build docker-push