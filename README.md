## Setup
1. `pip install -r requirements.txt`
2. Download `cardio_train.csv` from https://www.kaggle.com/datasets/sulianova/cardiovascular-disease-dataset and put it in `dataset/`.
3. Open `notebooks/CardioPredict_Model.ipynb` in VS Code or Jupyter and **Run All**. This creates `model/cardio_rf_model.joblib`.
4. `python test_app.py` to check the app against the saved model.
5. `python app.py`, then open http://127.0.0.1:5000

The dashboard loads Chart.js and Google Fonts from a CDN, so it needs an internet connection.

## Structure
- `app.py` Flask routes (`/`, `/assessment`, `/predict`, `/result`)
- `notebooks/` EDA, cleaning, training, evaluation, export
- `dataset/` Kaggle CSV 
- `model/` saved Random Forest bundle (model, feature order, importances, class counts, metrics)
- `templates/`, `static/` frontend
