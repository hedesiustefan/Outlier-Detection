run-preprocessor:
	poetry run python src/emtp_anomaly_utils/run_preprocessor.py --data_type $(DATA_TYPE)

streamlit-app:
	poetry run streamlit run streamlit/home.py

docker:
	docker buildx build --platform linux/amd64,linux/arm64 -t ghcr.io/adrianhagen/emtp-osapiens-outlier:latest --push .
