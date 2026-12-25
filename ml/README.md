# Machine Learning pipeline

The ML component is intentionally separate from the browser dashboard. The planned pipeline uses:

- Isolation Forest for unusual examination-session activity patterns.
- Random Forest only after teacher-reviewed labelled examples are available.
- Student names, roll numbers, and IP addresses excluded from predictive features.
- Grouped evaluation by student/session to reduce leakage.
- Model version, anomaly score, risk category, evidence, and timestamp attached to every prediction.

No model is trained or claimed as complete in the first preview milestone. Raw, processed, labelled, training, evaluation, and model directories are present for the verified later stage.
