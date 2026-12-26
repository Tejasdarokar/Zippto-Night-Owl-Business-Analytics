@echo off
cd /d %~dp0
py -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python src\analyze.py --data-dir data\raw --output-dir outputs
streamlit run dashboard\app.py
pause
