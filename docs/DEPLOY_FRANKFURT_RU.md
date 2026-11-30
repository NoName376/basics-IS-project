# Деплой во Франкфурт

Цель: приложение работает рядом с базой (Supabase, регион Frankfurt), поэтому
запросы к базе идут 1–3 мс вместо 250 мс до Токио. Пользователь открывает сайт
по постоянному адресу, ноутбук можно выключать.

---

## Вариант A — VPS во Франкфурте (рекомендую)

Что нужно: карта для оплаты, 20–40 минут. Ничего устанавливать на ноутбук не нужно —
`ssh` и `scp` уже есть в Windows.

**Сервер:** Hetzner Cloud, тип CX22 (2 vCPU, 4 ГБ), локация **Nuremberg** или
**Falkenstein** (Германия), образ Ubuntu 24.04. Около €4 в месяц.

### 1. Зайти на сервер

```powershell
ssh root@IP_СЕРВЕРА
```

### 2. Подготовить систему

```bash
apt update && apt install -y python3.12 python3.12-venv nginx
useradd -m -s /bin/bash fbt
mkdir -p /opt/fbt
chown fbt:fbt /opt/fbt
```

### 3. Скопировать проект с ноутбука

В новом окне PowerShell **на ноутбуке**:

```powershell
scp -r "D:\FamilyBudgetTracker\Family_Budget_Tracker_Arman\*" root@IP_СЕРВЕРА:/opt/fbt/
```

Не копируй `data\`, `.venv`, `postgres_url.txt` — на сервере база задаётся
переменной окружения, а не файлом.

### 4. Виртуальное окружение и зависимости

На сервере:

```bash
cd /opt/fbt
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
chown -R fbt:fbt /opt/fbt
```

### 5. Секрет с базой

```bash
cat > /opt/fbt/.env <<'EOF'
DATABASE_URL=postgresql://postgres.REF:ПАРОЛЬ@aws-0-eu-central-1.pooler.supabase.com:5432/postgres
FBT_CURRENCY=KZT
EOF
chmod 600 /opt/fbt/.env
chown fbt:fbt /opt/fbt/.env
```

### 6. Служба systemd

```bash
cp /opt/fbt/deploy/family-budget.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now family-budget
systemctl status family-budget --no-pager
```

Проверка: `curl -s http://127.0.0.1:8501/_stcore/health` → `ok`.

### 7. nginx и HTTPS

```bash
cp /opt/fbt/deploy/nginx.conf /etc/nginx/sites-available/family-budget
# замени budget.example.kz на свой домен
nano /etc/nginx/sites-available/family-budget
ln -s /etc/nginx/sites-available/family-budget /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
```

Домен: A-запись `budget.твойдомен.kz` → IP сервера. Затем сертификат:

```bash
apt install -y certbot python3-certbot-nginx
certbot --nginx -d budget.твойдомен.kz
```

Готово: `https://budget.твойдомен.kz`.

### Обновление версии

```powershell
scp -r "D:\FamilyBudgetTracker\Family_Budget_Tracker_Arman\*" root@IP:/opt/fbt/
```

```bash
chown -R fbt:fbt /opt/fbt && systemctl restart family-budget
```

---

## Вариант B — Fly.io (быстрее, нужна карта)

```powershell
# установить flyctl
iwr https://fly.io/install.ps1 -useb | iex
fly auth signup
cd D:\FamilyBudgetTracker\Family_Budget_Tracker_Arman
fly launch --region fra --no-deploy
fly secrets set DATABASE_URL="postgresql://..."
fly deploy
```

`Dockerfile` уже в проекте. Адрес вида `https://family-budget.fly.dev`.
Минус: бесплатный лимит ограничен, при простое машина засыпает.

---

## Вариант C — Render (нужен GitHub)

1. Поставить Git, создать репозиторий, запушить проект.
2. render.com → **New → Web Service** → выбрать репозиторий.
3. Runtime: **Docker**, Region: **Frankfurt**.
4. Environment → `DATABASE_URL` = строка подключения.
5. Deploy.

Бесплатный тариф засыпает после 15 минут простоя — первый запрос будет долгим.

---

## Проверка после деплоя

| Что | Как |
|---|---|
| Приложение живо | `curl https://домен/_stcore/health` → `ok` |
| База подключена | в сайдбаре «База данных: PostgreSQL» |
| Данные на месте | вход `alibek@mail.com`, история показывает его операции |
| Скорость | дашборд открывается за 0.3–0.6 с вместо 1.7 с |

---

## Что важно не забыть

- **Пароль базы** — только в `.env` с правами 600, не в git и не в `postgres_url.txt`.
- **Чеки** — файлы лежат в `/opt/fbt/data/receipts`; при пересоздании сервера они пропадут, если не сделать бэкап папки.
- **Бэкап базы** — `pg_dump` по расписанию (cron), иначе Supabase остаётся единственной копией.
- **Порт 8501** наружу не открывать: снаружи только nginx на 80/443.
