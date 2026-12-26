# Deploy the dashboard on Streamlit Community Cloud

## Before deployment
1. Run the analysis pipeline against the original dataset:
   ```bash
   python src/analyze.py --data-dir data/raw --output-dir outputs
   ```
2. Confirm `outputs/cleaned_delivered_orders.csv` exists and inspect the quality report and margin outputs.
3. Do not commit sensitive or licensed source data unless the assessment terms permit it. The app can instead accept the cleaned CSV through its sidebar uploader.

## GitHub + Streamlit Cloud
1. Push this project to a **public GitHub repository**.
2. Open https://share.streamlit.io/ and sign in with GitHub.
3. Select **Create app**, choose the repository and branch.
4. Set the main file path to `dashboard/app.py`.
5. Deploy. Streamlit installs packages from the root `requirements.txt`.
6. Open the generated public URL in an incognito window to verify that no login is required.
7. If the CSV is not committed, upload `cleaned_delivered_orders.csv` using the app's sidebar uploader.

## Important
This repository contains deployment-ready app code, not a published live app. A live URL exists only after the owner completes the Streamlit Cloud deployment. Never submit a guessed URL.
