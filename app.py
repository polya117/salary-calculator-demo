from datetime import datetime, timedelta
from flask import Flask, render_template_string, request

app = Flask(__name__)

RATES = {
    "Кассир": 275,
    "Универсал": 285,
    "Менеджер": 330,
}

NIGHT_MULTIPLIER = 1.25


def parse_shift(shift_str):
    clean = shift_str.strip().replace("–", "-").replace("—", "-")
    parts = clean.split("-")
    if len(parts) != 2:
        raise ValueError("Неверный формат")

    def to_time(t_str):
        t_str = t_str.strip().replace(".", ":")
        if ":" not in t_str:
            t_str = f"{int(t_str):02d}:00"
        else:
            h, m = t_str.split(":")
            t_str = f"{int(h):02d}:{int(m):02d}"
        return datetime.strptime(t_str, "%H:%M")

    start = to_time(parts[0])
    end = to_time(parts[1])

    if end <= start:
        end += timedelta(days=1)

    day_mins = night_mins = 0
    curr = start
    while curr < end:
        if curr.hour >= 22 or curr.hour < 6:
            night_mins += 1
        else:
            day_mins += 1
        curr += timedelta(minutes=1)

    return round(day_mins / 60, 2), round(night_mins / 60, 2)


def calc_part(role, shift):
    if not shift or not shift.strip():
        return None
    day_h, night_h = parse_shift(shift)
    rate = RATES[role]
    pay = round((day_h * rate) + (night_h * rate * NIGHT_MULTIPLIER), 2)
    return {
        "role": role,
        "shift": shift.strip(),
        "day_h": day_h,
        "night_h": night_h,
        "pay": pay,
    }


def calculate_period(r1_list, s1_list, r2_list, s2_list):
    rows = []
    total_money = total_day = total_night = 0.0
    error = None

    for idx, (r1, s1, r2, s2) in enumerate(zip(r1_list, s1_list, r2_list, s2_list), 1):
        if not s1.strip() and not s2.strip():
            continue
        try:
            p1 = calc_part(r1, s1)
            p2 = calc_part(r2, s2)
            row_pay = (p1["pay"] if p1 else 0) + (p2["pay"] if p2 else 0)
            row_day = (p1["day_h"] if p1 else 0) + (p2["day_h"] if p2 else 0)
            row_night = (p1["night_h"] if p1 else 0) + (p2["night_h"] if p2 else 0)

            total_money += row_pay
            total_day += row_day
            total_night += row_night

            desc = []
            if p1:
                desc.append(f"{p1['role']} ({p1['shift']})")
            if p2:
                desc.append(f"{p2['role']} ({p2['shift']})")

            rows.append({
                "num": idx,
                "desc": " + ".join(desc),
                "day_h": round(row_day, 2),
                "night_h": round(row_night, 2),
                "pay": round(row_pay, 2),
            })
        except Exception:
            error = f"Ошибка в смене №{idx}. Пишите часы в формате 14-00 или 09:30-18:00."
            break

    return {
        "rows": rows,
        "total_money": round(total_money, 2),
        "total_day_h": round(total_day, 2),
        "total_night_h": round(total_night, 2),
        "error": error,
    }


HTML = """<!doctype html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Калькулятор зарплаты</title>
    <style>:root { --bg: #ffdbe6; --card: #ffffff; --row-bg: #fff5f8; --input-bg: #ffffff; --primary: #db2777; --primary-hover: #be185d; --text: #3b1d2a; --title: #831843; --muted: #834c65; --border: #fbcfe8; --input-border: #f9a8d4; --sum-bg: #fdf2f8; --sum-text: #831843; --grand: linear-gradient(135deg, #be185d, #db2777); } body.dark { --bg: #121316; --card: #1e2025; --row-bg: #16181d; --input-bg: #262930; --primary: #6366f1; --primary-hover: #4f46e5; --text: #f8fafc; --title: #ffffff; --muted: #94a3b8; --border: #2e323b; --input-border: #374151; --sum-bg: rgba(16, 185, 129, 0.12); --sum-text: #ecfdf5; --grand: linear-gradient(135deg, #1e1b4b, #312e81); } body { font-family: 'Segoe UI', system-ui, sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 20px; transition: background 0.25s, color 0.25s; } .container { max-width: 960px; margin: 0 auto; } .top-bar { display: flex; flex-direction: column; align-items: center; gap: 10px; margin-bottom: 16px; } .theme-toggle { background: var(--card); color: var(--text); border: 1px solid var(--border); border-radius: 20px; padding: 8px 14px; cursor: pointer; font-size: 13px; font-weight: 600; box-shadow: 0 2px 8px rgba(0,0,0,0.08); } h1 { text-align: center; font-size: 28px; margin-bottom: 8px; color: var(--title);  } .subtitle { text-align: center; color: var(--muted); font-size: 14px; margin-bottom: 24px; } .card { background: var(--card); border-radius: 18px; padding: 22px; margin-bottom: 22px; box-shadow: 0 8px 24px rgba(0,0,0,0.08); border: 1px solid var(--border); } .card-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; border-bottom: 1px solid var(--border); padding-bottom: 12px; } .card-header h2 { margin: 0; font-size: 19px; color: var(--primary); } .shift-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; background: var(--row-bg); padding: 10px; border-radius: 12px; margin-bottom: 10px; border: 1px solid var(--border); } .part-group { display: flex; gap: 6px; flex: 1; min-width: 100%; align-items: center; } .divider { font-weight: bold; color: var(--primary); padding: 0 4px; } select, input[type="text"] { padding: 9px 10px; border: 1px solid var(--input-border); border-radius: 8px; font-size: 14px; background: var(--input-bg); color: var(--text); } select:focus, input[type="text"]:focus { outline: none; border-color: var(--primary); } select { flex: 1.3; } input[type="text"] { flex: 1; min-width: 90px; } .btn-del { background: rgba(239, 68, 68, 0.15); color: #ef4444; border: none; border-radius: 8px; padding: 9px 12px; cursor: pointer; font-weight: bold; } .actions { display: flex; gap: 10px; margin-top: 8px; } .btn-add { background: var(--sum-bg); color: var(--primary); border: 1px dashed var(--primary); border-radius: 10px; padding: 10px 16px; cursor: pointer; font-weight: 600; font-size: 14px; } .btn-clear { background: transparent; color: var(--muted); border: 1px solid var(--border); border-radius: 10px; padding: 8px 14px; cursor: pointer; font-size: 13px; } .btn-calc { width: 100%; background: var(--primary); color: white; border: none; border-radius: 14px; padding: 16px; font-size: 17px; font-weight: 600; cursor: pointer; } .btn-calc:hover { background: var(--primary-hover); } .summary { margin-top: 16px; background: var(--sum-bg); border: 1px solid var(--border); border-radius: 12px; padding: 14px; color: var(--sum-text); } .error { margin-top: 12px; background: rgba(239, 68, 68, 0.15); color: #ef4444; padding: 12px; border-radius: 10px; border-left: 4px solid #ef4444; } table { width: 100%; border-collapse: collapse; font-size: 14px; margin-bottom: 10px; } th, td { text-align: left; padding: 7px 8px; border-bottom: 1px solid var(--border); } .grand { background: var(--grand); color: white; padding: 22px; border-radius: 18px; text-align: center; margin-top: 22px; } .grand h2 { margin: 0 0 6px 0; color: #ffffff; font-size: 26px; }</style>
</head>
<body>
<div class="container">
    <div class="top-bar"><h1>Калькулятор зарплаты</h1><button type="button" class="theme-toggle" id="themeBtn" onclick="toggleTheme()">🌙 Тёмная тема</button></div>
    <div class="subtitle">В каждой смене можно указать 1 или 2 должности рядом (например: 10-16 и 16-00). Данные сохраняются автоматически.</div>

    <form method="post" id="salaryForm"><div class="card"><div class="card-header"><h2>Мои смены</h2><button type="button" class="btn-clear" onclick="clearPeriod('p1')">Очистить</button></div><div id="rows-p1"></div><div class="actions"><button type="button" class="btn-add" onclick="addRow('p1')">+ Добавить смену</button></div>{% if res1 %}{% if res1.error %}<div class="error">{{ res1.error }}</div>{% elif res1.rows %}<div class="summary"><table><tr><th>#</th><th>Смена и должности</th><th>День</th><th>Ночь</th><th>Сумма</th></tr>{% for row in res1.rows %}<tr><td>{{ row.num }}</td><td>{{ row.desc }}</td><td>{{ row.day_h }} ч</td><td>{{ row.night_h }} ч</td><td><b>{{ row.pay }} ₽</b></td></tr>{% endfor %}</table><b>Итого: {{ res1.total_money }} ₽</b> (День: {{ res1.total_day_h }} ч, Ночь: {{ res1.total_night_h }} ч)</div>{% endif %}{% endif %}</div><button type="submit" class="btn-calc" onclick="saveData()">Посчитать зарплату</button></form>

    {% if grand_total is not none %}
    <div class="grand">
        <h2>Общий итог за месяц: {{ grand_total }} ₽</h2>
        <div>Всего отработано: {{ grand_day }} дневных ч. и {{ grand_night }} ночных ч.</div>
    </div>
    {% endif %}
</div>

<script>
const ROLES = [
    {name: 'Кассир', label: 'Кассир (275 ₽/ч)'},
    {name: 'Универсал', label: 'Универсал (285 ₽/ч)'},
    {name: 'Менеджер', label: 'Менеджер (330 ₽/ч)'}
];

function makeSelect(name, val) {
    return '<select name="' + name + '" onchange="saveData()">' +
        ROLES.map(r => '<option value="' + r.name + '"' + (r.name === val ? ' selected' : '') + '>' + r.label + '</option>').join('') +
        '</select>';
}

function addRow(p, d) {
    d = d || {r1: 'Кассир', s1: '', r2: 'Менеджер', s2: ''};
    const box = document.getElementById('rows-' + p);
    const div = document.createElement('div');
    div.className = 'shift-row';
    div.innerHTML =
        '<div class="part-group">' +
            makeSelect(p + '_r1[]', d.r1) +
            '<input type="text" name="' + p + '_s1[]" value="' + (d.s1 || '') + '" placeholder="Часы 1 (10-16)" oninput="saveData()">' +
        '</div>' +
        '<span class="divider">+</span>' +
        '<div class="part-group">' +
            makeSelect(p + '_r2[]', d.r2) +
            '<input type="text" name="' + p + '_s2[]" value="' + (d.s2 || '') + '" placeholder="Часы 2 (16-00)" oninput="saveData()">' +
        '</div>' +
        '<button type="button" class="btn-del" onclick="removeRow(this)">✕</button>';
    box.appendChild(div);
    saveData();
}

function removeRow(btn) {
    const box = btn.parentElement.parentElement;
    if (box.children.length > 1) {
        btn.parentElement.remove();
    } else {
        btn.parentElement.querySelectorAll('input').forEach(i => i.value = '');
    }
    saveData();
}

function saveData() {
    const st = {p1: [], p2: []};
    ['p1'].forEach(p => {
        document.querySelectorAll('#rows-' + p + ' .shift-row').forEach(row => {
            const s = row.querySelectorAll('select');
            const i = row.querySelectorAll('input');
            st[p].push({
                r1: s.item(0).value,
                s1: i.item(0).value,
                r2: s.item(1).value,
                s2: i.item(1).value
            });
        });
    });
    localStorage.setItem('salary_calc_v2', JSON.stringify(st));
}

function loadData() {
    const raw = localStorage.getItem('salary_calc_v2');
    if (raw) {
        try {
            const st = JSON.parse(raw);
            ['p1'].forEach(p => {
                if (st[p] && st[p].length) {
                    st[p].forEach(x => addRow(p, x));
                } else {
                    addRow(p);
                }
            });
            return;
        } catch(e) {}
    }
    addRow('p1');
    
}

function clearPeriod(p) {
    document.getElementById('rows-' + p).innerHTML = '';
    addRow(p);
    saveData();
}

function toggleTheme() { const isDark = document.body.classList.toggle('dark'); localStorage.setItem('calc_theme', isDark ? 'dark' : 'light'); document.getElementById('themeBtn').innerText = isDark ? '🌸 Светлая тема' : '🌙 Тёмная тема'; } if (localStorage.getItem('calc_theme') === 'dark') { document.body.classList.add('dark'); document.getElementById('themeBtn').innerText = '🌸 Светлая тема'; }
window.onload = loadData;
</script>
</body>
</html>"""


@app.route("/", methods=["GET", "POST"])
def index():
    res1 = res2 = grand_total = None
    grand_day = grand_night = 0
    if request.method == "POST":
        res1 = calculate_period(
            request.form.getlist("p1_r1[]"),
            request.form.getlist("p1_s1[]"),
            request.form.getlist("p1_r2[]"),
            request.form.getlist("p1_s2[]"),
        )
        res2 = calculate_period(
            request.form.getlist("p2_r1[]"),
            request.form.getlist("p2_s1[]"),
            request.form.getlist("p2_r2[]"),
            request.form.getlist("p2_s2[]"),
        )
        if not res1["error"] and not res2["error"]:
            grand_total = round(res1["total_money"] + res2["total_money"], 2)
            grand_day = round(res1["total_day_h"] + res2["total_day_h"], 2)
            grand_night = round(res1["total_night_h"] + res2["total_night_h"], 2)
    return render_template_string(
        HTML,
        res1=res1,
        res2=res2,
        grand_total=grand_total,
        grand_day=grand_day,
        grand_night=grand_night,
    )


if __name__ == "__main__":
    app.run(debug=True)
