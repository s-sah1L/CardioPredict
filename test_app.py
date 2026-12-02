"""Run with: python test_app.py  (requires model/cardio_rf_model.joblib)"""
import app as A

c = A.app.test_client()
good = dict(age_years="52", gender="2", height="175", weight="92", ap_hi="150", ap_lo="95",
            cholesterol="3", gluc="2", smoke="1", alco="0", active="0")

def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name); assert cond

for url in ["/", "/assessment"]:
    check(f"GET {url} 200", c.get(url).status_code == 200)
check("/result without prediction redirects to form", c.get("/result").status_code == 302)

r = c.post("/predict", data=good)
check("valid POST redirects to /result", r.status_code == 302 and r.headers["Location"].endswith("/result"))
page = c.get("/result").get_data(as_text=True)
check("dashboard has result, BMI, 3 charts", all(s in page for s in ["Class", "30.0", "userChart", "impChart", "classChart", "chart.umd"]))
check("BMI = 92 / 1.75^2 = 30.0", "30.0" in page)

# the exact frame passed to the model must match training columns and order
seen = {}
orig = A.BUNDLE["model"].predict
def spy(X):
    seen["cols"] = list(X.columns); seen["row"] = X.iloc[0].tolist()
    return orig(X)
A.BUNDLE["model"].predict = spy
c.post("/predict", data=good)
A.BUNDLE["model"].predict = orig
check("model receives training columns in training order", seen["cols"] == A.BUNDLE["features"])
check("values map to the right columns", seen["row"] == [52, 2, 175.0, 92.0, 150, 95, 3, 2, 1, 0, 0])

bad_cases = {
    "missing field": {k: v for k, v in good.items() if k != "weight"},
    "out of range age": {**good, "age_years": "5"},
    "non-numeric height": {**good, "height": "abc"},
    "decimal age": {**good, "age_years": "52.5"},
    "diastolic >= systolic": {**good, "ap_lo": "160"},
    "invalid choice": {**good, "gender": "9"},
}
for name, data in bad_cases.items():
    r = c.post("/predict", data=data)
    check(f"rejects {name} (400, form re-rendered)", r.status_code == 400 and "Please fix" in r.get_data(as_text=True))

# both classes reachable
low = dict(age_years="30", gender="1", height="165", weight="58", ap_hi="110", ap_lo="70",
           cholesterol="1", gluc="1", smoke="0", alco="0", active="1")
c.post("/predict", data=low)
with c.session_transaction() as s: p_low = s["result"]["prediction"]
c.post("/predict", data=good)
with c.session_transaction() as s: p_high = s["result"]["prediction"]
check(f"healthy-looking input -> class {p_low}, high-risk-looking input -> class {p_high}", p_low != p_high)
print("All tests passed")
