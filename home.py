import streamlit as st
import pandas as pd
import sqlite3
import json
import os

st.set_page_config(page_title="EMTP Osapiens Dashboard", page_icon="📊", layout="wide")

st.title("📊 EMTP Osapiens Outlier Detection ")
st.header("Use The Sidebar To Navigate")
