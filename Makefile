run-preprocessor:
	poetry run python src/emtp_anomaly_utils/run_preprocessor.py --data_type $(DATA_TYPE)

streamlit-app:
	poetry run streamlit run streamlit/home.py

docker-local:
	docker build -t emtp-osapiens-outlier:latest .

docker-run:
	docker run -p 8501:8501 emtp-osapiens-outlier:latest

docker:
	docker buildx build --platform linux/amd64,linux/arm64 -t ghcr.io/adrianhagen/emtp-osapiens-outlier:latest --push .

documentation:
	@echo "Starting MkDocs server..."
	@mkdocs serve & sleep 2 && open -a "Google Chrome" http://127.0.0.1:8000/
	@echo "Documentation server started at http://127.0.0.1:8000/"
	@echo "Press Ctrl+C to stop the server"
