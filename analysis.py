"""Итоговая проверка, уточнение разметки и анализ рецензий."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# 1. Читаем результат предобработки, не меняя исходный CSV.
books = pd.read_csv("books_normalized.csv")
unknown = "Не определено по заголовкам"
books["philosophical_area"] = books["philosophical_area_draft"]
books["tradition_topic"] = books["tradition_topic_draft"]
books["classification_source"] = books["review_url"]
books["classification_note"] = "Предварительная классификация по заголовкам книги и рецензии."

# 2. Уточняем пять неясных записей по доступным фрагментам PDF.
# Это аналитические категории исследования, а не самоидентификация авторов.
corrections = {
    "hse_21880": (
        "Философия культуры и эстетика",
        "https://philosophy.hse.ru/article/download/21880/18774",
        "Рецензия на исследование кино, популярной культуры и интерпретаций фильмов.",
    ),
    "hse_14115": (
        "Междисциплинарные гуманитарные исследования",
        "https://philosophy.hse.ru/article/download/14115/13502",
        "Литературная биография, положение автора и культурные институты.",
    ),
    "hse_13658": (
        "История философии и интеллектуальная история",
        "https://philosophy.hse.ru/article/download/13658/13382",
        "Месмеризм в контексте интеллектуальной истории Просвещения.",
    ),
    "hse_9808": (
        "Междисциплинарные гуманитарные исследования",
        "https://philosophy.hse.ru/article/download/9808/10726",
        "История общественной мысли, гендерных представлений и биография.",
    ),
    "hse_7812": (
        "Метафизика и онтология",
        "https://philosophy.hse.ru/article/download/7812/8612",
        "Нечеловеческий мир, границы мысли, небытие и философский пессимизм.",
    ),
}
for review_id, (area, url, note) in corrections.items():
    mask = books["review_id"].eq(review_id)
    assert mask.sum() == 1, f"Нужна проверка записи {review_id}"
    books.loc[mask, "philosophical_area"] = area
    books.loc[mask, "classification_source"] = url
    books.loc[mask, "classification_note"] = note
    books.loc[mask, "classification_status"] = "Уточнено по фрагментам PDF"

books.loc[books["review_id"].eq("hse_7812"), "tradition_topic"] = "Философский пессимизм"

# 3. Проверяем качество данных и сохраняем финальную таблицу.
assert len(books) == 94
assert books["review_book_id"].is_unique
assert books["review_id"].nunique() == 93
assert books["review_year"].between(2017, 2025).all()
assert books[["book_title", "publisher_norm", "book_year", "review_url",
              "philosophical_area", "tradition_topic"]].notna().all().all()
assert books.groupby("review_id")["philosophical_area"].nunique().max() == 1
books.to_csv("books_final.csv", index=False, encoding="utf-8-sig")

# 4. Считаем рецензии, а не строки таблицы книг.
reviews = books.drop_duplicates("review_id")
annual = reviews.groupby("review_year").size()
areas = reviews["philosophical_area"].value_counts()
area_by_year = pd.crosstab(reviews["review_year"], reviews["philosophical_area"])
shares = area_by_year.div(annual, axis=0) * 100

# Отдельные соавторы разделены запятой; совместные издатели — точкой с запятой.
# Каждая пара (рецензия, автор/издатель) учитывается только один раз.
def count_entities(column, separator):
    pairs = books[["review_id", column]].dropna().copy()
    pairs[column] = pairs[column].str.split(separator)
    pairs = pairs.explode(column)
    pairs[column] = pairs[column].str.strip()
    pairs = pairs[pairs[column].ne("")].drop_duplicates()
    return pairs[column].value_counts()

authors = count_entities("book_author_norm", ",")
publishers = count_entities("publisher_norm", ";")
known_topics = books.loc[books["tradition_topic"].ne(unknown),
                         ["review_id", "tradition_topic"]].drop_duplicates()
unique_editions = books[["book_author_norm", "title_norm", "publisher_norm",
                        "book_year"]].drop_duplicates()

print("Число рецензий:", len(reviews))
print("Связей рецензия–книга:", len(books))
print("Уникальных изданий (по библиографическому ключу):", len(unique_editions))
print("\nПропуски в основных полях:")
print(books[["book_author_norm", "publication_place_norm", "publisher_norm",
             "book_year", "book_title"]].isna().sum())
print("\nРецензии по годам:\n", annual.to_string())
print("\nТематические области:\n", areas.to_string())
print("\nЧисло рецензий по авторам:\n", authors.head(10).to_string())
print("\nЧисло рецензий по издательствам:\n", publishers.head(10).to_string())
print("\nРецензии хотя бы с одной установленной меткой направления/темы:",
      known_topics["review_id"].nunique(), "из", len(reviews))
print(known_topics["tradition_topic"].value_counts().to_string())
print("\nРаспределение областей в процентах по годам:\n", shares.round(1).to_string())

# 5. Строим три графика и сохраняем PNG в текущей папке.
plt.rcParams["font.family"] = "DejaVu Sans"

def finish(fig, filename):
    fig.tight_layout()
    fig.savefig(filename, dpi=180, bbox_inches="tight")
    plt.show()
    plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 4))
ax.bar(annual.index.astype(str), annual.values, color="#395B72")
ax.bar_label(ax.containers[0])
ax.set(title="Количество книжных рецензий по годам", xlabel="Год рецензии",
       ylabel="Количество рецензий")
ax.set_ylim(0, annual.max() + 3)
finish(fig, "reviews_by_year.png")

fig, ax = plt.subplots(figsize=(12, 6))
ordered = areas.sort_values()
ax.barh(ordered.index, ordered.values, color="#395B72")
ax.bar_label(ax.containers[0])
ax.set(title="Основные тематические области (предварительная разметка)",
       xlabel="Количество рецензий")
ax.set_xlim(0, ordered.max() + 4)
finish(fig, "philosophical_areas.png")

fig, ax = plt.subplots(figsize=(10, 5))
for area in areas.head(3).index:
    ax.plot(shares.index, shares[area], marker="o", label=area)
ax.set(title="Динамика долей трёх наиболее представленных областей",
       xlabel="Год рецензии", ylabel="Доля рецензий за год, %")
ax.set_xticks(shares.index)
ax.set_ylim(bottom=0)
ax.grid(axis="y", alpha=0.25)
ax.legend(fontsize=8, loc="best")
finish(fig, "areas_over_time.png")

print("\nГотово: books_final.csv и три PNG-графика.")
