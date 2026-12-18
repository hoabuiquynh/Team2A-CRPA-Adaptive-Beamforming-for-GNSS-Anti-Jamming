# Evaluation reports

The dataset evaluator writes reports to:

- `algorithm_comparison/` for the Advanced dataset.
- `algorithm_comparison_baseline/` for the Baseline dataset.

Generated files include `scenario_results.csv`, `summary.json`, `summary.png`, and `console_output.txt`.

Run:

```bash
python -m src.evaluator.evaluate_dataset --dataset advanced
python -m src.evaluator.evaluate_dataset --dataset baseline
```

Use `--artifacts N` to control how many scenarios per waveform also receive detailed plots and `evaluation.json` under `artifacts/scenarios/`.
