run-preprocessor:
	poetry run python src/emtp_anomaly_utils/run_preprocessor.py --data_type $(DATA_TYPE)

streamlit-app:
	poetry run streamlit run streamlit/home.py