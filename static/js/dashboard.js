(function () {
  const d = window.DASH;
  const css = getComputedStyle(document.documentElement);
  const teal = css.getPropertyValue('--teal').trim(), navy = css.getPropertyValue('--navy').trim(), blue = css.getPropertyValue('--blue').trim();

  // BMI marker: scale 15 to 40 mapped across the four bands.
  const bmi = d.user.bmi;
  const bands = [[15, 18.5], [18.5, 25], [25, 30], [30, 40]];
  let pos = 0;
  for (let i = 0; i < bands.length; i++) {
    const [lo, hi] = bands[i];
    if (bmi >= lo && bmi < hi) { pos = i * 25 + ((bmi - lo) / (hi - lo)) * 25; break; }
    if (bmi < 15) pos = 0;
    if (bmi >= 40) pos = 100;
  }
  document.getElementById('bmiMarker').style.left = Math.max(0, Math.min(100, pos)) + '%';

  if (typeof Chart === 'undefined') {
    document.querySelectorAll('.chart-box').forEach(b => b.innerHTML = '<p class="note">Charts could not load. Check your internet connection.</p>');
    return;
  }
  Chart.defaults.font.family = "'Instrument Sans', system-ui, sans-serif";

  new Chart(document.getElementById('userChart'), {
    type: 'bar',
    data: {
      labels: ['Systolic BP', 'Diastolic BP', 'BMI'],
      datasets: [{
        data: [d.user.sbp / 120 * 100, d.user.dbp / 80 * 100, d.user.bmi / 24.9 * 100].map(v => +v.toFixed(0)),
        backgroundColor: [blue, blue, teal], borderRadius: 6
      }]
    },
    options: {
      indexAxis: 'y', maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: c => c.raw + '% of reference' } } },
      scales: { x: { min: 0, suggestedMax: 160, title: { display: true, text: '% of reference upper limit' } } }
    }
  });

  const names = { age_years: 'Age', gender: 'Gender', height: 'Height', weight: 'Weight', ap_hi: 'Systolic BP', ap_lo: 'Diastolic BP', cholesterol: 'Cholesterol', gluc: 'Glucose', smoke: 'Smoking', alco: 'Alcohol', active: 'Activity' };
  const imp = Object.entries(d.importance).sort((a, b) => b[1] - a[1]);
  new Chart(document.getElementById('impChart'), {
    type: 'bar',
    data: { labels: imp.map(e => names[e[0]]), datasets: [{ data: imp.map(e => e[1]), backgroundColor: teal, borderRadius: 4 }] },
    options: { indexAxis: 'y', maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: 'Importance' } } } }
  });

  new Chart(document.getElementById('classChart'), {
    type: 'doughnut',
    data: { labels: ['Class 0: not indicated', 'Class 1: indicated'], datasets: [{ data: [d.class_counts['0'], d.class_counts['1']], backgroundColor: [teal, navy], borderWidth: 0 }] },
    options: { maintainAspectRatio: false, cutout: '62%', plugins: { legend: { position: 'bottom' } } }
  });
})();
