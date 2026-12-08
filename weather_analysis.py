import requests
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import openpyxl  # используется pandas как движок для Excel, но импортируем явно для ясности

# ----------------------------- 1. Настройки -----------------------------
CITIES = {
    "Москва": {"latitude": 55.75, "longitude": 37.62},
    "Санкт-Петербург": {"latitude": 59.93, "longitude": 30.33},
    "Новосибирск": {"latitude": 55.03, "longitude": 82.92},
    "Екатеринбург": {"latitude": 56.85, "longitude": 60.61},
}

BASE_URL = "https://api.open-meteo.com/v1/forecast"
PAST_DAYS = 7

# ----------------------------- 2. Сбор данных ---------------------------
def fetch_weather(city_name: str, lat: float, lon: float) -> pd.DataFrame:
    """Запрашивает почасовую температуру за последние PAST_DAYS дней."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m",
        "past_days": PAST_DAYS,
        "forecast_days": 1,  # только прошлое, без прогноза
        "timezone": "auto",
    }
    response = requests.get(BASE_URL, params=params, timeout=15)
    response.raise_for_status()
    data = response.json()

    df = pd.DataFrame({
        "time": data["hourly"]["time"],
        "temperature": data["hourly"]["temperature_2m"],
    })
    df["time"] = pd.to_datetime(df["time"])
    df["city"] = city_name
    return df


def collect_all_cities() -> pd.DataFrame:
    frames = []
    for city, coords in CITIES.items():
        print(f"Загрузка данных для {city}...")
        frames.append(fetch_weather(city, **coords))
    return pd.concat(frames, ignore_index=True)

# ----------------------------- 3. Очистка ------------------------------
def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.dropna(subset=["temperature"])
    df = df.sort_values(["city", "time"]).reset_index(drop=True)
    return df

# ----------------------------- 4. Визуализация -------------------------
def plot_line_temperature(df: pd.DataFrame) -> None:
    plt.figure(figsize=(12, 6))
    for city in df["city"].unique():
        subset = df[df["city"] == city]
        plt.plot(subset["time"], subset["temperature"], label=city, linewidth=1.2)

    plt.title("Почасовая температура за последние 7 дней")
    plt.xlabel("Дата и время")
    plt.ylabel("Температура (°C)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("temperature_line.png", dpi=150)
    plt.show()


def plot_heatmap_daily_avg(df: pd.DataFrame) -> None:
    df["date"] = df["time"].dt.date
    pivot = df.pivot_table(
        values="temperature", index="date", columns="city", aggfunc="mean"
    )

    plt.figure(figsize=(10, 6))
    sns.heatmap(pivot, annot=True, fmt=".1f", cmap="coolwarm", cbar_kws={"label": "°C"})
    plt.title("Средняя температура по дням и городам")
    plt.xlabel("Город")
    plt.ylabel("Дата")
    plt.tight_layout()
    plt.savefig("temperature_heatmap.png", dpi=150)
    plt.show()

# ----------------------------- 5. Экспорт в Excel ----------------------
def save_to_excel(df: pd.DataFrame, filename: str = "weather_report.xlsx") -> None:
    # Создаём сводную таблицу: средняя температура по дням и городам
    df["date"] = df["time"].dt.date
    summary = df.pivot_table(
        values="temperature", index="date", columns="city", aggfunc="mean"
    ).round(1)

    with pd.ExcelWriter(filename, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Raw data", index=False)
        summary.to_excel(writer, sheet_name="Daily average")

    print(f"Отчёт сохранён в файл: {filename}")

# ----------------------------- 6. Точка входа ---------------------------
def main():
    raw_df = collect_all_cities()
    clean_df = clean_data(raw_df)

    plot_line_temperature(clean_df)
    plot_heatmap_daily_avg(clean_df)
    save_to_excel(clean_df)

    print("\nГотово! Проверьте файлы:")
    print("  • temperature_line.png")
    print("  • temperature_heatmap.png")
    print("  • weather_report.xlsx")


if __name__ == "__main__":
    main()
