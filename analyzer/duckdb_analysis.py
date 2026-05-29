"""
Task 8: Анализ через DuckDB (SQL)
SQL-запросы к Parquet-файлу с замером производительности
"""
import duckdb
import polars as pl
import os
import sys
import time
from import_data import load_traffic_data
from clean_data import clean_traffic_data


def duckdb_analysis(parquet_path: str):
    """Выполняет SQL-запросы через DuckDB к Parquet-файлу."""
    print("=" * 60)
    print("ЗАДАНИЕ 8: Анализ через DuckDB (SQL)")
    print("=" * 60)
    
    conn = duckdb.connect()
    
    start = time.time()
    
    # Запрос 1: Фильтрация по TCP, группировка по source_ip, сортировка по трафику
    result1 = conn.execute(f"""
        SELECT 
            src_ip,
            COUNT(*) as packet_count,
            SUM(packet_size) as total_bytes,
            AVG(packet_size) as avg_packet_size,
            AVG(response_time_ms) as avg_response_ms,
            ROUND(SUM(CASE WHEN status = 'ALLOW' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as allow_percent
        FROM '{parquet_path}'
        WHERE protocol = 'TCP'
        GROUP BY src_ip
        HAVING COUNT(*) > 1
        ORDER BY total_bytes DESC
        LIMIT 10
    """).fetchdf()
    
    print("\n--- Запрос 1: TCP-трафик по source IP ---")
    print(result1.to_string(index=False))
    
    # Запрос 2: Общая статистика по всем протоколам
    result2 = conn.execute(f"""
        SELECT 
            protocol,
            COUNT(*) as packet_count,
            SUM(packet_size) as total_bytes,
            AVG(packet_size) as avg_packet_size,
            MIN(packet_size) as min_packet_size,
            MAX(packet_size) as max_packet_size,
            AVG(response_time_ms) as avg_response_ms,
            ROUND(AVG(response_time_ms), 2) as avg_response_ms_rounded,
            ROUND(SUM(CASE WHEN status = 'ALLOW' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as allow_percent
        FROM '{parquet_path}'
        GROUP BY protocol
        ORDER BY total_bytes DESC
    """).fetchdf()
    
    print("\n--- Запрос 2: Сводка по протоколам ---")
    print(result2.to_string(index=False))
    
    # Запрос 3: Топ-10 самых медленных пакетов
    result3 = conn.execute(f"""
        SELECT 
            src_ip, dst_ip, protocol, packet_size, 
            ROUND(response_time_ms, 2) as response_time_ms, status
        FROM '{parquet_path}'
        ORDER BY response_time_ms DESC
        LIMIT 10
    """).fetchdf()
    
    print("\n--- Запрос 3: Топ-10 самых медленных пакетов ---")
    print(result3.to_string(index=False))
    
    duckdb_time = time.time() - start
    print(f"\nВремя выполнения DuckDB: {duckdb_time:.4f} сек")
    
    conn.close()
    return duckdb_time


def polars_analysis(df: pl.DataFrame):
    """Аналогичный анализ в Polars для сравнения производительности."""
    start = time.time()
    
    # Аналог запроса 1: TCP по source_ip
    polars_result = df.filter(pl.col("protocol") == "TCP").group_by("src_ip").agg([
        pl.count().alias("packet_count"),
        pl.col("packet_size").sum().alias("total_bytes"),
        pl.col("packet_size").mean().alias("avg_packet_size"),
        pl.col("response_time_ms").mean().alias("avg_response_ms"),
        (pl.col("status").filter(pl.col("status") == "ALLOW").count() / pl.count() * 100).alias("allow_percent"),
    ]).filter(pl.col("packet_count") > 1).sort("total_bytes", descending=True).head(10)
    
    polars_time = time.time() - start
    print(f"\nВремя выполнения Polars: {polars_time:.4f} сек")
    
    return polars_time


def main():
    json_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'network_traffic.json')
    parquet_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'network_traffic.parquet')
    
    if not os.path.exists(parquet_path):
        if os.path.exists(json_path):
            # Создаём parquet если его нет
            df = load_traffic_data(json_path)
            df_clean = clean_traffic_data(df)
            df_clean.write_parquet(parquet_path)
        else:
            print(f"Файлы не найдены")
            sys.exit(1)
    
    # DuckDB анализ
    duckdb_time = duckdb_analysis(parquet_path)
    
    # Polars анализ для сравнения
    df = pl.read_parquet(parquet_path)
    polars_time = polars_analysis(df)
    
    # Сравнение
    print("=" * 60)
    print("СРАВНЕНИЕ ПРОИЗВОДИТЕЛЬНОСТИ")
    print("=" * 60)
    print(f"DuckDB:  {duckdb_time:.4f} сек")
    print(f"Polars:  {polars_time:.4f} сек")
    ratio = duckdb_time / polars_time if polars_time > 0 else 0
    print(f"DuckDB/Polars: {ratio:.2f}x")


if __name__ == "__main__":
    main()