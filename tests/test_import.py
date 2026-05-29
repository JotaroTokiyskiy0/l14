"""
Тесты для задания 4: Импорт данных в Polars
"""
import pytest
import polars as pl
import json
import os
import sys
import tempfile

# Добавляем analyzer в путь
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'analyzer'))
from import_data import load_traffic_data


def test_load_traffic_data_with_sample_data():
    """Тест загрузки валидных JSON-данных."""
    sample_data = [
        '{"src_ip":"10.0.0.1","dst_ip":"93.184.216.34","protocol":"TCP","packet_size":100,"timestamp":"2026-05-29T19:18:09.4318443+03:00","response_time_ms":10.5,"flags":"SYN","status":"ALLOW"}',
        '{"src_ip":"10.0.0.2","dst_ip":"185.199.108.153","protocol":"UDP","packet_size":200,"timestamp":"2026-05-29T19:18:09.4318443+03:00","response_time_ms":20.3,"flags":"-","status":"BLOCK"}',
    ]
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        for line in sample_data:
            f.write(line + '\n')
        tmp_path = f.name
    
    try:
        df = load_traffic_data(tmp_path)
        assert df.height == 2, "Должно быть 2 строки"
        assert df.width == 8, "Должно быть 8 колонок"
        assert "protocol" in df.columns
        assert df["protocol"].to_list() == ["TCP", "UDP"]
    finally:
        os.unlink(tmp_path)


def test_load_traffic_data_empty_file():
    """Тест загрузки пустого файла."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        tmp_path = f.name
    
    try:
        df = load_traffic_data(tmp_path)
        assert df.height == 0, "Пустой DataFrame"
    finally:
        os.unlink(tmp_path)


def test_load_traffic_data_invalid_json():
    """Тест обработки некорректного JSON."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        f.write('{"invalid json\n')
        tmp_path = f.name
    
    try:
        with pytest.raises(json.JSONDecodeError):
            load_traffic_data(tmp_path)
    finally:
        os.unlink(tmp_path)


def test_dataframe_has_required_columns():
    """Проверка наличия обязательных колонок."""
    sample = [
        '{"src_ip":"10.0.0.1","dst_ip":"93.184.216.34","protocol":"HTTP","packet_size":500,"timestamp":"2026-05-29T19:18:09.4318443+03:00","response_time_ms":50.0,"flags":"GET","status":"ALLOW"}',
    ]
    
    required_cols = {"src_ip", "dst_ip", "protocol", "packet_size", "timestamp", "response_time_ms", "flags", "status"}
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        f.write(sample[0] + '\n')
        tmp_path = f.name
    
    try:
        df = load_traffic_data(tmp_path)
        assert required_cols.issubset(set(df.columns)), f"Отсутствуют колонки: {required_cols - set(df.columns)}"
    finally:
        os.unlink(tmp_path)