"""CardioPredict – Flask app. Loads the saved Random Forest once and serves predictions."""
import os
import joblib
import pandas as pd
from flask import Flask, render_template, request, redirect, url_for, session

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "model", "cardio_rf_model.joblib")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

# Model is loaded once at start-up, never retrained.
BUNDLE = joblib.load(MODEL_PATH) if os.path.exists(MODEL_PATH) else None

# (label, unit, min, max, type)
FIELDS = {
    "age_years": ("Age", "years", 18, 100, int),
    "height": ("Height", "cm", 120, 220, float),
    "weight": ("Weight", "kg", 30, 200, float),
    "ap_hi": ("Systolic blood pressure", "mmHg", 70, 250, int),
    "ap_lo": ("Diastolic blood pressure", "mmHg", 40, 150, int),
}
CHOICES = {
    "gender": {"1": "Female", "2": "Male"},
    "cholesterol": {"1": "Normal", "2": "Above normal", "3": "Well above normal"},
    "gluc": {"1": "Normal", "2": "Above normal", "3": "Well above normal"},
    "smoke": {"0": "No", "1": "Yes"},
    "alco": {"0": "No", "1": "Yes"},
    "active": {"0": "No", "1": "Yes"},
}


def validate(form):
    """Return (clean_values, errors). Values keyed by model feature name."""
    values, errors = {}, {}
    for key, (label, unit, lo, hi, cast) in FIELDS.items():
        raw = (form.get(key) or "").strip()
        if not raw:
            errors[key] = f"{label} is required."
            continue
        try:
            num = float(raw)
            if cast is int:
                if not num.is_integer():
                    raise ValueError
                num = int(num)
        except ValueError:
            errors[key] = f"{label} must be a valid {'whole ' if cast is int else ''}number."
            continue
        if not lo <= num <= hi:
            errors[key] = f"{label} must be between {lo} and {hi} {unit}."
            continue
        values[key] = num
    for key, options in CHOICES.items():
        raw = form.get(key)
        if raw not in options:
            errors[key] = "Please choose an option."
        else:
            values[key] = int(raw)
    if "ap_hi" in values and "ap_lo" in values and "ap_hi" not in errors and "ap_lo" not in errors:
        if values["ap_hi"] <= values["ap_lo"]:
            errors["ap_lo"] = "Diastolic pressure must be lower than systolic pressure."
    return values, errors


def bmi_category(bmi):
    if bmi < 18.5: return "Underweight"
    if bmi < 25: return "Normal"
    if bmi < 30: return "Overweight"
    return "Obese"


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/assessment")
def assessment():
    return render_template("assessment.html", errors={}, values={}, fields=FIELDS, choices=CHOICES,
                           model_ready=BUNDLE is not None)


@app.route("/predict", methods=["POST"])
def predict():
    if BUNDLE is None:
        return render_template("assessment.html", errors={"_form": "Model file not found. Run the notebook first."},
                               values=request.form, fields=FIELDS, choices=CHOICES, model_ready=False), 503
    values, errors = validate(request.form)
    if errors:
        return render_template("assessment.html", errors=errors, values=request.form,
                               fields=FIELDS, choices=CHOICES, model_ready=True), 400

    # Same column names and order as training.
    row = pd.DataFrame([[values[f] for f in BUNDLE["features"]]], columns=BUNDLE["features"])
    model = BUNDLE["model"]
    pred = int(model.predict(row)[0])
    proba = model.predict_proba(row)[0]
    bmi = round(values["weight"] / ((values["height"] / 100) ** 2), 1)

    session["result"] = {
        "prediction": pred,
        "prob_class1": round(float(proba[1]) * 100, 1),
        "bmi": bmi,
        "bmi_category": bmi_category(bmi),
        "inputs": {k: values[k] for k in BUNDLE["features"]},
    }
    return redirect(url_for("result"))


@app.route("/result")
def result():
    res = session.get("result")
    if not res or BUNDLE is None:
        return redirect(url_for("assessment"))
    labels = {k: CHOICES[k][str(v)] for k, v in res["inputs"].items() if k in CHOICES}
    dash = {
        "user": {"sbp": res["inputs"]["ap_hi"], "dbp": res["inputs"]["ap_lo"], "bmi": res["bmi"]},
        "importance": BUNDLE["feature_importance"],
        "class_counts": BUNDLE["class_counts"],
    }
    return render_template("result.html", res=res, labels=labels, dash=dash,
                           metrics=BUNDLE["metrics"], n_records=BUNDLE["n_records"])


if __name__ == "__main__":
    app.run(debug=True)
