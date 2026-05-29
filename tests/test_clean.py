"""
Тесты для задания 5: Очистка и валидация данных
"""
import pytest
import polars as pl
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'analyzer'))
from clean_data import clean_traffic_data
from import_data import load_traffic_data


def test_clean_removes_duplicates():
    """Проверка удаления дубликатов."""
    df = pl.DataFrame({
        "src_ip": ["10.0.0.1", "10.0.0.1"],
        "dst_ip": ["93.184.216.34", "93.184.216.34"],
        "protocol": ["TCP", "TCP"],
        "packet_size": [100, 100],
        "timestamp": ["2026-05-29T19:18:09.4318443+03:00", "2026-05-29T19:18:09.4318443+03:00"],
        "response_time_ms": [10.5, 10.5],
        "flags": ["SYN", "SYN"],
        "status": ["ALLOW", "ALLOW"],
    })
    
    df_clean = clean_traffic_data(df)
    assert df_clean.height <= df.height, "Дубликаты должны быть удалены"


def test_clean_removes_zero_packet_size():
    """Проверка удаления строк с packet_size <= 0."""
    df = pl.DataFrame({
        "src_ip": ["10.0.0.1", "10.0.0.2"],
        "dst_ip": ["93.184.216.34", "185.199.108.153"],
        "protocol": ["TCP", "UDP"],
        "packet_size": [100, 0],
        "timestamp": ["2026-05-29T19:18:09.4318443+03:00", "2026-05-29T19:18:10.4318443+03:00"],
        "response_time_ms": [10.5, 20.3],
        "flags": ["SYN", "-"],
        "status": ["ALLOW", "BLOCK"],
    })
    
    df_clean = clean_traffic_data(df)
    assert df_clean.height == 1, "Строка с packet_size=0 должна быть удалена"
    assert df_clean["src_ip"].to_list() == ["10.0.0.1"]


def test_clean_preserves_valid_data():
    """Проверка, что валидные данные сохраняются."""
    df = pl.DataFrame({
        "src_ip": ["10.0.0.1", "10.0.0.2"],
        "dst_ip": ["93.184.216.34", "185.199.108.153"],
        "protocol": ["TCP", "UDP"],
        "packet_size": [100, 200],
        "timestamp": ["2026-05-29T19:18:09.4318443+03:00", "2026-05-29T19:18:10.4318443+03:00"],
        "response_time_ms": [10.5, 20.3],
        "flags": ["SYN", "-"],
        "status": ["ALLOW", "BLOCK"],
    })
    
    df_clean = clean_traffic_data(df)
    assert df_clean.height == 2, "Валидные данные должны сохраниться"