"""
Task 5: Очистка и валидация данных (Polars)
Удаление дубликатов, обработка пропусков, приведение типов
"""
import polars as pl
import os
import sys
from import_data import load_traffic_data


def clean_traffic_data(df: pl.DataFrame) -> pl.DataFrame:
    """Выполняет очистку данных сетевого трафика."""
    print("=" * 60)
    print("ЗАДАНИЕ 5: Очистка и валидация данных")
    print("=" * 60)
    
    print(f"\nИсходное количество строк: {df.height}")
    
    # Шаг 1: Удаление дубликатов
    before = df.height
    df = df.unique()
    print(f"Шаг 1 - Удаление дубликатов: {before} -> {df.height} (удалено {before - df.height})")
    
    # Шаг 2: Обработка пропусков
    # Заполняем пропуски в response_time_ms средним значением
    before = df.height
    null_count = df.null_count().sum_horizontal().to_list()[0]
    if null_count > 0:
        mean_rt = df.select(pl.col("response_time_ms").mean()).to_series().to_list()[0]
        df = df.with_columns(
            pl.col("response_time_ms").fill_null(mean_rt)
        )
        print(f"Шаг 2 - Пропуски response_time_ms заполнены средним: {mean_rt:.2f}")
    
    # Шаг 3: Удаление строк с packet_size = 0 или отрицательным
    before = df.height
    df = df.filter(pl.col("packet_size") > 0)
    print(f"Шаг 3 - Удаление packet_size <= 0: {before} -> {df.height} (удалено {before - df.height})")
    
    # Шаг 4: Приведение типов
    df = df.with_columns([
        pl.col("packet_size").cast(pl.Int32),
        pl.col("response_time_ms").cast(pl.Float64),
        pl.col("timestamp").str.strptime(pl.Datetime, "%Y-%m-%dT%H:%M:%S%.f%z", strict=False),
    ])
    print("Шаг 4 - Приведение типов выполнено")
    
    # Шаг 5: Фильтрация некорректных значений response_time_ms
    before = df.height
    df = df.filter((pl.col("response_time_ms") >= 0) & (pl.col("response_time_ms") < 500))
    print(f"Шаг 5 - Фильтрация response_time_ms [0, 500): {before} -> {df.height} (удалено {before - df.height})")
    
    print(f"\nИтоговое количество строк после очистки: {df.height}")
    print("\n--- Типы данных после очистки ---")
    print(df.schema)
    
    return df


def main():
    json_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'network_traffic.json')
    
    if not os.path.exists(json_path):
        print(f"Файл не найден: {json_path}")
        sys.exit(1)
    
    # Загружаем
    df = load_traffic_data(json_path)
    
    # Очищаем
    df_clean = clean_traffic_data(df)
    
    print("\n--- Первые 5 строк после очистки ---")
    print(df_clean.head(5))
    
    return df_clean


if __name__ == "__main__":
    main()