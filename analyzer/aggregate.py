"""
Task 6: Агрегационный анализ (Polars)
Группировка данных по протоколам с вычислением агрегатов
"""
import polars as pl
import os
import sys
from import_data import load_traffic_data
from clean_data import clean_traffic_data
import time


def aggregate_traffic(df: pl.DataFrame) -> pl.DataFrame:
    """Выполняет агрегацию по протоколам."""
    print("=" * 60)
    print("ЗАДАНИЕ 6: Агрегационный анализ")
    print("=" * 60)
    
    # Агрегация по протоколу
    agg = df.group_by("protocol").agg([
        pl.col("packet_size").sum().alias("total_traffic_bytes"),
        pl.col("packet_size").mean().alias("avg_packet_size"),
        pl.col("packet_size").min().alias("min_packet_size"),
        pl.col("packet_size").max().alias("max_packet_size"),
        pl.col("response_time_ms").mean().alias("avg_response_time_ms"),
        pl.col("response_time_ms").max().alias("max_response_time_ms"),
        pl.count().alias("packet_count"),
        (pl.col("status").filter(pl.col("status") == "ALLOW").count() / pl.count() * 100).alias("allow_percent"),
    ]).sort("packet_count", descending=True)
    
    print("\n--- Агрегация по протоколам ---")
    print(agg)
    
    # Агрегация по статусу
    agg_status = df.group_by("status").agg([
        pl.count().alias("count"),
        pl.col("packet_size").mean().alias("avg_packet_size"),
    ]).sort("count", descending=True)
    
    print("\n--- Агрегация по статусу (ALLOW/BLOCK) ---")
    print(agg_status)
    
    # Топ-5 source IP по трафику
    agg_ip = df.group_by("src_ip").agg([
        pl.col("packet_size").sum().alias("total_bytes"),
        pl.count().alias("packet_count"),
    ]).sort("total_bytes", descending=True).head(5)
    
    print("\n--- Топ-5 Source IP по объёму трафика ---")
    print(agg_ip)
    
    return agg


def main():
    json_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'network_traffic.json')
    
    if not os.path.exists(json_path):
        print(f"Файл не найден: {json_path}")
        sys.exit(1)
    
    df = load_traffic_data(json_path)
    df_clean = clean_traffic_data(df)
    
    start = time.time()
    agg = aggregate_traffic(df_clean)
    elapsed = time.time() - start
    print(f"\nВремя выполнения агрегации: {elapsed:.4f} сек")
    
    return df_clean, agg


if __name__ == "__main__":
    main()