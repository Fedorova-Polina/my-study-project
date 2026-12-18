
import psycopg2
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import Patch

# -----------------------------------------------------------------------------
# БЛОК 1: ПОДКЛЮЧЕНИЕ И ИЗВЛЕЧЕНИЕ ДАННЫХ
# -----------------------------------------------------------------------------

connection = None

try:
    connection = psycopg2.connect(
        host="localhost",
        port="5435",               # Проверьте ваш порт (например, 5432 или 5435)
        user="postgres",
        password="student",     # Впишите ваш пароль из docker-compose.yml
        database="student_task"       # Впишите имя базы с таблицами products и prices
    )
    print("✓ Подключение установлено")

    # --- Запрос 1: средняя цена и количество записей о ценах по категориям ---
    df_categories = pd.read_sql("""
        SELECT
            p.category                       AS category,
            ROUND(AVG(pr.price)::numeric, 2) AS avg_price,
            COUNT(pr.id)                     AS total_prices
        FROM prices pr
        JOIN products p ON pr.product_id = p.id
        GROUP BY p.category
        ORDER BY avg_price DESC
    """, connection)

    # --- Запрос 2: количество уникальных товаров по категориям (для круговой) ---
    df_prod_counts = pd.read_sql("""
        SELECT
            category,
            COUNT(id) AS products_cnt
        FROM products
        GROUP BY category
        ORDER BY products_cnt DESC
    """, connection)

    # --- Запрос 3: все цены с названиями товаров (для гистограммы и аномалий) ---
    df_all = pd.read_sql("""
        SELECT
            p.name AS product_name,
            p.category,
            pr.price
        FROM prices pr
        JOIN products p ON pr.product_id = p.id
    """, connection)

    # --- Запрос 4: аномалии — товары, у которых вообще нет ни одной цены ---
    df_missing = pd.read_sql("""
        SELECT
            p.name AS product_name,
            p.category
        FROM products p
        LEFT JOIN prices pr ON p.id = pr.product_id
        WHERE pr.id IS NULL
    """, connection)

    print(f"Категорий в выборке:           {len(df_categories)}")
    print(f"Всего записей о ценах:         {len(df_all)}")
    print(f"Товаров без цены (аномалии):   {len(df_missing)}")

except Exception as error:
    print(f"Ошибка подключения: {error}")
    raise SystemExit

finally:
    if connection:
        connection.close()
        print("✓ Соединение закрыто\n")


# -----------------------------------------------------------------------------
# БЛОК 2: ПОДГОТОВКА ДАННЫХ ДЛЯ ГРАФИКОВ
# -----------------------------------------------------------------------------

# Порог «высокой цены» — категории со средней ценой выше него выделим красным
PRICE_THRESHOLD = 15000.0
overall_avg = df_categories["avg_price"].mean()

bar_colors = [
    "#d9534f" if p >= PRICE_THRESHOLD else "#4a90d9"
    for p in df_categories["avg_price"]
]

# Подписи для круговой диаграммы вида «Электроника (20 шт.)»
pie_labels = [
    f"{row.category} ({row.products_cnt} шт.)"
    for row in df_prod_counts.itertuples()
]

# Поиск статистических выбросов (аномально высоких цен выше Q3 + 1.5 * IQR)
q1 = df_all["price"].quantile(0.25)
q3 = df_all["price"].quantile(0.75)
iqr = q3 - q1
upper_bound = q3 + 1.5 * iqr
df_outliers = df_all[df_all["price"] > upper_bound]


# -----------------------------------------------------------------------------
# БЛОК 3: ПОСТРОЕНИЕ ГРАФИКОВ (ИСПРАВЛЕННАЯ ВЁРСТКА БЕЗ НАЛОЖЕНИЙ)
# -----------------------------------------------------------------------------

plt.rcParams.update({
    "font.family":       "DejaVu Sans",
    "font.size":         10,
    "axes.spines.top":   False,
    "axes.spines.right": False,
    "axes.grid":         True,
    "grid.alpha":        0.3,
    "grid.linestyle":    "--",
    "figure.dpi":        130,
})

fig = plt.figure(figsize=(16, 11))
fig.suptitle("Анализ базы данных интернет-магазина", fontsize=16, fontweight="bold", y=1.03)

# Увеличили hspace до 0.55, чтобы подписи осей сверху не залезали на заголовки снизу
gs = gridspec.GridSpec(2, 3, figure=fig,
                       height_ratios=[5, 4.5],
                       width_ratios=[2, 1, 2],
                       hspace=0.55, wspace=0.35)

ax1 = fig.add_subplot(gs[0, 0:2])
ax2 = fig.add_subplot(gs[0, 2])
ax3 = fig.add_subplot(gs[1, 0])
ax4 = fig.add_subplot(gs[1, 1:3])


# ── ГРАФИК 1: Средняя цена по категориям ──
bars1 = ax1.barh(
    df_categories["category"],
    df_categories["avg_price"],
    color=bar_colors,
    edgecolor="white",
    height=0.55,
)

for bar, val in zip(bars1, df_categories["avg_price"]):
    ax1.text(
        bar.get_width() + (df_categories["avg_price"].max() * 0.015),
        bar.get_y() + bar.get_height() / 2,
        f"{val:,.0f} руб.".replace(",", " "),
        va="center", fontsize=9,
    )

ax1.axvline(overall_avg, color="darkorange", linestyle="--",
            linewidth=1.3, label=f"Среднее по категориям: {overall_avg:,.0f} руб.".replace(",", " "))

ax1.set_xlim(0, df_categories["avg_price"].max() * 1.25)
ax1.set_xlabel("Средняя цена (руб.)")
ax1.set_title("Средняя цена по категориям товаров", fontweight="bold", pad=10)

# Переносим легенду в правый верхний угол (там пусто, так как сверху короткие столбцы!)
legend_patches = [
    Patch(facecolor="#4a90d9", label=f"Бюджетный / средний (< {PRICE_THRESHOLD:,.0f} руб.)".replace(",", " ")),
    Patch(facecolor="#d9534f", label=f"Дорогой сегмент (≥ {PRICE_THRESHOLD:,.0f} руб.)".replace(",", " ")),
    Patch(facecolor="darkorange", label=f"Общее среднее: {overall_avg:,.0f} руб.".replace(",", " ")),
]
ax1.legend(handles=legend_patches, fontsize=8, loc="upper right")


# ── ГРАФИК 2: Количество ценников по категориям ──
bars2 = ax2.bar(
    df_categories["category"],
    df_categories["total_prices"],
    color="#5cb85c",
    edgecolor="white",
    width=0.55,
)

for bar in bars2:
    ax2.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 0.6,
        str(int(bar.get_height())),
        ha="center", fontsize=9,
    )

ax2.set_ylim(0, max(df_categories["total_prices"]) * 1.18)
ax2.set_ylabel("Количество записей в prices")
ax2.set_title("Количество ценников\nпо категориям", fontweight="bold", pad=10)
ax2.set_xticks(range(len(df_categories)))
ax2.set_xticklabels(df_categories["category"], rotation=30, ha="right", fontsize=8)


# ── ГРАФИК 3: Круговая диаграмма ──
pie_colors = ["#7b68ee", "#4a90d9", "#2ecc71", "#f0ad4e", "#e74c3c"]

wedges, texts, autotexts = ax3.pie(
    df_prod_counts["products_cnt"],
    labels=None,
    autopct="%1.0f%%",
    colors=pie_colors[:len(df_prod_counts)],
    startangle=90,
    wedgeprops={"edgecolor": "white", "linewidth": 1.5},
    pctdistance=0.68,
)

for autotext in autotexts:
    autotext.set_fontsize(9)
    autotext.set_fontweight("bold")

ax3.set_title("Структура ассортимента\nпо категориям", fontweight="bold", pad=10)

# Опустили легенду чуть ниже (-0.42), чтобы не наезжала на «20%»
ax3.legend(
    wedges, pie_labels,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.02),
    ncol=2,
    fontsize=8,
    frameon=False,
)



# ── ГРАФИК 4: Гистограмма распределения цен ──
counts, bin_edges, patches4 = ax4.hist(
    df_all["price"],
    bins=15,
    color="#f0ad4e",
    edgecolor="white",
)

median_price = df_all["price"].median()
ax4.axvline(median_price, color="crimson", linestyle="--",
            linewidth=1.5, label=f"Медиана: {median_price:,.0f} руб.".replace(",", " "))

# Сдвинули текст аномалии левее (на 0.42 от максимума), чтобы не задевал жёлтую рамку справа
max_row = df_all.loc[df_all["price"].idxmax()]
ax4.annotate(
    f"Макс. цена (выброс):\n{max_row['product_name']}\n({max_row['price']:,.0f} руб.)".replace(",", " "),
    xy=(max_row["price"], 1),
    xytext=(max_row["price"] * 0.42, max(counts) * 0.48),
    arrowprops={"arrowstyle": "->", "color": "crimson", "lw": 1.3},
    fontsize=8, color="crimson", fontweight="bold",
)

ax4.set_xlabel("Цена товара (руб.)")
ax4.set_ylabel("Количество записей")
ax4.set_title("Распределение цен в магазине", fontweight="bold", pad=10)
ax4.legend(fontsize=8, loc="upper center")

stats_text = (
    f"Всего ценников: {len(df_all)}\n"
    f"Среднее: {df_all['price'].mean():,.0f} руб.\n"
    f"Медиана: {median_price:,.0f} руб.\n"
    f"Ст. откл.: {df_all['price'].std():,.0f} руб."
).replace(",", " ")

ax4.text(0.97, 0.95, stats_text,
         transform=ax4.transAxes,
         va="top", ha="right", fontsize=8,
         bbox={"boxstyle": "round,pad=0.4", "facecolor": "lightyellow",
               "edgecolor": "lightgray", "alpha": 0.9})

anomaly_msg = (
    f"⚠ Анализ аномалий: товаров без цен — {len(df_missing)} шт.; "
    f"статистических выбросов выше Q3+1.5·IQR ({upper_bound:,.0f} руб.) — {len(df_outliers)} записей "
    f"(флагманская электроника и техника)."
).replace(",", " ")

fig.text(
    0.5, -0.04,
    anomaly_msg,
    ha="center", fontsize=9, color="#8b0000",
    bbox={"boxstyle": "round,pad=0.4", "facecolor": "#fff3f3", "edgecolor": "#d9534f"}
)


# -----------------------------------------------------------------------------
# БЛОК 4: СОХРАНЕНИЕ
# -----------------------------------------------------------------------------

OUTPUT_FILE = "shop_charts.png"
plt.savefig(OUTPUT_FILE, bbox_inches="tight", dpi=150)
print(f"✓ График сохранён: {OUTPUT_FILE}")
plt.show()

