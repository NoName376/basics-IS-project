"""Three-language interface: English, Russian, Kazakh.

The application keeps one dictionary per key. A screen asks for `t("nav.history")`
and gets the string in the language chosen in the sidebar; a missing translation
falls back to English, so adding a language never breaks a screen.
"""

from __future__ import annotations

import re
from typing import Any

LANGUAGES: dict[str, str] = {
    "en": "English",
    "ru": "Русский",
    "kk": "Қазақша",
}
DEFAULT_LANGUAGE = "en"
_PLACEHOLDER = re.compile(r"\{(\w+)\}")

TRANSLATIONS: dict[str, dict[str, str]] = {
    # ---- navigation and shell
    "nav.dashboard": {"en": "Dashboard", "ru": "Дашборд", "kk": "Басты бет"},
    "nav.add": {"en": "Add transaction", "ru": "Добавить операцию", "kk": "Жазба қосу"},
    "nav.history": {"en": "History", "ru": "История", "kk": "Жазбалар тарихы"},
    "nav.categories": {"en": "Categories & budgets", "ru": "Категории и лимиты", "kk": "Санаттар мен шектеулер"},
    "nav.members": {"en": "Family members", "ru": "Участники семьи", "kk": "Отбасы мүшелері"},
    "shell.admin": {"en": "Family admin", "ru": "Администратор семьи", "kk": "Отбасы әкімшісі"},
    "shell.member": {"en": "Family member", "ru": "Участник семьи", "kk": "Отбасы мүшесі"},
    "shell.backend": {"en": "Backend", "ru": "База данных", "kk": "Дерекқор"},
    "shell.stored": {"en": "Transactions stored", "ru": "Операций в базе", "kk": "Дерекқордағы операциялар"},
    "shell.signout": {"en": "Sign out", "ru": "Выйти", "kk": "Шығу"},
    "shell.language": {"en": "Language", "ru": "Язык", "kk": "Тіл"},

    # ---- auth
    "auth.tagline": {
        "en": "One shared record of the family money: every income and expense is stored in a single database, and every member sees the same balance immediately.",
        "ru": "Один общий учёт семейных денег: каждый доход и расход хранится в одной базе, и все члены семьи сразу видят одинаковый баланс.",
        "kk": "Отбасы ақшасының бір ортақ есебі: әр кіріс пен шығыс бір дерекқорда сақталады және барлық мүше бірдей балансты бірден көреді.",
    },
    "auth.tables": {"en": "Tables", "ru": "Таблицы", "kk": "Кестелер"},
    "auth.roles": {"en": "Roles", "ru": "Роли", "kk": "Рөлдер"},
    "auth.members": {"en": "Members", "ru": "Участники", "kk": "Мүшелер"},
    "auth.note": {
        "en": "Registration creates a private family workspace. Other members join with a six-character invite code, so no stranger can read your financial history.",
        "ru": "Регистрация создаёт закрытое пространство семьи. Остальные подключаются по шестизначному коду приглашения — посторонний не увидит вашу финансовую историю.",
        "kk": "Тіркелу жабық отбасы кеңістігін жасайды. Қалғандары алты таңбалы шақыру кодымен қосылады — бөгде адам қаржы тарихыңызды көрмейді.",
    },
    "auth.signin": {"en": "Sign in", "ru": "Войти", "kk": "Кіру"},
    "auth.signup": {"en": "Create account", "ru": "Создать аккаунт", "kk": "Тіркелу"},
    "auth.welcome": {"en": "Welcome", "ru": "Добро пожаловать", "kk": "Қош келдіңіз"},
    "auth.email": {"en": "E-mail", "ru": "Электронная почта", "kk": "Электрондық пошта"},
    "auth.password": {"en": "Password", "ru": "Пароль", "kk": "Құпия сөз"},
    "auth.password_help": {
        "en": "At least 8 characters, one letter and one digit.",
        "ru": "Минимум 8 символов, хотя бы одна буква и одна цифра.",
        "kk": "Кемінде 8 таңба, кемінде бір әріп және бір сан.",
    },
    "auth.new_family": {"en": "Create a new family", "ru": "Создать новую семью", "kk": "Жаңа отбасы құру"},
    "auth.join_family": {"en": "Join with an invite code", "ru": "Присоединиться по коду", "kk": "Код арқылы қосылу"},
    "auth.family_name": {"en": "Family name", "ru": "Название семьи", "kk": "Отбасы атауы"},
    "auth.full_name": {"en": "Your name", "ru": "Ваше имя", "kk": "Сіздің атыңыз"},
    "auth.invite_code": {"en": "Invite code", "ru": "Код приглашения", "kk": "Шақыру коды"},
    "auth.locked": {
        "en": "Too many failed attempts. Try again in",
        "ru": "Слишком много неудачных попыток. Повторите через",
        "kk": "Сәтсіз әрекеттер тым көп. Қайталаңыз:",
    },
    "auth.locked_long": {
        "en": "Too many failed attempts. Sign-in is locked for one minute.",
        "ru": "Слишком много неудачных попыток. Вход заблокирован на одну минуту.",
        "kk": "Сәтсіз әрекеттер тым көп. Кіру бір минутқа бұғатталды.",
    },

    # ---- page headers
    "page.add": {"en": "Add transaction", "ru": "Добавить операцию", "kk": "Жазба қосу"},
    "page.add_hint": {
        "en": "Record a purchase or an income. The rule check runs before anything is written to the database.",
        "ru": "Запишите покупку или доход. Проверки выполняются до записи в базу.",
        "kk": "Сатып алуды немесе кірісті жазыңыз. Тексерулер дерекқорға жазуға дейін орындалады.",
    },
    "page.history": {"en": "Transaction history", "ru": "История операций", "kk": "Жазбалар тарихы"},
    "page.history_hint": {
        "en": "Filter the shared record, check a single row and export it for a family meeting.",
        "ru": "Фильтруйте общую историю, проверяйте отдельные записи и выгружайте их для семейного совета.",
        "kk": "Ортақ тарихты сүзіңіз, жеке жазбаларды тексеріңіз және отбасы кеңесіне шығарыңыз.",
    },
    "page.categories": {"en": "Categories & budgets", "ru": "Категории и лимиты", "kk": "Санаттар мен шектеулер"},
    "page.categories_hint": {
        "en": "Expense categories carry a monthly limit. Only the family admin can change the structure.",
        "ru": "У расходных категорий есть месячный лимит. Менять структуру может только администратор семьи.",
        "kk": "Шығыс санаттарында айлық шектеу бар. Құрылымды тек отбасы әкімшісі өзгерте алады.",
    },
    "page.members": {"en": "Family members", "ru": "Участники семьи", "kk": "Отбасы мүшелері"},

    # ---- dashboard
    "dash.title": {"en": "Dashboard", "ru": "Дашборд", "kk": "Басты бет"},
    "dash.subtitle": {"en": "Shared view for the whole family", "ru": "Общий обзор для всей семьи", "kk": "Бүкіл отбасы үшін ортақ шолу"},
    "dash.month": {"en": "Month", "ru": "Месяц", "kk": "Ай"},
    "dash.income": {"en": "Income", "ru": "Доходы", "kk": "Кірістер"},
    "dash.expenses": {"en": "Expenses", "ru": "Расходы", "kk": "Шығыстар"},
    "dash.balance": {"en": "Month balance", "ru": "Баланс за месяц", "kk": "Айлық баланс"},
    "dash.savings": {"en": "Savings rate", "ru": "Норма сбережений", "kk": "Жинақтау деңгейі"},
    "dash.vs_prev": {"en": "vs previous month", "ru": "к прошлому месяцу", "kk": "өткен аймен салыстырғанда"},
    "dash.all_time": {"en": "All-time balance", "ru": "Баланс за всё время", "kk": "Жалпы баланс"},
    "dash.tx_count": {"en": "transactions this month", "ru": "операций за месяц", "kk": "айдағы операциялар"},
    "dash.budgets": {"en": "Category budgets", "ru": "Лимиты по категориям", "kk": "Санат шектеулері"},
    "dash.budgets_hint": {
        "en": "Spending against the monthly limit set by the admin.",
        "ru": "Расход против месячного лимита, который задал администратор.",
        "kk": "Әкімші белгілеген айлық шектеуге сәйкес шығыс.",
    },
    "dash.trend": {"en": "Income and expenses", "ru": "Доходы и расходы", "kk": "Кірістер мен шығыстар"},
    "dash.trend_hint": {"en": "Last six months. Hover a column to see exact values.", "ru": "Последние шесть месяцев. Наведите на столбец, чтобы увидеть точные суммы.", "kk": "Соңғы алты ай. Нақты соманы көру үшін бағанды нұсқаңыз."},
    "dash.recent": {"en": "Recent activity", "ru": "Последние операции", "kk": "Соңғы операциялар"},
    "dash.empty": {"en": "No transactions yet. Add the first expense to start the history.", "ru": "Операций пока нет. Добавьте первый расход, чтобы начать историю.", "kk": "Әзірге операция жоқ. Тарихты бастау үшін алғашқы шығысты қосыңыз."},
    "dash.report": {"en": "Download monthly report (CSV)", "ru": "Скачать отчёт за месяц (CSV)", "kk": "Айлық есепті жүктеу (CSV)"},
    "dash.insights": {"en": "What the numbers say", "ru": "О чём говорят цифры", "kk": "Талдау"},
    "dash.insights_hint": {
        "en": "Generated from the database, not typed by hand.",
        "ru": "Сгенерировано из базы данных, а не написано вручную.",
        "kk": "Дерекқор негізінде автоматты түрде жасалды",
    },

    # ---- insights
    "insight.mom_up": {
        "en": "Spending is {percent}% higher than in {prev}: {diff} more.",
        "ru": "Расходы на {percent}% выше, чем в {prev}: на {diff} больше.",
        "kk": "Шығыстар {prev} айымен салыстырғанда {percent}% жоғары: {diff} артық.",
    },
    "insight.mom_down": {
        "en": "Spending is {percent}% lower than in {prev}: {diff} saved.",
        "ru": "Расходы на {percent}% ниже, чем в {prev}: сэкономлено {diff}.",
        "kk": "Шығыстар {prev} айымен салыстырғанда {percent}% төмен: {diff} үнемделді.",
    },
    "insight.top_category": {
        "en": "Most of the money went to {category}: {amount}, {share}% of all expenses.",
        "ru": "Больше всего ушло на «{category}»: {amount}, это {share}% всех расходов.",
        "kk": "Ақшаның көбі «{category}» санатына кетті: {amount}, бұл барлық шығыстың {share}%.",
    },
    "insight.unusual": {
        "en": "Unusually large expense: {amount} for {category} — about {times}× the usual amount.",
        "ru": "Необычно крупный расход: {amount} на «{category}» — примерно в {times} раза больше обычного.",
        "kk": "Әдеттен тыс үлкен шығыс: «{category}» үшін {amount} — әдеттегіден шамамен {times} есе көп.",
    },
    "insight.forecast_over": {
        "en": "At this pace the month will end at about {forecast} — over the {limits} of limits.",
        "ru": "При таком темпе месяц закончится на {forecast} — это больше суммы лимитов {limits}.",
        "kk": "Осы қарқынмен ай {forecast} шамасында аяқталады — бұл {limits} шектеу сомасынан көп.",
    },
    "insight.forecast_ok": {
        "en": "At this pace the month will end at about {forecast}, within the {limits} of limits.",
        "ru": "При таком темпе месяц закончится на {forecast} — в пределах суммы лимитов {limits}.",
        "kk": "Осы қарқынмен ай {forecast} шамасында аяқталады — {limits} шектеу сомасының шегінде.",
    },
    "insight.savings_good": {
        "en": "You kept {rate}% of the income this month — better than the 20% target.",
        "ru": "В этом месяце вы сохранили {rate}% дохода — лучше цели в 20%.",
        "kk": "Бұл айда кірістің {rate}% жинадыңыз — 20% мақсатынан жақсы.",
    },
    "insight.savings_low": {
        "en": "Only {rate}% of the income stayed this month; the target is 20%.",
        "ru": "В этом месяце осталось лишь {rate}% дохода; цель — 20%.",
        "kk": "Бұл айда кірістің тек {rate}% қалды; мақсат — 20%.",
    },
    "insight.no_data": {
        "en": "Not enough data for this month yet — add a few expenses.",
        "ru": "За этот месяц данных пока мало — добавьте несколько расходов.",
        "kk": "Бұл айға әлі дерек аз — бірнеше шығыс қосыңыз.",
    },
}


# ---- transaction form, history, categories, members (second pass)
TRANSLATIONS.update({
    "add.type": {"en": "Type", "ru": "Тип", "kk": "Түрі"},
    "add.expense": {"en": "Expense", "ru": "Расход", "kk": "Шығыс"},
    "add.income": {"en": "Income", "ru": "Доход", "kk": "Кіріс"},
    "add.amount": {"en": "Amount, KZT", "ru": "Сумма, KZT", "kk": "Сома, KZT"},
    "add.category": {"en": "Category", "ru": "Категория", "kk": "Санат"},
    "add.no_categories": {"en": "No categories", "ru": "Нет категорий", "kk": "Санат жоқ"},
    "add.date": {"en": "Date", "ru": "Дата", "kk": "Күні"},
    "add.note": {"en": "Note (optional)", "ru": "Заметка (необязательно)", "kk": "Ескертпе (міндетті емес)"},
    "add.note_ph": {"en": "Magnum, weekly groceries", "ru": "Magnum, продукты на неделю", "kk": "Magnum, апталық азық-түлік"},
    "add.receipt": {
        "en": "Receipt file (optional: JPEG, PNG or PDF, up to 10 MB)",
        "ru": "Файл чека (необязательно: JPEG, PNG или PDF, до 10 МБ)",
        "kk": "Түбіртек файлы (міндетті емес: JPEG, PNG немесе PDF, 10 МБ дейін)",
    },
    "add.save": {"en": "Save transaction", "ru": "Сохранить операцию", "kk": "Операцияны сақтау"},
    "add.rules_title": {"en": "Rules applied on save", "ru": "Правила при сохранении", "kk": "Сақтау кезіндегі ережелер"},
    "add.rules_hint": {
        "en": "These checks come from the requirements document.",
        "ru": "Эти проверки взяты из документа требований.",
        "kk": "Бұл тексерулер талаптар құжатынан алынған.",
    },
    "add.rule1": {"en": "Amount must be greater than zero and have at most two decimals.", "ru": "Сумма больше нуля, не более двух знаков после запятой.", "kk": "Сома нөлден үлкен, үтірден кейін екі таңбадан көп емес."},
    "add.rule2": {"en": "The date cannot be in the future and cannot be older than ten years.", "ru": "Дата не в будущем и не старше десяти лет.", "kk": "Күні болашақта емес және он жылдан ескі емес."},
    "add.rule3": {"en": "The category must belong to your family and match the transaction type.", "ru": "Категория должна быть из вашей семьи и совпадать с типом операции.", "kk": "Санат сіздің отбасыңыздан болуы және операция түріне сәйкес келуі керек."},
    "add.rule4": {"en": "The member is taken from the signed-in session, not typed by hand.", "ru": "Участник берётся из сессии, а не вводится вручную.", "kk": "Мүше сессиядан алынады, қолмен енгізілмейді."},
    "add.rule5": {"en": "Money is stored as integer cents, so no rounding error reaches the balance.", "ru": "Деньги хранятся целыми копейками, поэтому округление не искажает баланс.", "kk": "Ақша бүтін тиынмен сақталады, сондықтан дөңгелектеу балансты бұрмаламайды."},
    "add.this_month": {"en": "This month", "ru": "Этот месяц", "kk": "Осы ай"},
    "add.spent_so_far": {"en": "Expenses so far", "ru": "Расходы на данный момент", "kk": "Қазіргі шығыстар"},
    "add.balance": {"en": "Balance", "ru": "Баланс", "kk": "Баланс"},
    "add.saved": {"en": "Saved {kind} of {amount} in {category}{receipt}.", "ru": "Сохранено: {kind} {amount} в категории «{category}»{receipt}.", "kk": "Сақталды: {kind} {amount}, «{category}» санатында{receipt}."},
    "add.with_receipt": {"en": " with a receipt", "ru": " с чеком", "kk": " түбіртекпен"},
    "add.receipt_failed": {
        "en": "The transaction itself was saved; only the receipt was not attached.",
        "ru": "Сама операция сохранена, не прикрепился только чек.",
        "kk": "Операцияның өзі сақталды, тек түбіртек тіркелмеді.",
    },

    "hist.period": {"en": "Period", "ru": "Период", "kk": "Кезең"},
    "hist.this_month": {"en": "This month", "ru": "Этот месяц", "kk": "Осы ай"},
    "hist.last3": {"en": "Last 3 months", "ru": "Последние 3 месяца", "kk": "Соңғы 3 ай"},
    "hist.this_year": {"en": "This year", "ru": "Этот год", "kk": "Осы жыл"},
    "hist.all_time": {"en": "All time", "ru": "Всё время", "kk": "Барлық уақыт"},
    "hist.type": {"en": "Type", "ru": "Тип", "kk": "Түрі"},
    "hist.all": {"en": "All", "ru": "Все", "kk": "Барлығы"},
    "hist.expenses": {"en": "Expenses", "ru": "Расходы", "kk": "Шығыстар"},
    "hist.income": {"en": "Income", "ru": "Доходы", "kk": "Кірістер"},
    "hist.category": {"en": "Category", "ru": "Категория", "kk": "Санат"},
    "hist.search": {"en": "Search", "ru": "Поиск", "kk": "Іздеу"},
    "hist.search_ph": {"en": "Note or category", "ru": "Заметка или категория", "kk": "Ескертпе немесе санат"},
    "hist.rows": {"en": "Rows found", "ru": "Найдено записей", "kk": "Табылған жазбалар"},
    "hist.income_sel": {"en": "Income in selection", "ru": "Доходы в выборке", "kk": "Таңдаудағы кірістер"},
    "hist.expense_sel": {"en": "Expenses in selection", "ru": "Расходы в выборке", "kk": "Таңдаудағы шығыстар"},
    "hist.empty": {"en": "Nothing matches these filters.", "ru": "По этим фильтрам ничего не найдено.", "kk": "Бұл сүзгілерге ештеңе сәйкес келмейді."},
    "hist.col_id": {"en": "ID", "ru": "ID", "kk": "ID"},
    "hist.col_date": {"en": "Date", "ru": "Дата", "kk": "Күні"},
    "hist.col_type": {"en": "Type", "ru": "Тип", "kk": "Түрі"},
    "hist.col_category": {"en": "Category", "ru": "Категория", "kk": "Санат"},
    "hist.col_member": {"en": "Member", "ru": "Участник", "kk": "Мүше"},
    "hist.col_amount": {"en": "Amount", "ru": "Сумма", "kk": "Сома"},
    "hist.col_receipt": {"en": "Receipt", "ru": "Чек", "kk": "Түбіртек"},
    "hist.col_note": {"en": "Note", "ru": "Заметка", "kk": "Ескертпе"},
    "hist.view_receipt": {"en": "View a receipt", "ru": "Посмотреть чек", "kk": "Түбіртекті көру"},
    "hist.transaction": {"en": "Transaction", "ru": "Операция", "kk": "Операция"},
    "hist.file_missing": {"en": "The file is missing on disk.", "ru": "Файл не найден на диске.", "kk": "Файл дискіде табылмады."},
    "hist.open_pdf": {"en": "Open the PDF receipt", "ru": "Открыть PDF-чек", "kk": "PDF түбіртекті ашу"},
    "hist.download_csv": {"en": "Download CSV", "ru": "Скачать CSV", "kk": "CSV жүктеу"},
    "hist.delete": {"en": "Delete a transaction", "ru": "Удалить операцию", "kk": "Жазбаны жою"},
    "hist.row": {"en": "Row", "ru": "Запись", "kk": "Жазба"},
    "hist.delete_selected": {"en": "Delete selected", "ru": "Удалить выбранное", "kk": "Таңдалғанды жою"},
    "hist.deleted": {"en": "Transaction deleted.", "ru": "Операция удалена.", "kk": "Операция жойылды."},

    "cat.limits": {"en": "Monthly limits", "ru": "Месячные лимиты", "kk": "Айлық шектеулер"},
    "cat.no_expenses": {"en": "No expense categories.", "ru": "Нет расходных категорий.", "kk": "Шығыс санаттары жоқ."},
    "cat.admin_only": {
        "en": "Only the family admin can edit categories, limits and members.",
        "ru": "Только администратор семьи может менять категории, лимиты и участников.",
        "kk": "Санаттарды, шектеулерді және мүшелерді тек отбасы әкімшісі өзгерте алады.",
    },
    "cat.change_limit": {"en": "Change a limit", "ru": "Изменить лимит", "kk": "Шектеуді өзгерту"},
    "cat.create_first": {"en": "Create an expense category first.", "ru": "Сначала создайте расходную категорию.", "kk": "Алдымен шығыс санатын жасаңыз."},
    "cat.category": {"en": "Category", "ru": "Категория", "kk": "Санат"},
    "cat.new_limit": {"en": "New monthly limit, KZT (0 = no limit)", "ru": "Новый лимит на месяц, KZT (0 = без лимита)", "kk": "Жаңа айлық шектеу, KZT (0 = шектеусіз)"},
    "cat.save_limit": {"en": "Save limit", "ru": "Сохранить лимит", "kk": "Шектеуді сақтау"},
    "cat.limit_updated": {"en": "Limit for {category} updated.", "ru": "Лимит для «{category}» обновлён.", "kk": "«{category}» шектеуі жаңартылды."},
    "cat.add": {"en": "Add a category", "ru": "Добавить категорию", "kk": "Санат қосу"},
    "cat.name": {"en": "Name", "ru": "Название", "kk": "Атауы"},
    "cat.name_ph": {"en": "Pets", "ru": "Питомцы", "kk": "Үй жануарлары"},
    "cat.type": {"en": "Type", "ru": "Тип", "kk": "Түрі"},
    "cat.limit_optional": {"en": "Monthly limit, KZT (optional)", "ru": "Лимит на месяц, KZT (необязательно)", "kk": "Айлық шектеу, KZT (міндетті емес)"},
    "cat.add_btn": {"en": "Add category", "ru": "Добавить категорию", "kk": "Санат қосу"},
    "cat.added": {"en": 'Category "{name}" added.', "ru": "Категория «{name}» добавлена.", "kk": "«{name}» санаты қосылды."},
    "cat.archive": {"en": "Archive a category", "ru": "Архивировать категорию", "kk": "Санатты мұрағаттау"},
    "cat.archive_hint": {
        "en": "Categories with existing transactions are hidden, not deleted, so history stays correct.",
        "ru": "Категории с операциями скрываются, а не удаляются — история остаётся корректной.",
        "kk": "Операциялары бар санаттар жойылмайды, жасырылады — тарих дұрыс қалады.",
    },
    "cat.archive_btn": {"en": "Archive", "ru": "Архивировать", "kk": "Мұрағаттау"},
    "cat.archived": {"en": '"{name}" archived.', "ru": "«{name}» в архиве.", "kk": "«{name}» мұрағатта."},

    "mem.col_name": {"en": "Name", "ru": "Имя", "kk": "Аты"},
    "mem.col_email": {"en": "E-mail", "ru": "Почта", "kk": "Пошта"},
    "mem.col_role": {"en": "Role", "ru": "Роль", "kk": "Рөлі"},
    "mem.col_status": {"en": "Status", "ru": "Статус", "kk": "Мәртебесі"},
    "mem.admin": {"en": "Admin", "ru": "Администратор", "kk": "Әкімші"},
    "mem.member": {"en": "Member", "ru": "Участник", "kk": "Мүше"},
    "mem.active": {"en": "Active", "ru": "Активен", "kk": "Белсенді"},
    "mem.deactivated": {"en": "Deactivated", "ru": "Отключён", "kk": "Өшірілген"},
    "mem.caption": {
        "en": "Admin: manages categories, limits, members and may delete any transaction. Member: adds own transactions, sees the shared history, deletes only own rows.",
        "ru": "Администратор: управляет категориями, лимитами и участниками, может удалить любую операцию. Участник: добавляет свои операции, видит общую историю, удаляет только свои записи.",
        "kk": "Әкімші: санаттарды, шектеулерді және мүшелерді басқарады, кез келген операцияны жоя алады. Мүше: өз операцияларын қосады, ортақ тарихты көреді, тек өз жазбаларын жояды.",
    },
    "mem.invite": {"en": "Invite code", "ru": "Код приглашения", "kk": "Шақыру коды"},
    "mem.invite_hint": {"en": "Share it only with your family.", "ru": "Передавайте только своей семье.", "kk": "Тек отбасыңызбен бөлісіңіз."},
    "mem.invite_note": {
        "en": "A new member registers with this code and becomes a regular member.",
        "ru": "Новый участник регистрируется по этому коду и становится обычным участником.",
        "kk": "Жаңа мүше осы кодпен тіркеліп, қарапайым мүше болады.",
    },
    "mem.manage": {"en": "Manage a member", "ru": "Управление участником", "kk": "Мүшені басқару"},
    "mem.member_label": {"en": "Member", "ru": "Участник", "kk": "Мүше"},
    "mem.role": {"en": "Role", "ru": "Роль", "kk": "Рөлі"},
    "mem.save_role": {"en": "Save role", "ru": "Сохранить роль", "kk": "Рөлді сақтау"},
    "mem.deactivate": {"en": "Deactivate", "ru": "Отключить", "kk": "Шығару"},
    "mem.reactivate": {"en": "Reactivate", "ru": "Включить", "kk": "Қосу"},
    "mem.role_updated": {"en": "Role for {name} updated.", "ru": "Роль для {name} обновлена.", "kk": "{name} рөлі жаңартылды."},
    "mem.updated": {"en": "{name} updated.", "ru": "{name}: данные обновлены.", "kk": "{name} жаңартылды."},
})

MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June",
           "July", "August", "September", "October", "November", "December"],
    "ru": ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
           "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"],
    "kk": ["Қаңтар", "Ақпан", "Наурыз", "Сәуір", "Мамыр", "Маусым",
           "Шілде", "Тамыз", "Қыркүйек", "Қазан", "Қараша", "Желтоқсан"],
}


def month_label(year: int, month: int, language: str = DEFAULT_LANGUAGE) -> str:
    names = MONTHS.get(language) or MONTHS[DEFAULT_LANGUAGE]
    return f"{names[month - 1]} {year}"


# ---- audit panel and the refreshed dashboard
TRANSLATIONS.update({
    "nav.audit": {"en": "Audit log", "ru": "Журнал действий", "kk": "Әрекеттер журналы"},
    "audit.title": {"en": "Audit log", "ru": "Журнал действий", "kk": "Әрекеттер журналы"},
    "audit.hint": {
        "en": "Every change in the family: who did it, when, and to which record.",
        "ru": "Все изменения в семье: кто, когда и что именно изменил.",
        "kk": "Отбасындағы барлық өзгерістер: кім, қашан және нені өзгертті.",
    },
    "audit.period": {"en": "Period", "ru": "Период", "kk": "Кезең"},
    "audit.all_time": {"en": "All time", "ru": "Всё время", "kk": "Барлық уақыт"},
    "audit.last_week": {"en": "Last 7 days", "ru": "Последние 7 дней", "kk": "Соңғы 7 күн"},
    "audit.last_month": {"en": "Last 30 days", "ru": "Последние 30 дней", "kk": "Соңғы 30 күн"},
    "audit.action": {"en": "Action", "ru": "Действие", "kk": "Әрекет"},
    "audit.all_actions": {"en": "All actions", "ru": "Все действия", "kk": "Барлық әрекеттер"},
    "audit.member": {"en": "Member", "ru": "Участник", "kk": "Мүше"},
    "audit.all_members": {"en": "All members", "ru": "Все участники", "kk": "Барлық мүшелер"},
    "audit.empty": {"en": "No changes in this period.", "ru": "За этот период изменений нет.", "kk": "Бұл кезеңде өзгерістер жоқ."},
    "audit.col_time": {"en": "When", "ru": "Когда", "kk": "Қашан"},
    "audit.col_member": {"en": "Who", "ru": "Кто", "kk": "Кім"},
    "audit.col_action": {"en": "Action", "ru": "Действие", "kk": "Әрекет"},
    "audit.col_details": {"en": "Details", "ru": "Подробности", "kk": "Толығырақ"},
    "audit.download": {"en": "Download the log (CSV)", "ru": "Скачать журнал (CSV)", "kk": "Журналды жүктеу (CSV)"},
    "audit.admin_only": {
        "en": "Only the family admin can see the audit log.",
        "ru": "Журнал действий видит только администратор семьи.",
        "kk": "Әрекеттер журналын тек отбасы әкімшісі көреді.",
    },
    "act.transaction.create": {"en": "Added a transaction", "ru": "Добавил операцию", "kk": "Операция қосты"},
    "act.transaction.delete": {"en": "Deleted a transaction", "ru": "Удалил операцию", "kk": "Операцияны жойды"},
    "act.category.create": {"en": "Created a category", "ru": "Создал категорию", "kk": "Санат жасады"},
    "act.category.limit": {"en": "Changed a limit", "ru": "Изменил лимит", "kk": "Шектеуді өзгертті"},
    "act.category.archive": {"en": "Archived a category", "ru": "Архивировал категорию", "kk": "Санатты мұрағаттады"},
    "act.category.delete": {"en": "Deleted a category", "ru": "Удалил категорию", "kk": "Санатты жойды"},
    "act.member.role": {"en": "Changed a role", "ru": "Изменил роль", "kk": "Рөлді өзгертті"},
    "act.member.active": {"en": "Changed member access", "ru": "Изменил доступ участника", "kk": "Мүшенің қолжетімділігін өзгертті"},
    "act.receipt.attach": {"en": "Attached a receipt", "ru": "Прикрепил чек", "kk": "Түбіртек тіркеді"},
    "dash.alerts": {"en": "Budget alerts", "ru": "Контроль лимитов", "kk": "Шектеу бақылауы"},
    "dash.over_limit": {"en": "over the limit", "ru": "лимит превышен", "kk": "шектеу асып кетті"},
    "dash.near_limit": {"en": "near the limit", "ru": "близко к лимиту", "kk": "шектеуге жақын"},
    "dash.recent_hint": {"en": "Latest eight rows shared by the family.", "ru": "Последние восемь записей семьи.", "kk": "Отбасының соңғы сегіз жазбасы."},
    "dash.quick_add": {"en": "Add an expense", "ru": "Добавить расход", "kk": "Шығыс қосу"},
    "dash.manage_budgets": {"en": "Manage limits", "ru": "Настроить лимиты", "kk": "Шектеулерді реттеу"},
})

TRANSLATIONS.update({
    "nav.search": {"en": "Search", "ru": "Поиск", "kk": "Іздеу"},
    "search.title": {"en": "Search", "ru": "Поиск", "kk": "Іздеу"},
    "search.hint": {
        "en": "One query across three kinds of records: transactions, categories and family members.",
        "ru": "Один запрос по трём видам записей: операции, категории и участники семьи.",
        "kk": "Бір сұрау үш түрлі жазба бойынша: операциялар, санаттар және отбасы мүшелері.",
    },
    "search.placeholder": {"en": "What are you looking for?", "ru": "Что ищете?", "kk": "Нені іздейсіз?"},
    "search.example": {"en": "food, transport, arman", "ru": "еда, транспорт, арман", "kk": "тамақ, көлік, арман"},
    "search.too_short": {
        "en": "Type at least two characters.",
        "ru": "Введите минимум два символа.",
        "kk": "Кемінде екі таңба енгізіңіз.",
    },
    "search.nothing": {
        "en": "Nothing found for this query.",
        "ru": "По этому запросу ничего не найдено.",
        "kk": "Бұл сұрау бойынша ештеңе табылмады.",
    },
    "search.found": {
        "en": "{count} records found",
        "ru": "Найдено записей: {count}",
        "kk": "Табылған жазбалар: {count}",
    },
    "search.transactions": {"en": "Transactions", "ru": "Операции", "kk": "Операциялар"},
    "search.categories": {"en": "Categories", "ru": "Категории", "kk": "Санаттар"},
    "search.members": {"en": "Family members", "ru": "Участники семьи", "kk": "Отбасы мүшелері"},
    "search.col_name": {"en": "Name", "ru": "Название", "kk": "Атауы"},
    "search.col_kind": {"en": "Kind", "ru": "Тип", "kk": "Түрі"},
    "search.col_limit": {"en": "Monthly limit", "ru": "Месячный лимит", "kk": "Айлық шектеу"},
    "search.col_status": {"en": "Status", "ru": "Статус", "kk": "Мәртебесі"},
    "search.col_role": {"en": "Role", "ru": "Роль", "kk": "Рөлі"},
    "search.active": {"en": "active", "ru": "активна", "kk": "белсенді"},
    "search.archived": {"en": "archived", "ru": "в архиве", "kk": "мұрағатта"},
    "search.no_limit": {"en": "no limit", "ru": "без лимита", "kk": "шектеусіз"},
})

# Default category names are data, not interface: the family may rename them.
# For the twelve names the application creates itself we still show a translation,
# so a Kazakh interface does not look half-finished. Custom names pass through.
CATEGORY_NAMES = {
    "Food": {"ru": "Еда", "kk": "Азық-түлік"},
    "Housing & utilities": {"ru": "Жильё и коммунальные услуги", "kk": "Тұрғын үй және коммуналдық қызметтер"},
    "Education": {"ru": "Образование", "kk": "Білім"},
    "Shopping": {"ru": "Покупки", "kk": "Сатып алу"},
    "Entertainment": {"ru": "Развлечения", "kk": "Ойын-сауық"},
    "Transport": {"ru": "Транспорт", "kk": "Көлік"},
    "Health": {"ru": "Здоровье", "kk": "Денсаулық"},
    "Other": {"ru": "Прочее", "kk": "Басқа"},
    "Salary": {"ru": "Зарплата", "kk": "Жалақы"},
    "Freelance": {"ru": "Фриланс", "kk": "Фриланс"},
    "Gift": {"ru": "Подарок", "kk": "Сыйлық"},
    "Other income": {"ru": "Прочие доходы", "kk": "Басқа кіріс"},
}


def category_label(name: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Display name for a category; unknown names stay exactly as the family typed them."""
    entry = CATEGORY_NAMES.get(name)
    if not entry:
        return name
    return entry.get(language) or name


TRANSLATIONS.update({
    "add.allow_duplicate": {
        "en": "Save anyway (this is really a second purchase)",
        "ru": "Всё равно сохранить (это правда вторая покупка)",
        "kk": "Бәрібір сақтау (бұл шынымен екінші сатып алу)",
    },
    "add.duplicate_warning": {
        "en": "This looks like a duplicate: the same amount, category and date was saved earlier.",
        "ru": "Похоже на дубль: такая же сумма, категория и дата уже сохранены ранее.",
        "kk": "Бұл қайталауға ұқсайды: дәл осындай сома, санат және күн бұрын сақталған",
    },
})

def t(key: str, language: str = DEFAULT_LANGUAGE, **params: Any) -> str:
    """Translate a key and substitute {placeholders}."""
    entry = TRANSLATIONS.get(key, {})
    text = entry.get(language) or entry.get(DEFAULT_LANGUAGE) or key
    if params:
        try:
            return text.format(**params)
        except (KeyError, IndexError):
            return text
    return text


def missing_keys(language: str) -> list[str]:
    """Keys without a translation - used by the test suite."""
    return [key for key, entry in TRANSLATIONS.items() if language not in entry or not entry[language].strip()]


def placeholders(text: str) -> set[str]:
    """The {names} a sentence expects, for example {'amount', 'category'}."""
    return set(_PLACEHOLDER.findall(text))


def placeholder_mismatches() -> dict[str, list[str]]:
    """Translations whose placeholders differ from English.

    A translation that forgot {amount} renders a sentence with a number
    missing, and nothing crashes - so the check lives here and runs in the
    test suite. English is the reference because it is the fallback language.
    """
    result: dict[str, list[str]] = {}
    for key, entry in TRANSLATIONS.items():
        expected = placeholders(entry.get(DEFAULT_LANGUAGE, ""))
        wrong = [language for language, text in entry.items() if placeholders(text) != expected]
        if wrong:
            result[key] = wrong
    return result
