# Claude Usage Indicator — Linux Mint MATE

A lightweight, zero-dependency system tray application specifically designed for Linux Mint (MATE) to monitor **Anthropic's usage limits**.

The indicator tracks "Peak hours" (Standard usage) and "Off-peak" periods (2× Usage boost), helping you optimize your AI interactions.

![Preview](preview_free.png)

## 🚀 Key Features

-   **Real-time Status**: Live tray icon changes color based on availability:
    -   🔴 **Red logo**: Peak hours (5am–11am PT, Mon–Fri).
    -   🟢 **Green logo**: 2× Usage boost available.
-   **On-Screen Notifications**: Beautiful, centered popup showing exactly how much time remains until the next status change.
-   **Smart Timezone Handling**: Automatically calculates US Daylight Saving Time (DST) offsets without requiring external libraries like `pytz`.
-   **Zero Dependencies**: Uses only Python's standard library and the pre-installed GTK/AppIndicator libraries on Linux Mint.
-   **Integrated Installer**: Built-in logic to handle installation, autostart configuration, and clean uninstallation.

---

## 🛠 Installation

Simply run the script to install it to `~/.local/bin/` and set up autostart:

```bash
python3 pt_indicator.py
```

## 🎮 Usage

-   **Left-click** (or middle-click): Show a detailed on-screen notification with time remaining.
-   **Right-click**: Access the status menu or quit the application.
-   **Update Frequency**: The indicator refreshes every 20 seconds.

### Command Line Options

-   `python3 pt_indicator.py` — Install and launch.
-   `python3 pt_indicator.py --remove` — Complete uninstallation (removes script, desktop entry, and icons).
-   `python3 pt_indicator.py --run` — Run the indicator directly (internal use).

---

<div dir="rtl">

# مؤشر استخدام كلود (Claude Usage Indicator) — لنظام Linux Mint MATE

تطبيق خفيف لشريط النظام، لا يحتاج إلى مكتبات خارجيّة، مصمم خصيصاً لنظام Linux Mint (واجهة MATE) لمراقبة **حدود استخدام Anthropic**.

يقوم المؤشر بتتبع "ساعات الذروة" (الاستخدام القياسي) وفترات "خارج الذروة" (ميزة الاستخدام المضاعف 2×)، مما يساعدك على تحسين تفاعلاتك مع الذكاء الاصطناعي.

## 🚀 المميزات الرئيسية

-   **الحالة في الوقت الفعلي**: يتغير لون أيقونة شريط النظام بناءً على التوفر:
    -   🔴 **الشعار الأحمر**: ساعات الذروة (5 صباحاً – 11 صباحاً بتوقيت PT، من الاثنين إلى الجمعة).
    -   🟢 **الشعار الأخضر**: ميزة الاستخدام المضاعف 2× متاحة حالياً.
-   **تنبيهات على الشاشة**: نافذة منبثقة جميلة في منتصف الشاشة تظهر الوقت المتبقي بالضبط حتى التغيير التالي في الحالة.
-   **تعامل ذكي مع المناطق الزمنية**: يقوم تلقائياً بحساب توقيت الصيف الأمريكي (DST) دون الحاجة لمكتبات خارجية مثل `pytz`.
-   **بدون مكتبات خارجيّة**: يستخدم فقط مكتبة Python القياسية ومكتبات GTK/AppIndicator المثبتة مسبقاً في Linux Mint.
-   **مثبت مدمج**: منطق مدمج للتعامل مع التثبيت، وإعداد التشغيل التلقائي، وإزالة التثبيت النظيفة.

---

## 🛠 التثبيت

ببساطة قم بتشغيل السكربت لتثبيته في `~/.local/bin/` وإعداد التشغيل التلقائي:

```bash
python3 pt_indicator.py
```

## 🎮 الاستخدام

-   **النقر الأيسر** (أو النقر الأوسط): إظهار تنبيه مفصل على الشاشة مع الوقت المتبقي.
-   **النقر الأيمن**: الوصول إلى قائمة الحالة أو إغلاق التطبيق.
-   **تردد التحديث**: يتم تحديث المؤشر كل 20 ثانية.

### خيارات سطر الأوامر

-   `python3 pt_indicator.py` — التثبيت والتشغيل.
-   `python3 pt_indicator.py --remove` — إزالة التثبيت بالكامل (يحذف السكربت، ملف التشغيل، والأيقونات).
-   `python3 pt_indicator.py --run` — تشغيل المؤشر مباشرة (للاستخدام الداخلي).

</div>
