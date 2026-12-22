"""Bütün layihəni ardıcıl icra edir: python main.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import analyze_data
import benchmark
import generate_data
import visualize

STEPS = [("1. Baza və məlumatların yaradılması", generate_data),
         ("2-3. Pandas ilə emal, NumPy statistikası", analyze_data),
         ("4-6. Sorğuların ölçülməsi və EXPLAIN ANALYZE", benchmark),
         ("7. Təhlil və qrafiklər", visualize)]

for title, module in STEPS:
    print(f"\n=== {title} ===")
    module.main()
