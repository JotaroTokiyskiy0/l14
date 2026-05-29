"""
Task 9: Визуализация результатов
Построение графиков с помощью Plotly
"""
import polars as pl
import plotly.express as px
import plotly.graph_objects as go
import os
import sys
from import_data import load_traffic_data
from clean_data import clean_traffic_data


def create_visualizations(df: pl.DataFrame, output_dir: str):
    """Создаёт визуализации данных сетевого трафика."""
    print("=" * 60)
    print("ЗАДАНИЕ 9: Визуализация результатов")
    print("=" * 60)
    
    # Убедимся, что директория существует
    os.makedirs(output_dir, exist_ok=True)
    
    # График 1: Временной ряд — количество пакетов по протоколам во времени
    print("\nСоздание графика 1: Временной ряд трафика по протоколам...")
    
    # Группируем по времени (минуты) и протоколу
    df_time = df.with_columns(
        pl.col("timestamp").dt.truncate("1m").alias("time_bucket")
    )
    
    traffic_over_time = df_time.group_by(["time_bucket", "protocol"]).agg([
        pl.count().alias("packet_count"),
        pl.col("packet_size").sum().alias("total_bytes"),
    ]).sort("time_bucket")
    
    fig1 = px.line(
        traffic_over_time.to_pandas(),
        x="time_bucket",
        y="packet_count",
        color="protocol",
        title="Динамика сетевого трафика по протоколам (пакетов/мин)",
        labels={"time_bucket": "Время", "packet_count": "Количество пакетов", "protocol": "Протокол"},
        markers=True,
    )
    fig1.update_layout(
        xaxis_title="Время",
        yaxis_title="Количество пакетов",
        legend_title="Протокол",
        template="plotly_white",
        hovermode="x unified",
    )
    fig1.write_html(os.path.join(output_dir, "traffic_timeseries.html"))
    
    # График 2: Гистограмма распределения размеров пакетов по протоколам
    print("Создание графика 2: Гистограмма распределения размеров пакетов...")
    
    fig2 = px.histogram(
        df.to_pandas(),
        x="packet_size",
        color="protocol",
        nbins=30,
        title="Распределение размеров пакетов по протоколам",
        labels={"packet_size": "Размер пакета (байт)", "count": "Количество", "protocol": "Протокол"},
        barmode="overlay",
        opacity=0.7,
    )
    fig2.update_layout(
        xaxis_title="Размер пакета (байт)",
        yaxis_title="Количество",
        legend_title="Протокол",
        template="plotly_white",
        bargap=0.05,
    )
    fig2.write_html(os.path.join(output_dir, "packet_size_distribution.html"))
    
    # График 3: Круговая диаграмма распределения протоколов
    print("Создание графика 3: Круговая диаграмма протоколов...")
    
    proto_counts = df.group_by("protocol").agg([
        pl.count().alias("count")
    ]).sort("count", descending=True)
    
    fig3 = px.pie(
        proto_counts.to_pandas(),
        values="count",
        names="protocol",
        title="Распределение пакетов по протоколам",
        hole=0.4,
        color_discrete_sequence=px.colors.qualitative.Set3,
    )
    fig3.update_traces(
        textposition="inside",
        textinfo="percent+label",
        pull=[0.05 if i == 0 else 0 for i in range(len(proto_counts))],
    )
    fig3.update_layout(template="plotly_white")
    fig3.write_html(os.path.join(output_dir, "protocol_pie_chart.html"))
    
    # График 4: Bar chart — среднее время ответа по протоколам
    print("Создание графика 4: Среднее время ответа по протоколам...")
    
    rt_by_proto = df.group_by("protocol").agg([
        pl.col("response_time_ms").mean().alias("avg_response_ms"),
        pl.col("response_time_ms").std().alias("std_response_ms"),
    ]).sort("avg_response_ms", descending=True)
    
    fig4 = px.bar(
        rt_by_proto.to_pandas(),
        x="protocol",
        y="avg_response_ms",
        error_y="std_response_ms",
        title="Среднее время отклика по протоколам",
        labels={"protocol": "Протокол", "avg_response_ms": "Среднее время отклика (мс)"},
        color="protocol",
        color_discrete_sequence=px.colors.qualitative.Pastel,
    )
    fig4.update_layout(
        xaxis_title="Протокол",
        yaxis_title="Среднее время отклика (мс)",
        showlegend=False,
        template="plotly_white",
    )
    fig4.write_html(os.path.join(output_dir, "avg_response_by_protocol.html"))
    
    print(f"\nГрафики сохранены в: {output_dir}/")
    print("  - traffic_timeseries.html (Временной ряд)")
    print("  - packet_size_distribution.html (Гистограмма размеров)")
    print("  - protocol_pie_chart.html (Круговая диаграмма)")
    print("  - avg_response_by_protocol.html (Среднее время отклика)")


def main():
    json_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'network_traffic.json')
    output_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'plots')
    
    if not os.path.exists(json_path):
        print(f"Файл не найден: {json_path}")
        sys.exit(1)
    
    df = load_traffic_data(json_path)
    df_clean = clean_traffic_data(df)
    create_visualizations(df_clean, output_dir)


if __name__ == "__main__":
    main()