# Discord Sheets Sync

بوت أتمتة بلغة **Python** يربط سيرفر **Discord** بجدول **Google Sheets** في الوقت الفعلي؛ يقوم بمراقبة تغييرات رتب وأسماء الأعضاء وحالات الإجازة وتحديث سجل الكشوف تلقائياً مع إدارة الشارة (Badge) في لقب العضو.

---

## المميزات الرئيسية

- **مزامنة فورية للرتب:** عند منح عضو رتبة جديدة، يبحث البوت عن الصف الفارغ المطابق في Google Sheets ويسجّل الاسم، اسم المستخدم (`@username`)، وتاريخ الانضمام.
- **تحديث اللقب (Nickname) تلقائياً:** يضيف رقم الشارة (Badge) من الجدول إلى اسم العضو في Discord بصيغة `Badge | Name` ويزيله عند سحب الرتبة.
- **مزامنة الرتب الإدارية والحالات:** تحديث تلقائي لأعمدة الرتبة الإدارية وحالة العضو (`Active` / `Vacations` / `Unactive`) بناءً على رتب Discord.
- **حماية الخصوصية:** فصل كامل للتوكن ومفتاح Google ومعرّفات الرتب في ملفات إعداد خارجية محمية عبر `.gitignore`.

---

## المتطلبات

- **Python 3.10+**
- بوت Discord مع تفعيل **Server Members Intent** وصلاحية **Manage Nicknames**
- مشروع في **Google Cloud Console** مع تفعيل **Google Sheets API** و**Google Drive API** وإنشاء **Service Account**

---

## طريقة الاستخدام والتشغيل

### 1. تثبيت المكتبات
```bash
pip install -r requirements.txt
```

### 2. إعداد مفتاح Google Service Account
1. أنشئ Service Account من Google Cloud Console وحمّل ملف المفتاح بصيغة JSON.
2. سمِّ الملف `credentials.json` وضعه في مجلد المشروع (انظر `credentials.example.json` لمعرفة البنية).
3. شارك ملف Google Sheets مع البريد الإلكتروني الخاص بالـ Service Account (`client_email`) بصلاحية **Editor**.

### 3. إعداد ملف البيئة والرتب
```bash
cp .env.example .env
cp roles_config.example.json roles_config.json
```
- عدّل `.env` وأدخل `DISCORD_TOKEN` و`SHEET_NAME` و`WORKSHEET_NAME` وأرقام الأعمدة المطابقة لجدولك.
- عدّل `roles_config.json` وأدخل معرّفات رتب الإدارة والحالة الخاصة بسيرفرك.

### 4. تشغيل البوت
```bash
python bot.py
```

---

## تنبيه الخصوصية والأمان

- **لا ترفع أبداً** ملفات `.env` أو `credentials.json` أو `roles_config.json` إلى GitHub (جميعها محمية في `.gitignore`).
- احتفظ بمفتاح Service Account في مكان آمن وأعد توليده فوراً إذا اشتبهت بتسربه.
