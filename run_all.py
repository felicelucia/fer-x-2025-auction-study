"""One command to rebuild everything: python run_all.py"""
import subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent
subprocess.run([sys.executable, str(ROOT / "src" / "extract_gse_2025.py")], check=True)
subprocess.run([sys.executable, str(ROOT / "src" / "ranking_2025.py")], check=True)
subprocess.run([sys.executable, str(ROOT / "src" / "build_processed.py")], check=True, cwd=ROOT / "src")
subprocess.run([sys.executable, str(ROOT / "src" / "partial_capacity.py")], check=True)
suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
sys.exit(0 if unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful() else 1)
