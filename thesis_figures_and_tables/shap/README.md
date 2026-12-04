# SHAP analysis (thesis Section 4.5)

<p align="center">
  <img alt="SHAP" src="https://img.shields.io/badge/SHAP-TreeExplainer-8A2BE2?style=flat-square">
  <img alt="XGBoost" src="https://img.shields.io/badge/XGBoost-300_trees-EB5424?style=flat-square">
  <img alt="Test set" src="https://img.shields.io/badge/Test_set-702_emails-6a737d?style=flat-square">
  <img alt="Seed" src="https://img.shields.io/badge/Seed-42-6a737d?style=flat-square">
</p>

Run the four scripts in order from this folder:

```
python 1_train_from_features.py      # trains the four models on ../../dataset/features_47.csv
python 2_shap_analysis.py            # writes shap_results.json
python 3_fig4_8_global_importance.py # Figure 4.8
python 4_fig4_9_local_examples.py    # Figures 4.9a-c
```

`shap_results.json` and the `fig4_*_shap.png` files in this folder are the outputs reported in the thesis.
