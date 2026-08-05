@echo off
python test_failure.py
python tune_kalman.py
python run_extended_validation.py
python benchmark_ncc.py
