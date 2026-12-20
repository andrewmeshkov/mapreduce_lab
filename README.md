# Лабораторная №3. MapReduce

Вариант — Java. Посчитал частоты навыков, пар и троек в вакансиях с HH, сравнил зарплаты в трёх городах. Данные читал из RustFS. Результаты MapReduce и DuckDB совпали по всем 68 458 наборам.

[Отчёт](report/main.pdf) · [Результаты](results) · [Датасет](https://www.kaggle.com/datasets/pavfedotov/heaadhunter-vacancies)

## Запуск

Windows x64, Python 3.13. Нужен свободный порт 19283.

    pip install -r requirements.txt
    python setup_lab.py
    python prepare.py
    python run.py
    python verify.py
