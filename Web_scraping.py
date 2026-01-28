import requests
import csv
from datetime import datetime, timedelta
import time
import sys

def get_usd_rate_for_date(date_str):
    try:
        url = f"https://www.cbr-xml-daily.ru/archive/{date_str}/daily_json.js"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        usd_rate = data['Valute']['USD']['Value']
        usd_nominal = data['Valute']['USD']['Nominal']
        usd_name = data['Valute']['USD']['Name']
        usd_code = data['Valute']['USD']['CharCode']
        return True, usd_rate, usd_nominal, usd_name, usd_code
    except requests.exceptions.HTTPError:
        if response.status_code == 404:
            return False, "Нет данных", None, None, None
        return False, f"Ошибка {response.status_code}", None, None, None
    except Exception as e:
        return False, f"Ошибка: {str(e)}", None, None, None

def collect_30_days_data():
    print("=" * 60)
    print("СБОР ДАННЫХ ЗА 30 ДНЕЙ")
    print("=" * 60)

    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)

    print(f"Период сбора: {start_date.date()} - {end_date.date()}")
    print()

    all_rates = []
    current_date = start_date
    days_processed = 0

    while current_date <= end_date:
        date_for_url = current_date.strftime("%Y/%m/%d")
        date_for_display = current_date.strftime("%Y-%m-%d")
        weekday_name = current_date.strftime("%A")

        if current_date.weekday() >= 5:
            current_date += timedelta(days=1)
            continue

        success, result, nominal, currency_name, currency_code = get_usd_rate_for_date(date_for_url)

        if success:
            day_type = "Рабочий день"
            
            all_rates.append({
                'date': date_for_display,
                'weekday': weekday_name,
                'day_type': day_type,
                'currency_code': currency_code,
                'currency_name': currency_name,
                'nominal': nominal,
                'rate': result,
                'rate_per_one': round(float(result) / int(nominal), 4)
            })
            print(f"✓ {date_for_display} ({weekday_name}): {result} руб.")
        elif "Нет данных" in result:
            pass
        else:
            print(f"✗ {date_for_display}: {result}")

        days_processed += 1
        current_date += timedelta(days=1)

        if days_processed % 10 == 0:
            print(f"\nПрогресс: {days_processed}/30 дней обработано\n")

        time.sleep(1.1)

    return all_rates

def save_to_csv(rates_data):
    if not rates_data:
        print("Нет данных для сохранения!")
        return

    rates_data.sort(key=lambda x: x['date'])
    
    current_datetime = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"usd_rates_{current_datetime}.csv"

    try:
        with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
            writer = csv.writer(csvfile)
            
            # Заголовок документа
            writer.writerow(["ОТЧЕТ О КУРСЕ USD/RUB"])
            writer.writerow([f"Период: {rates_data[0]['date']} - {rates_data[-1]['date']}"])
            writer.writerow([f"Дата формирования: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"])
            writer.writerow([])
            
            # Раздел A: Основные данные
            writer.writerow(["РАЗДЕЛ A: ОСНОВНЫЕ ДАННЫЕ"])
            writer.writerow([])
            
            a_headers = [
                '№', 
                'Дата', 
                'День недели', 
                'Тип дня', 
                'Код валюты',
                'Валюта', 
                'Номинал', 
                'Курс (руб.)', 
                'Курс за 1 ед. (руб.)'
            ]
            writer.writerow(a_headers)
            
            for idx, rate_info in enumerate(rates_data, 1):
                a_row = [
                    idx,
                    rate_info['date'],
                    rate_info['weekday'],
                    rate_info['day_type'],
                    rate_info['currency_code'],
                    rate_info['currency_name'],
                    rate_info['nominal'],
                    rate_info['rate'],
                    rate_info['rate_per_one']
                ]
                writer.writerow(a_row)
            
            writer.writerow([])
            writer.writerow([])
            
            # Раздел B: Изменения и анализ
            writer.writerow(["РАЗДЕЛ B: ИЗМЕНЕНИЯ И АНАЛИЗ"])
            writer.writerow([])
            
            b_headers = [
                '№',
                'Дата', 
                'Курс за 1 USD (руб.)',
                'Абсолютное изменение (руб.)',
                'Относительное изменение (%)',
                'Направление',
                'Интенсивность'
            ]
            writer.writerow(b_headers)
            
            previous_rate = None
            for idx, rate_info in enumerate(rates_data, 1):
                current_rate = float(rate_info['rate_per_one'])
                
                if previous_rate is not None:
                    abs_change = round(current_rate - previous_rate, 4)
                    rel_change = round(((current_rate - previous_rate) / previous_rate) * 100, 2)
                    
                    if abs_change > 0:
                        direction = "Рост"
                        intensity = "Сильный" if rel_change > 0.5 else "Умеренный" if rel_change > 0.1 else "Слабый"
                    elif abs_change < 0:
                        direction = "Падение"
                        intensity = "Сильное" if rel_change < -0.5 else "Умеренное" if rel_change < -0.1 else "Слабое"
                    else:
                        direction = "Без изменений"
                        intensity = "Стабильно"
                else:
                    abs_change = 0.0
                    rel_change = 0.0
                    direction = "Начальная точка"
                    intensity = "—"
                
                b_row = [
                    idx,
                    rate_info['date'],
                    current_rate,
                    f"{abs_change:+.4f}",
                    f"{rel_change:+.2f}%",
                    direction,
                    intensity
                ]
                writer.writerow(b_row)
                previous_rate = current_rate
            
            writer.writerow([])
            writer.writerow([])
            
            # Раздел C: Сводная статистика
            writer.writerow(["РАЗДЕЛ C: СВОДНАЯ СТАТИСТИКА"])
            writer.writerow([])
            
            rates_values = [float(r['rate_per_one']) for r in rates_data]
            changes = []
            
            for i in range(1, len(rates_values)):
                change = ((rates_values[i] - rates_values[i-1]) / rates_values[i-1]) * 100
                changes.append(change)
            
            # Статистика по дням недели
            weekday_stats = {}
            for rate in rates_data:
                weekday = rate['weekday']
                if weekday not in weekday_stats:
                    weekday_stats[weekday] = {'count': 0, 'rates': []}
                weekday_stats[weekday]['count'] += 1
                weekday_stats[weekday]['rates'].append(float(rate['rate_per_one']))
            
            # Записываем статистику
            writer.writerow(["Показатель", "Значение", "Единица измерения"])
            writer.writerow(["Период наблюдения", f"{len(rates_data)} дней", "дней"])
            writer.writerow(["Средний курс", f"{sum(rates_values) / len(rates_values):.4f}", "руб./USD"])
            writer.writerow(["Минимальный курс", f"{min(rates_values):.4f}", "руб./USD"])
            writer.writerow(["Максимальный курс", f"{max(rates_values):.4f}", "руб./USD"])
            writer.writerow(["Размах колебаний", f"{(max(rates_values) - min(rates_values)):.4f}", "руб."])
            
            if changes:
                avg_change = sum(changes) / len(changes)
                max_increase = max(changes)
                max_decrease = min(changes)
                
                writer.writerow(["Среднее дневное изменение", f"{avg_change:+.2f}", "%"])
                writer.writerow(["Максимальный рост", f"{max_increase:+.2f}", "%"])
                writer.writerow(["Максимальное падение", f"{max_decrease:+.2f}", "%"])
            
            writer.writerow([])
            writer.writerow(["Статистика по дням недели:", "", ""])
            writer.writerow(["День недели", "Количество дней", "Средний курс (руб.)"])
            
            for weekday, stats in weekday_stats.items():
                avg_rate = sum(stats['rates']) / len(stats['rates'])
                writer.writerow([weekday, stats['count'], f"{avg_rate:.4f}"])
            
            writer.writerow([])
            writer.writerow(["КАТЕГОРИИ ИЗМЕНЕНИЙ:", "", ""])
            
            # Анализ направлений изменений
            positive_changes = sum(1 for c in changes if c > 0)
            negative_changes = sum(1 for c in changes if c < 0)
            neutral_changes = sum(1 for c in changes if c == 0)
            
            writer.writerow(["Дней с ростом курса", positive_changes, f"{positive_changes/len(changes)*100:.1f}%"])
            writer.writerow(["Дней с падением курса", negative_changes, f"{negative_changes/len(changes)*100:.1f}%"])
            writer.writerow(["Дней без изменений", neutral_changes, f"{neutral_changes/len(changes)*100:.1f}%"])

        print_analysis(rates_data, filename)

    except Exception as e:
        print(f"Ошибка сохранения: {e}")

def print_analysis(rates_data, filename):
    print("\n" + "=" * 60)
    print("АНАЛИТИЧЕСКИЙ ОТЧЕТ")
    print("=" * 60)
    print(f"Файл сохранен: {filename}")
    print(f"Дата формирования: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Всего записей: {len(rates_data)}")
    print(f"Период: {rates_data[0]['date']} - {rates_data[-1]['date']}")
    
    print("\n" + "-" * 60)
    print("РАЗДЕЛЫ В ФАЙЛЕ:")
    print("-" * 60)
    print("A: Основные данные - полная информация о курсах")
    print("B: Изменения и анализ - динамика и тенденции")
    print("C: Сводная статистика - итоги и распределения")
    
    print("\n" + "-" * 60)
    print("КРАТКАЯ СТАТИСТИКА:")
    print("-" * 60)
    
    rates_values = [float(r['rate_per_one']) for r in rates_data]
    changes = []
    
    for i in range(1, len(rates_values)):
        change = ((rates_values[i] - rates_values[i-1]) / rates_values[i-1]) * 100
        changes.append(change)
    
    print(f"Средний курс: {sum(rates_values) / len(rates_values):.4f} руб.")
    print(f"Диапазон: {min(rates_values):.4f} - {max(rates_values):.4f} руб.")
    
    if changes:
        avg_change = sum(changes) / len(changes)
        print(f"Среднее изменение: {avg_change:+.2f}%")
        
        positive_days = sum(1 for c in changes if c > 0)
        print(f"Дней роста: {positive_days} ({positive_days/len(changes)*100:.1f}%)")

def main():
    print("=" * 60)
    print("СБОР И АНАЛИЗ КУРСА ДОЛЛАРА ЗА 30 ДНЕЙ")
    print("=" * 60)
    
    print("Структура отчета:")
    print("• Раздел A: Основные данные")
    print("• Раздел B: Изменения и анализ") 
    print("• Раздел C: Сводная статистика")
    print("=" * 60)

    rates_data = collect_30_days_data()

    if rates_data:
        save_to_csv(rates_data)
    else:
        print("Не удалось собрать данные.")

    print("\n" + "=" * 60)
    print("ЗАВЕРШЕНО!")
    print("=" * 60)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nПрограмма прервана пользователем.")
        sys.exit(0)