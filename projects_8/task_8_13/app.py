import pandas as pd
import matplotlib
matplotlib.use("Agg")  # Серверный режим без GUI
import matplotlib.pyplot as plt
from io import BytesIO
from flask import Flask, render_template, jsonify, send_file
from sqlalchemy import create_engine

app = Flask(__name__)
matplotlib.rcParams["font.family"] = "DejaVu Sans"


ENGINE = create_engine(
    "postgresql+psycopg2://postgres:student@localhost:5435/student_task"
)


# =============================================================
#   МАРШРУТЫ
# =============================================================

@app.route("/")
def index():
    return render_template("index.html")


# --- API для статистики (нейтральные URL без слова count) ---
@app.route("/api/metric/<name>")
def get_metric(name):
    try:
        df = pd.read_sql("SELECT price FROM prices", ENGINE)

        if name == "mean":
            value = f"{df['price'].mean():,.2f} ₽".replace(",", " ")
            label = "Средняя цена по магазину"
        elif name == "median":
            value = f"{df['price'].median():,.2f} ₽".replace(",", " ")
            label = "Медианная цена"
        elif name == "total":
            value = f"{int(df['price'].count())} шт."
            label = "Всего ценников в базе"
        elif name == "max":
            value = f"{df['price'].max():,.2f} ₽".replace(",", " ")
            label = "Максимальная цена товара"
        else:
            return jsonify({"error": "Неизвестная метрика"}), 400

        return jsonify({"label": label, "value": value})

    except Exception as e:
        print(f"ERROR в /api/metric/{name}: {e}")
        return jsonify({"error": str(e)}), 500


# --- API для графиков ---
@app.route("/api/chart/<kind>")
def get_chart(kind):
    try:
        fig, ax = plt.subplots(figsize=(8.5, 5))

        if kind == "histogram":
            df = pd.read_sql("SELECT price FROM prices", ENGINE)
            median_price = df["price"].median()

            ax.hist(df["price"], bins=15, color="#f0ad4e", edgecolor="white")
            ax.axvline(
                median_price,
                color="crimson",
                linestyle="--",
                linewidth=1.6,
                label=f"Медиана: {median_price:,.2f} ₽".replace(",", " "),
            )

            ax.set_xlabel("Цена товара (руб.)")
            ax.set_ylabel("Количество записей")
            ax.set_title("Распределение цен в интернет-магазине", fontweight="bold")
            ax.legend()

        elif kind == "categories":
            df_cat = pd.read_sql("""
                SELECT p.category AS category,
                       ROUND(AVG(pr.price)::numeric, 2) AS avg_price
                FROM prices pr
                JOIN products p ON pr.product_id = p.id
                GROUP BY p.category
                ORDER BY avg_price ASC
            """, ENGINE)

            # Согласованная метрика: общее среднее по ВСЕМ ценам (как в кнопке «Среднее»)
            df_all = pd.read_sql("SELECT price FROM prices", ENGINE)
            overall_avg = df_all["price"].mean()

            bars = ax.barh(
                df_cat["category"],
                df_cat["avg_price"],
                color="#2A9D8F",
                edgecolor="white",
                height=0.55,
            )

            for bar, val in zip(bars, df_cat["avg_price"]):
                ax.text(
                    bar.get_width() + (df_cat["avg_price"].max() * 0.015),
                    bar.get_y() + bar.get_height() / 2,
                    f"{val:,.0f} ₽".replace(",", " "),
                    va="center",
                    fontsize=9,
                )

            ax.axvline(
                overall_avg,
                color="darkorange",
                linestyle="--",
                linewidth=1.6,
                label=f"Общее среднее: {overall_avg:,.2f} ₽".replace(",", " "),
            )

            ax.set_xlim(0, df_cat["avg_price"].max() * 1.22)
            ax.set_xlabel("Средняя цена (руб.)")
            ax.set_title("Средняя цена товаров по категориям", fontweight="bold")
            ax.legend(loc="lower right")

        else:
            plt.close(fig)
            return jsonify({"error": "Неизвестный тип графика"}), 400

        plt.tight_layout()

        buf = BytesIO()
        plt.savefig(buf, format="png", dpi=130, bbox_inches="tight")
        plt.close(fig)
        buf.seek(0)

        return send_file(buf, mimetype="image/png")

    except Exception as e:
        print(f"ERROR в /api/chart/{kind}: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
