"""
Task 7: Сохранение очищенного DataFrame в Parquet
"""
import os
import sys
from import_data import load_traffic_data
from clean_data import clean_traffic_data


def save_to_parquet(df, output_path: str):
    """Сохраняет DataFrame в Parquet."""
    print("=" * 60)
    print("ЗАДАНИЕ 7: Сохранение в Parquet")
    print("=" * 60)
    
    df.write_parquet(output_path)
    file_size = os.path.getsize(output_path)
    print(f"\nСохранено в: {output_path}")
    print(f"Размер файла: {file_size:,} байт ({file_size / 1024:.2f} KB)")
    print(f"Количество строк: {df.height}")
    print(f"Количество колонок: {df.width}")
    
    return output_path


def main():
    json_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'network_traffic.json')
    parquet_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'network_traffic.parquet')
    
    if not os.path.exists(json_path):
        print(f"Файл не найден: {json_path}")
        sys.exit(1)
    
    df = load_traffic_data(json_path)
    df_clean = clean_traffic_data(df)
    save_to_parquet(df_clean, parquet_path)


if __name__ == "__main__":
    main()