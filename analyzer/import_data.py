"""
Task 4: Импорт данных в Python (Polars)
Загрузка JSON-файлов в DataFrame Polars, вывод первых 5 строк и базовой информации
"""
import polars as pl
import json
import sys
import os


def load_traffic_data(filepath: str) -> pl.DataFrame:
    """Загружает данные сетевого трафика из JSON-файла в Polars DataFrame."""
    data = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                data.append(json.loads(line))
    
    if not data:
        print("Предупреждение: файл пуст или не содержит данных")
        return pl.DataFrame()
    
    df = pl.DataFrame(data)
    return df


def main():
    # Путь к файлу с данными
    json_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'network_traffic.json')
    
    if not os.path.exists(json_path):
        print(f"Файл не найден: {json_path}")
        print("Сначала запустите Go-сборщик для генерации данных.")
        sys.exit(1)
    
    print("=" * 60)
    print("ЗАДАНИЕ 4: Импорт данных в Polars")
    print("=" * 60)
    
    # Загрузка данных
    df = load_traffic_data(json_path)
    print(f"\nЗагружено строк: {df.height}")
    print(f"Количество колонок: {df.width}")
    
    # Первые 5 строк
    print("\n--- Первые 5 строк ---")
    print(df.head(5))
    
    # Базовая информация
    print("\n--- Типы данных ---")
    print(df.schema)
    
    print("\n--- Статистика по числовым колонкам ---")
    print(df.describe())
    
    print("\n--- Количество пропусков ---")
    null_counts = df.null_count()
    for col in null_counts.columns:
        val = null_counts[col].to_list()[0]
        if val > 0:
            print(f"  {col}: {val} пропусков")
    
    return df


if __name__ == "__main__":
    main()