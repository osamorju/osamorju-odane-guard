"""
Odane Guard - training script

    python train.py --dataset data/emails.csv            # Chapter 4 hyperparameters
    python train.py --dataset data/emails.csv --tune     # Bayesian search first (slow)

Dataset CSV: either  raw_email,label   or   subject,body,sender,label
             (label: 1 / phishing, 0 / legitimate)

Writes:
    models/saved/      the four models, Platt calibrator, scaler, model_meta.json
    reports/           evaluation_report.json (all Chapter 4 statistics),
                       tables.md (thesis tables), test_scores.csv,
                       features_47_train.csv, tableD1_correlation.csv
    reports/figures/   Chapter 4 figures (with --figures, needs matplotlib)
    reports/odane_guard_tester_standalone.html  live tester with the trained model built in
"""

import argparse
import logging
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from config import REPORT_DIR
from models.trainer import OdaneGuardTrainer

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)-7s  %(message)s")
log = logging.getLogger("train")


def main():
    ap = argparse.ArgumentParser(description="Train and evaluate the Odane Guard models.")
    ap.add_argument("--dataset", "-d", required=True)
    ap.add_argument("--tune", action="store_true", help="Bayesian hyperparameter search (Section 3.3.4.2)")
    ap.add_argument("--no-save", action="store_true")
    ap.add_argument("--figures", action="store_true", help="Also draw the Chapter 4 figures")
    a = ap.parse_args()
    if not Path(a.dataset).exists():
        sys.exit(f"Dataset not found: {a.dataset}")

    tr = OdaneGuardTrainer(tune=a.tune)
    tr.load_dataset(a.dataset)
    tr.train_all()
    if not a.no_save:
        tr.save_models()
    tools = Path(__file__).parent / "tools"
    subprocess.run([sys.executable, str(tools / "make_tables.py"), str(REPORT_DIR)], check=False)
    if a.figures:
        subprocess.run([sys.executable, str(tools / "make_figures.py"), str(REPORT_DIR)], check=False)
    if not a.no_save:
        # the tester with the trained model built in: works by double-clicking, no server needed
        subprocess.run([sys.executable, str(tools / "build_standalone_tester.py")], check=False)
    print((REPORT_DIR / "tables.md").read_text() if (REPORT_DIR / "tables.md").exists() else "")


if __name__ == "__main__":
    main()
