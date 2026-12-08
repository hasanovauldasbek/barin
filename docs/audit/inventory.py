from pathlib import Path
from collections import Counter
from playwright.sync_api import sync_playwright
root=Path(__file__).parent
with sync_playwright() as p:
    b=p.chromium.launch(channel="msedge")
    t=b.new_page()
    t.goto("http://127.0.0.1:8765/")
    types,plans=t.evaluate("""()=>[TYPES,['balanced','kelly'].map(k=>Array.from({length:DAYS},(_,i)=>curriculum(i+1,k)))]""")
assert len(types)==27
checks='смешение операций|повтор слов|способ проверки речи|нейтральное условие|размер поля|длительность показа|плотность отвлечений|альтернативные правила|длина ряда|цена смены правила|эффект порядка|цена чередования|валидность вывода|обратная импликация|влияние сюжета|единственность ключа|допущения|ложные тревоги|интерференция|зависимость от темы|отражения|базовая частота|несколько порядков|рубрика доводов|пропуски|моторный темп|моторный темп'.split('|')
assert list(types)=='math words count stroop schulte pattern search sequence digits switch reverse redblack deduct conditional wason matrix applied nback pairs reading rotation probability order arguments inhibition redblack_black redblack_red'.split()
counts=[]
for plan in plans:
    assert len(plan)==1827 and all(plan)
    c=Counter(x for day in plan for x in day)
    assert not set(c)-types.keys()
    counts.append(c)
a,b=counts
lines=['# Реестр базовых упражнений','',f'Число назначений по curriculum за 1827 дней. Всего {a.total()} в balanced и {b.total()} в kelly. Это расписание без учёта выполнения, повторений и свободной практики. Ноль означает отсутствие в данном маршруте. Все строки пока требуют экспертизы. Отдельный протокол 11 разобран в [паспорте](NBACK.md).','','|Код|Упражнение|balanced|kelly|Что проверить|','|---|---|---:|---:|---|']
for (k,v),q in zip(types.items(),checks):
    lines.append(f"|{k}|{v['name']}|{a[k]}|{b[k]}|{q}|")
(root/'REGISTRY.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
