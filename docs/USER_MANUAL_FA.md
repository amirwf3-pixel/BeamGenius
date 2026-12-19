# BeamGenius — راهنمای کاربر (نسخه ۱)

**BeamGenius** یک نرم‌افزار رایانه‌ای برای طراحی تعادلِِ اعضای بتن‌آرمه‌ای است که بر اساس «قانون ملی ساختمان ایران (مباس ۹)» کار می‌کند.

---

## نقش BeamGenius

BeamGenius یک **ابزار تأیید‌ساز** نیست، بلکه یک **مدل تحلیل** است. BeamGenius:

- ورودی: ابعاد عضو، مواد (بتن و فولاد)، بارها، و طرح‌بندی تیره‌ها
- خروجی: وضعیت «تأیید شد» یا «نامعتبر» برای طرح‌بندی انتخابی؛ یا پیشنهادی برای سطح فولاد و طرح‌بندی تیره‌ها
- وضعیتِ نهایی‌سازیِ نرم‌افزاری (`is_finalizable` / `recommendation_status`) را گزارش می‌کند؛ این نهایی‌سازیِ قوانینِ مدل‌شده است، **نه** تأییدِ آماده‌به‌ساختن و نه احرازِ مهندسی. تصمیمِ نهاییِ ساخت با مهندس است.

BeamGenius V1 به طور خاص برای «تیرهای مستطیلی ساده‌فولاد» طراحی شده است.

---

## محدوده تأییدشده (V1)

شما می‌توانید استفاده کنید اگر:

1. **عضو مستطیلی** باشد (بتر از ۲۵۰ در ۸۰۰ میلی‌متر)
2. **فقط تیره‌های کششی** در عضو باشد (بدون فولاد فشاری)
3. **فولاد محوری** استاندارد (Φ۱۰ تا Φ۴۰)
4. **تیره‌های محیطی** مستقیم (بدون محفظه یا شانه داخلی)
5. **مدل‌سازی**: بدون گسترش کنتراست یا انتقال بار طولی

**شامل نمی‌شود:**
- تیرهای دو فولادی (کششی + فشاری)
- تیرهای فلشی یا لگنی
- تیره‌های حلقوی (bundled bars)
- محاسبه طول اتصال (development length) برای بسته شدن ترک‌ها
- طراحی برش (shear) با فولاد تیره‑نی truss مجزای ثبت‌شده
- طراحی محفظه، شانه یا گیره‌های رمانتیک

---

## ورودی‌های مورد نیاز

| ورودی | نوع واحد | توضیحات |
|---|---|---|
| `--bw` | میلی‌متر | عرض عضو (مثال ۳۰۰) |
| `--h` | میلی‌متر | ارتفاع عضو (مثال ۶۰۰) |
| `--d` | میلی‌متر | عمق موثر (اختیاری، اگر ندانید چون تیره وارد کنید) |
| `--clear-cover` | میلی‌متر | پوشش بتن به قطر تیره (مثال ۴۰) |
| `--fc` | مگاپاسکال | فشار مشخصه بتن (مثال ۳۵) |
| `--fy` | مگاپاسکال | حد استحکام فولاد محوری (مثال ۴۰۰) |
| `--mu` | نیوتن‌میلیمتر | گشتاور طراح‌شده (M<sub>u</sub>) |
| `--vu` | نیوتن | برش طراح‌شده (V<sub>u</sub>) |
| `--aggregate` | میلی‌متر | اندازه کلزا (مثال ۲۰) |
| `--exposure` | کلیدواژه | نشان‌دهنده محیط (NOT_EXPOSED, WEATHER_OR_EARTH_CONTACT, PERMANENT_EARTH_CONTACT, CORROSIVE_ENVIRONMENT) |
| `--member-class` | کلیدواژه | نوع عضو (BEAM) |
| `--reinforcement-type` | کلیدواژه | نوع فولاد (LONGITUDINAL) |
| `--support` | کلیدواژه | نوع نقطه اتصال (SIMPLE, INTERIOR) |

پارامترها اختیاری:

| پارامتر | توضیحات |
|---|---|
| `--d` | عمق موثر (میلی‌متر) — اگر وارد نشود، BeamGenius از پوشش و تیره‌ها محاسبه می‌کند |
| `--stirrup-dia` | قطر تیره‌های فرولی (میلی‌متر) — اگر وارد نشود، BeamGenius پیشنهاد می‌دهد |
| `--stirrup-legs` | تعداد فرول‌های تیره (مثلاً ۲ برای تیره‌های دو لبه) |
| `--stirrup-spacing` | فاصله بین تیره‌ها (میلی‌متر) — اگر وارد نشود، BeamGenius محاسبه می‌کند |
| `--tie-dia` | قطر تیره‌های عرضی (میلی‌متر) — برای قاطع‌سازی لازم است |
| `--tie-clear-spacing` | فاصله واضح بین تیره‌های عرضی (میلی‌متر) — برای قاطع‌سازی لازم است |
| `--tie-spacing` | فاصله مرکز به مرکز تیره‌های عرضی (میلی‌متر) — برای قاطع‌سازی لازم است |

مقادیر JSON خروجی:

| فیلد | نوع | توضیحات |
|---|---|---|
| `overall_status` | نام (enum) | وضعیت کلی — فقط یکی از چهار مقدار `PASS`، `FAIL`، `NOT_EVALUATED`، `UNVERIFIED_RULE_BLOCKED`. مقدار `BLOCKED` یا `EFFECTIVE_DEPTH_REQUIRED` در خروجی وجود ندارد. |
| `is_finalizable` | bool | آیا طرح قابل نهایی‌سازی است (بدون نقصان و بدون قفل)؟ یعنی نرم‌افزارِ نهایی‌سازیِ قوانینِ مدل‌شده، **نه** تأییدِ آماده‌به‌ساختن |
| `check_verdict` | نام (enum) | وضعیت تک‌تکِ بررسی‌ها — `PASS`، `FAIL`، `NOT_EVALUATED`، `UNVERIFIED_RULE_BLOCKED`. مقدار کلِ `check_verdict` در ریشه‌ی خروجی در حالت‌های تولیدشده `None` است؛ شمارش و نتایج تک‌تک بررسی‌ها در `checks_summary` و `per_candidate_checks` ثبت می‌شود. |
| `recommendation_status` | آبجکت | وضعیت پیشنهاد؛ شامل `status` (PROVISIONAL/FINAL/NONE)، `finalization_scope`، `construction_readiness`، `status_meaning` و `unresolved_checks` |
| `finalization.blockers` | ارایه‌ای از آبجکت‌ها | قفل‌های نهایی‌سازی با دلیل هر قفل. کلیدِ واقعی `finalization` است (آبجکت) که شامل `blockers` (ارایه‌ای از آبجکت‌های `kind`/`scope`/`label`/`count`/`rule_id`/`reason`؛ از سیاستِ ۲۷ نوامبر ۲۰۲۶ فهرست می‌تواند در طرحِ FINAL هم خالی نباشد — شرطِ `FAILURE` با گِسترۀ `ENUMERATION` (کاندیدایِ فهرست‌شده‌ای که رد شده و بررسیِ خودِ آن شکست خورده) **غیرگیت‌کننده** است: گزارش می‌شود ولی `is_finalizable` را خراب نمی‌کند؛ فقط شرط‌هایِ گِسترۀ `DESIGN` و هر شرطِ `BLOCKED` نهایی‌سازی را قفل می‌کنند) و `blocker_count` می‌شود. کلیدی به نام `finalization_blockers` در خروجی وجود ندارد. |
| `limitations` | ارایه‌ای از رشته‌ها | محدودیت‌های شناخته‌شده، از جمله «Finalization scope» (در طرح FINAL) و «Effective-depth conflict» (وقتی عمق فرضی ورودی با عمق حقیقی کاندید توصیه‌شده یکی نیست) |

> **تفسیر مهمِ `recommendation_status: FINAL` (نسخه ۱.۱۲)**
> `FINAL` یعنی «نهایی‌سازیِ قوانین نرم‌افزاری» در محدوده طراحی اعلام‌شده: همه‌ی
> بررسی‌های الزامی که این موتور مدل کرده و به محدوده طرح کاربرد دارند، بررسی و
> عبور کرده‌اند. این **معتبرسازیِ آماده‌به‌ساختن (execution-ready) نیست**.
> - `finalization_scope` = `SOFTWARE_RULE_FINALIZABILITY` را گزارش می‌کند.
> - `construction_readiness` همیشه `NOT_ESTABLISHED` است، چون مدلِ قابلیتِ ساخت
>   (congestion, placement, economy) وجود ندارد و `constructability_verified`
>   همیشگی‌اش `False` است.
> - بررسی‌هایی که `NOT_EVALUATED` گزارش می‌شوند یعنی «ارزیابی نشده‌اند»؛ هر یک
>   یا به‌خاطر نبودِ ورودیِ لازم، یا به‌خاطر کاربردنداشتن به این طرح، یا به‌خاطر
>   خارج‌بودن از محدوده‌ی پیاده‌شده‌ی V1 است. `NOT_EVALUATED` یعنی «عبور نکرده‌اند»،
>   اما به‌تنهایی ثابت نمی‌کند که آن بررسی بی‌ربط یا خارج از محدوده است؛ و
>   لزوماً مانعِ FINAL نیستند.
> - تأییدِ اتصال (anchorage) فقط برای مقایسه‌ی طول توسعه‌ی ساده‌پایه‌ی
>   بند ۹‑۱۱‑۶‑۳‑۳ است؛ نه برش تیره، آویزه یا جزئیات کامل.
> - تصمیمِ «آماده‌به‌ساختن» با مهندس است، بر مبنای این گزارش به‌علاوه‌ی
>   الزاماتِ مدل‌نشده.

---

## نصب و اجرا در ویندوز

### گام ۱: نصب پایتون

BeamGenius نیاز به پایتون ۳.۱۱ یا بالاتر دارد.

- دانلود پایتون از: https://www.python.org/downloads/
- در نصب‌گر، تیکِ **«Add Python to PATH»** را بزنید.
- کلیدِ OK را بزنید.

پس از نصب، در PowerShell یا CMD تایپ کنید:

```cmd
python --version
```

اگر پاسخ بدهد (مثلاً Python 3.11.x)، نصب موفق بوده است.

### گام ۲: کپی کردن BeamGenius

BeamGenius در فولدر `D:\BeamGenius\project` قرار دارد.

یک فولدر مستقل برای پروژه بسازید (اختیاری). در محل دلخواه، BeamGenius را کپی‌ کنید.

### گام ۳: نصب یک‌بارِ ماژول beamgenius (برای هر دو روش لازم است)

در PowerShell یا CMD وارد پوشه‌ی پروژه شوید و یک‌بار اجرا کنید:

```cmd
cd D:\BeamGenius\project
pip install -e .
```

بدون این گام، پایتون ماژول `beamgenius` را پیدا نمی‌کند؛ اسکریپت `run_beamgenius.bat` نیز در این حالت همین دستور را به‌عنوان راه‌حل نمایش می‌دهد.

### روش ۱: استفاده از اسکریپت `run_beamgenius.bat`

برای ویندوز، یک اسکریپت زیرین (`project/run_beamgenius.bat`) آماده شده است:

اگر BeamGenius را در فولدر `D:\BeamGenius\project` دارید:

```cmd
cd D:\BeamGenius\project
run_beamgenius.bat --bw 300 --h 600 --d 537.5 --fc 35 --fy 400 --mu 180000000 --vu 250000 --aggregate 20 --exposure WEATHER_OR_EARTH_CONTACT --member-class BEAM --reinforcement-type LONGITUDINAL --clear-cover 40 --tie-dia 10 --tie-clear-spacing 100
```

اگر BeamGenius را در محل دیگری به نام `BeamGenius` کپی کرده‌اید:

```cmd
cd C:\Path\To\BeamGenius
run_beamgenius.bat --bw 300 --h 600 --fc 35 --fy 400 --mu 180000000 --vu 250000 --aggregate 20 --exposure WEATHER_OR_EARTH_CONTACT --member-class BEAM --reinforcement-type LONGITUDINAL --clear-cover 40 --tie-dia 10 --tie-clear-spacing 100
```

همیشه روی سیستم خودتان، مسیر را اصلاح کنید.

### روش ۲: استفاده مستقیم با پایتون

اگر این گزینه را ترجیح می‌دهید:

```cmd
cd D:\BeamGenius\project
python -m beamgenius.cli --bw 300 --h 600 --d 537.5 --fc 35 --fy 400 --mu 180000000 --vu 250000 --aggregate 20 --exposure WEATHER_OR_EARTH_CONTACT --member-class BEAM --reinforcement-type LONGITUDINAL --clear-cover 40 --tie-dia 10 --tie-clear-spacing 100
```

اگر پایتون به PATH شما اضافه نشده است:

```cmd
cd D:\BeamGenius\project
D:\Path\To\Python\python.exe -m beamgenius.cli --bw 300 --h 600 ...
```

---

## اجرای طراحی

### مثال ۱: پیشنهاد خودکار تیره‌ها (بدون وارد کردن قطر تیره)

فرض کنید یک تیر ۳۰۰×۶۰۰ میلی‌متر دارید، بتن FC=۳۵، فولاد Fy=۴۰۰، گشتاور Mu=۱.۸×۱۰⁸, Vu=۲۵۰۰۰۰، عمق مؤثر d=۵۳۷٫۵ میلی‌متر، پوشش ۵۰ میلی‌متر، و محیط در معرض بار هوا/زمین. برای این محیط حداقل پوشش ۵۰ میلی‌متر است؛ پوشش ۴۰ میلی‌متری در V1 به‌دلیل همین قاعده، BLOCKED می‌شود.

کامанда:

```cmd
python -m beamgenius.cli --bw 300 --h 600 --d 537.5 --clear-cover 50 --fc 35 --fy 400 --mu 180000000 --vu 250000 --aggregate 20 --exposure WEATHER_OR_EARTH_CONTACT --member-class BEAM --reinforcement-type LONGITUDINAL --tie-dia 10 --tie-clear-spacing 100
```

خروجیِ واقعیِ این مثال (اجرا‌شده): کاندیدِ توصیه‌شده **4Φ18** است؛ وضعیت آن **PROVISIONAL** است (نه FINAL)، `is_finalizable=False` و `construction_readiness=NOT_ESTABLISHED`. شرط «تأیید اتصال» بدون ورودیِ انکدریِ اعلام‌شده، fail-closed حل نمی‌شود؛ بنابراین این یک «پیشنهادِ طراحی کششی» است، نه طراحیِ نهایی‌شده یا قابل‌ساختن.

نکته: برای استفاده از کادر فولاد تیره (stirrup configuration)، باید هم `--tie-dia` و هم `--tie-clear-spacing` را وارد کنید.

### مثال ۲: ورود دستی قطر فولاد محوری

اگر از قبل می‌دانید چند میله فولاد در تیر قرار می‌دهید:

```cmd
python -m beamgenius.cli --bw 400 --h 500 --d 435 --clear-cover 40 --stirrup-dia 10 --fc 35 --fy 400 --mu 150000000 --vu 150000 --aggregate 20 --exposure NOT_EXPOSED --member-class BEAM --reinforcement-type LONGITUDINAL --anchorage-length 600 --support SIMPLE --stirrup-legs 2 --stirrup-spacing 150 --tie-dia 10 --tie-clear-spacing 100
```

خروجیِ واقعیِ این مثال (اجرا‌شده): کاندیدِ **5Φ16** با وضعیت **FINAL** (نهایی‌سازیِ قوانینِ نرم‌افزاریِ مدل‌شده)، `is_finalizable=True` و بدون قفلِ نهایی‌سازی (`finalization.blocker_count=0`). اما این **به‌معنای آماده‌به‌ساختن نیست**: `construction_readiness=NOT_ESTABLISHED` و `constructability_verified` همیشگی‌اش `False` است؛ تأییدِ اتصال فقط برای بند ۹‑۱۱‑۶‑۳‑۳ (ساده‌پایه) انجام شده و برش تیره/آویزه/جزئیاتِ کامل را شامل نمی‌شود. تصمیمِ آماده‌به‌ساختن با مهندس است.

> **نکته درباره‌ی محیط:** نسخه‌ی کهنه‌ی این مثال با محیط `WEATHER_OR_EARTH_CONTACT` و پوشش ۴۰ میلی‌متری در V1 به‌دلیل حداقل پوششِ ۵۰ میلی‌متریِ آن محیط، `UNVERIFIED_RULE_BLOCKED` است (۷ مورد FAIL برای پوشش). برای یک طرح FINAL با همان ابعاد، یا از محیط `NOT_EXPOSED` استفاده کنید؛ اگر با همان محیط هوا/زمین و پوشش ۵۰ میلی‌متری اجرا کنید، به‌دلیل فاصله‌ی طولیِ تیره‌ها (Clause 9-21-2-1-1) باز هم `UNVERIFIED_RULE_BLOCKED` می‌شود. جزئیات را به `finalization.blockers` مراجعه کنید.

---

## تفسیر خروجی

نمونه‌ای از خطوطِ آغازِ گزارشِ متنیِ یک اجرایِ تمیزِ FINAL (معادلِ مثالِ ۲، اجراشده‌ی واقعی):

```
BeamGenius design report
========================
schema_version: 1.12
report_kind: beam_design_orchestration
mode: DESIGN
overall_status: PASS
is_finalizable: True
check_verdict: None
check_verdict_reason: None
```

(ادامه‌ی گزارش: اگر `finalization.blocker_count` صفر نباشد، بخشِ `FINALIZATION BLOCKERS (n condition(s) in m group(s))` ظاهر می‌شود و هر گروهِ قفل با `kind/scope/label/rule_id/reason` چاپ می‌شود؛ اگر صفر باشد، این بخش اصلاً ظاهر نمی‌شود. سپس بخش‌های `INPUTS`، `DESIGN RESULT`، `REINFORCEMENT CANDIDATES`، `RECOMMENDED CANDIDATE`، `CANDIDATE SELECTION RATIONALE`، `PER-CANDIDATE CHECKS`، `CHECKS SUMMARY`، `SHEAR`، `TRANSVERSE REINFORCEMENT (tie rules)`، `DEVELOPMENT LENGTH STEPS`، `FLEXURAL BAR EXTENSION (Clause 9-11-6-2-4)`، `DIAGNOSTICS`، `LIMITATIONS` و `WARNINGS` به همین ترتیب چاپ می‌شوند.)

توضیحِ خطوطِ کلیدی:

| عبارت | معنی |
|---|---|
| `overall_status: PASS` | همه‌ی بررسی‌هایِ الزامیِ ارزیابی‌شده در فازِ طراحی `PASS`ند و طرح در محدوده‌ی اعلام‌شده قابلِ نهایی‌سازیِ نرم‌افزاری است (هیچ قفلِ نهایی‌سازیِ فعال در این گزارش وجود ندارد؛ به‌دقت: یک `FAILURE` در محدوده‌ی `ENUMERATION` که به یک کاندیدایِ ردشده تعلق دارد، در `finalization.blockers` گزارش می‌شود ولی به‌تنهایی نهایی‌سازیِ کاندیدایِ پیشنهادی را مسدود نمی‌کند؛ در مقابل، هر `BLOCKED` در هر دو محدوده — از جمله `ENUMERATION` — همچنان نهایی‌سازی را قفل می‌کند). اگر یک بررسیِ الزامیِ خودِ فازِ طراحی ارزیابی و شکست بخورد، وضعیتِ کلی `FAIL` است (نتیجه‌ی معلومِ منفی)؛ و اگر قاعده‌ای قفل‌شده یا ورودیِ گمشده مانعِ قضاوت شود، `UNVERIFIED_RULE_BLOCKED` است (نتیجه‌ی نامعلوم، نه «شکست»). توجه: یک `FAIL` در یک کاندیدایِ فهرست‌شده به‌تنهایی وضعیتِ کلی را `FAIL` نمی‌کند. |
| `is_finalizable: True` | همه‌ی بررسی‌هایِ الزامیِ مدل‌شده‌ی موتور در محدوده‌ی اعلام‌شده بررسی و عبور کردند. این «نهایی‌سازیِ قوانینِ نرم‌افزاری» است، **نه تأییدِ آماده‌به‌ساختن**؛ مهندس باید الزاماتِ مدل‌نشده را نیز بررسی کند. |
| `check_verdict: None` | در حالتِ `DESIGN`، در این گزارش قضاوتِ کلیِ تک‌به‌تک صادر نمی‌شود (بنابراین `None` است)؛ نتیجه‌ی تک‌تکِ بررسی‌ها در `per_candidate_checks[].checks[].step.status` (مقادیر `PASS`/`FAIL`/`NOT_EVALUATED`/`UNVERIFIED_RULE_BLOCKED`) و شمارشِ آن‌ها در `checks_summary` (بخشِ `CHECKS SUMMARY`) ثبت شده است. |
| `recommendation status: FINAL (...)` | در بخشِ `RECOMMENDED CANDIDATE`ِ گزارشِ متنی، وضعیتِ نهایی‌سازیِ کاندیدِ توصیه‌شده چاپ می‌شود (برای اجرایِ تمیزِ مثالِ ۲: `recommendation status: FINAL (is_provisional=False, is_finalizable=True)`). کلیدِ JSONِ `recommendation_status` یک **آبجکت** است با فیلدهای `status` (`FINAL`/`PROVISIONAL`/`NONE`)، `is_provisional`، `is_finalizable`، `finalization_scope`، `construction_readiness`، `status_meaning`، `unresolved_checks` و ... |
| `FINALIZATION BLOCKERS (...)` | گروه‌هایِ قفلِ نهایی‌سازی؛ معادلِ JSON: `finalization.blockers` و `finalization.blocker_count`. وقتی تعدادِ قفل صفر باشد، این بخش در گزارشِ متنی ظاهر نمی‌شود. کلیدی با نامِ `finalization_blockers` در خروجی وجود **ندارد**. |

> **نکته درباره‌ی عمق مؤثر:** اگر عمقِ فرضیِ ورودی (`--d`) با عمقِ حقیقیِ کاندیدِ
> توصیه‌شده یکی نباشد (مثلاً ۴۳۵ در مقابل ۴۴۲)، در بخش `DIAGNOSTICS` یک پیام
> `CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY` با شدت WARNING و در
> `limitations` محدودیت «Effective-depth conflict» گزارش می‌شود. در این حالت،
> محاسبه‌ی `As,req` با عمقِ ورودی و بررسی ظرفیتِ کاندید با عمقِ حقیقی انجام
> شده است؛ قبل از استناد به نتیجه به‌عنوان طراحی نهایی، این مغایره را برطرف
> کنید.

معیارهایِ ذیل را نباید نادیده گرفت (چشم‌داشت‌هایِ مهندسیِ مهمی هستند).

### وقتی عمق مؤثر قابل‌محاسبه نیست

در سطح CLI، اگر `--d` را وارد نکنید، BeamGenius عمق مؤثر را از پوشش (`--clear-cover`) و لایه‌های تیره محاسبه می‌کند. این محاسبه به `stirrup_diameter_mm` (قطر تیره) نیاز دارد؛ اگر آن هم موجود نباشد، اجرا به‌جای پرتابِ خطا، یک نتیجه‌ی **fail-closed** (`overall_status=UNVERIFIED_RULE_BLOCKED`) با یک قفلِ نهایی‌سازی (معمولاً زیر برچسبِ «flexural capacity» در `finalization.blockers`) با دلیلِ «`stirrup_diameter_mm` باید صریحاً (>= 0 mm) وارد شود» تولید می‌کند.

در سطح دامنه‌ای (domain API)، `beamgenius.engine.domain.validation.InvalidEffectiveDepthError` هنوز در صورت `d_effective_mm is None` (بدون تواناییِ محاسبه‌ی آن) پرتاب می‌شود؛ اما در خروجی CLI این حالت به‌صورت یک نتیجه‌ی قفل‌شده نمایش داده می‌شود، نه یک کرشِ ناشناخته.

راه‌حل: `--d` را صریحاً وارد کنید، یا `--stirrup-dia` را بدهید تا عمق مؤثر از پوشش محاسبه شود.

### وقتی نتیجه‌ی یک بررسی `UNVERIFIED_RULE_BLOCKED` می‌شود

گاهی نتیجه‌ی یک الزام به‌صورتِ قفل‌شده گزارش می‌شود (مثلاً در مثالِ ۱، یک قفل با kindِ `BLOCKED` در بخشِ `FINALIZATION BLOCKERS` با برچسبِ `BLOCKED/DESIGN: anchorage verification [BG-ANCH-SUPPORT-001]`). یعنی قاعده وجود دارد، اما یا ورودیِ لازم داده نشده و یا خودِ قاعده در محدوده‌ی مدل‌سازیِ V1 نیست؛ پس نتیجه یک «حالتِ قفل‌شده/نامعلوم» است، نه «نقض». اثرِ این قفل‌ها: `is_finalizable=False`، وضعیتِ پیشنهاد `PROVISIONAL` (یک پیشنهادِ طراحیِ کششی، نه طراحیِ نهایی‌شده یا قابل‌ساختن)، `construction_readiness` باقی در `NOT_ESTABLISHED` و CLI با کدِ ۱ (fail-closed) تمام می‌شود. دلیلِ هر قفل در فیلدِ `reason` از `finalization.blockers` در JSON آمده است.

برای رسیدن به PASS: ورودیِ گمشده را بدهید (در مثالِ ۱، ورودی‌های انکدری: `--anchorage-length`، `--support` و در صورتِ نیاز `--anchorage-confined` — همان کاری که مثالِ ۲ انجام داده است) و دوباره اجرا کنید. اگر خودِ قاعده خارج از محدوده‌ی V1 باشد، آن قفل باقی می‌ماند.

### وضعیتِ «FAIL» چیست؟

وقتی یک قاعده‌ی الزامی ارزیابی شود و طراحی آن را برآورده نکند، نتیجه‌ی آن بررسی `FAIL` است — نتیجه‌ای معلومِ منفی. برای مثال اگر پوششِ بتن کمتر از حداقلِ لازم (بندِ ۹‌۴‌۹‌۵‌۱، جدولِ ۹‌۴‌۶؛ برای محیطِ در معرضِ هوا/زمین ۵۰ میلی‌متر) باشد، نتیجه‌ی بررسیِ `concrete_cover` می‌شود `FAIL`. نتیجه‌ی تک‌تکِ بررسی‌ها در `per_candidate_checks[].checks[].step.status` (یکی از `PASS`/`FAIL`/`NOT_EVALUATED`/`UNVERIFIED_RULE_BLOCKED`) و شمارشِ آن‌ها در `checks_summary` (بخشِ `CHECKS SUMMARY`) ثبت می‌شود.

نکته‌ی مهم: یک `FAIL` در یک کاندیدایِ فهرست‌شده به‌تنهایی وضعیتِ کلی را `FAIL` نمی‌کند. برای مثال در نسخه‌ی هوا/زمینِ مثالِ ۲ (پوشش ۴۰ میلی‌متری)، با وجود ۷ موردِ `FAIL` برای پوشش، `overall_status` برابر `UNVERIFIED_RULE_BLOCKED` است (هیچ کاندیدایِ مطابق در جستجویِ حدّدارِ اعلام‌شده یافت نشد، پس قضاوت کامل نیست، نه معلومِ منفی). وضعیتِ کلی از تحلیلِ نهایی‌سازی به‌دست می‌آید: `FAIL`ِ معلوم فقط وقتی رخ می‌دهد که یک بررسیِ الزامیِ خودِ فازِ طراحی شکست بخورد (به جدولِ بالا و سطرِ `overall_status` مراجعه کنید).

برای رسیدن به PASS: طراحی را اصلاح کنید (پوشش را تا حداقلِ الزامی افزایش دهید، ابعاد یا فاصله‌ها را تغییر دهید، یا فولاد را عوض کنید) و دوباره اجرا کنید.

---

## نحوه‌ی پیشنهادِ خودکارِ تیره‌های برش (Stirrups)

در حالتِ طراحی، وقتی بارِ برشیِ `--vu` وارد شده باشد، برش و تیره‌ها به یکی از دو شیوه‌ی زیر ارزیابی می‌شوند:

- **طرحِ دستیِ تیره‌ها** (اگر `--stirrup-dia`، `--stirrup-legs` و `--stirrup-spacing` وارد شده باشند): طرحِ شما پیشینه‌ساز است و با بررسی‌هایِ تأییدشده‌ی برش (`BG-SHEAR-*`) و قوانینِ تقویتِ عرضی (`BG-TRANS-TIE-DIA-001`، `BG-TRANS-TIE-SPACING-001`) ارزیابی می‌شود؛ اگر هرکدام شکست بخورد، یک قفلِ نهایی‌سازی ایجاد می‌شود. اگر مجموعه‌ی کاندیدا هم داده شده باشد، نادیده گرفته می‌شود (با هشدارِ `STIRRUP_CANDIDATES_IGNORED_MANUAL_LAYOUT_AUTHORITATIVE`).
- **پیشنهادِ خودکار** (اگر طرحِ دستی وارد نشده باشد): BeamGenius ابتدا بررسی‌هایِ اولیه‌ی برش را انجام می‌دهد، سپس یک مجموعه‌ی **حدّدار** از کاندیداهایِ طرحِ تیره را از ناحیه‌ی پیوسته‌ی برش تولید می‌کند (قطر از مجموعه‌ی ۸ میلی‌متر + ابعادِ استاندارد، تعدادِ پا فقط `2` و `4`، فاصله‌ی بزرگ‌ترینِ قابل_رضایت از هم‌زمانِ `Av/s` موردنیاز و `s_max`) و به‌طورِ قطعی یکی از کاندیداهایِ واجدِ شرایط را انتخاب می‌کند: (۱) کمینه‌ی `Av/s` (فولادِ عرضیِ کمتر در هر واحدِ طول)، (۲) کمینه‌ی قطر، (۳) کمینه‌ی تعدادِ پا، (۴) بیشینه‌ی فاصله‌ی طولی، (۵) کمینه‌ی فاصله‌ی عرضی، (۶) ترتیبِ ورودی. این رتبه‌بندی یک **ترجیحِ طراحیِ نرم‌افزاریِ سطحِ پروژه** است، نه الزامِ Mabhas 9؛ و هیچ کاندیدایِ شکست‌خورده در بررسی‌هایِ الزامی پذیرفته نمی‌شود.

اگر `--tie-dia` و `--tie-clear-spacing` داده شده باشند، تولیدِ کاندیدا به همان مقادیر محدود می‌شود. بدون `--tie-clear-spacing` پیشنهادِ خودکار ممکن نیست (تشخیصِ `STIRRUP_PROPOSAL_MISSING_CLEAR_SPACING`)؛ و اگر ناحیه‌ی برش اصلاً کاندیدایی تولید نکند، `STIRRUP_PROPOSAL_NO_CANDIDATES_GENERATED` گزارش می‌شود.

طرحِ انتخاب‌شده سپس با همان بررسی‌هایِ الزامیِ معمول دوباره تأیید می‌شود — پیشنهاد هرگز یک بررسیِ الزامی را دور نمی‌زند. اگر هیچ کاندیدایِ واجدِ شرایطی وجود نداشته باشد، انتخاب با `status=NO_CANDIDATE` و تشخیصِ `STIRRUP_SELECTION_NO_ACCEPTABLE_CANDIDATE` گزارش می‌شود و سازگاریِ برش همچنان حل‌نشده می‌ماند.

نکته: طرحِ خودکارِ پیشنهادشده یک **پیشنهاد** است، نه طرحِ تأییدشده‌ی ساخت. در JSON در `shear.stirrup_selection` (فیلدهای `status`، `selected`، `evaluations`، `ranking_rule`، `diagnostics`) و اگر انتخاب شده باشد، در `shear.provided_stirrups` گزارش می‌شود. تصمیمِ نهایی با مهندس است.

---

### خروجیِ JSON و خواندنِ آن

BeamGenius خروجی را به دو شکل ارائه می‌دهد: گزارشِ متنی (پیش‌فرض، چاپ‌شده در ترمینال) و JSON (با پرچمِ `--json`، که همین‌طور مستقیم روی ترمینال چاپ می‌شود و می‌توان آن را در فایل ذخیره کرد). نمونه‌ی زیر خلاصه‌ای از JSON یک اجرایِ واقعیِ تمیزِ FINAL (معادلِ مثالِ ۲) است:

```
{
  "schema_version": "1.12",
  "report_kind": "beam_design_orchestration",
  "mode": "DESIGN",
  "inputs": {
    "geometry": {
      "bw_mm": {"value": 400.0, "unit": "mm"},
      "h_mm": {"value": 500.0, "unit": "mm"},
      "d_effective_mm": {"value": 435.0, "unit": "mm"},
      "clear_cover_mm": {"value": 40.0, "unit": "mm"},
      "stirrup_diameter_mm": {"value": 10.0, "unit": "mm"}
    },
    "concrete": {
      "fc_prime_mpa": {"value": 35.0, "unit": "MPa"},
      "lambda_factor": {"value": 1.0, "unit": "dimensionless"},
      "concrete_weight_class": "NORMAL_WEIGHT"
    },
    "rebar": {
      "fy_mpa": {"value": 400.0, "unit": "MPa"},
      "es_mpa": {"value": 200000.0, "unit": "MPa"},
      "steel_grade": "S400"
    },
    "design_actions": {
      "mu_nmm": {"value": 150000000.0, "unit": "N*mm"},
      "vu_n": {"value": 150000.0, "unit": "N"}
    },
    "shear": {
      "stirrups": {
        "bar_diameter_mm": 10.0,
        "num_legs": 2,
        "longitudinal_spacing_s_mm": 150.0
      }
    }
  },
  "overall_status": "PASS",
  "is_finalizable": true,
  "anchorage_verified": true,
  "check_verdict": null,
  "recommended_candidate": {
    "label": "5Φ16",
    "total_bar_count": 5,
    "constructability_verified": false
  },
  "recommendation_status": {
    "status": "FINAL",
    "is_provisional": false,
    "is_finalizable": true,
    "finalization_scope": "SOFTWARE_RULE_FINALIZABILITY",
    "construction_readiness": "NOT_ESTABLISHED",
    "status_meaning": "...",
    "unresolved_checks": []
  },
  "finalization": {
    "is_finalizable": true,
    "blocker_count": 0,
    "blockers": [],
    "note": "kind FAILURE = a mandatory check was evaluated and failed; kind BLOCKED = the check could not be evaluated to a verdict..."
  },
  "shear": {
    "is_shear_design_requested": true,
    "shear_compliant": true,
    "shear_compliant_status": "PASS",
    "s_max": {"value": 221.0, "unit": "mm"},
    "provided_stirrups": {
      "bar_diameter_mm": 10.0,
      "num_legs": 2,
      "longitudinal_spacing_s_mm": 150.0
    }
  },
  "checks_summary": {
    "PASS": 81,
    "FAIL": 0,
    "NOT_EVALUATED": 2,
    "UNVERIFIED_RULE_BLOCKED": 0
  },
  "limitations": ["...", "Finalization scope: ...", "Effective-depth conflict: ..."],
  "warnings": []
}
```

خروجیِ JSON را می‌توانید ذخیره کنید و فیلدهای آن را بخوانید. خودِ BeamGenius **هیچ فایلِ خروجی نمی‌سازد**؛ گزارش فقط روی ترمینال چاپ می‌شود و «ذخیره‌کردنِ گزارش» یعنی هدایت (redirect) خروجیِ ترمینال به یک فایل در **دستگاهِ کاریِ جاری**؛ نام‌هایِ `design_report.txt` و `design_report.json` در این بخش فقط نام‌هایِ خودِ شما هستند، نه فایل‌هایی که موتور می‌سازد. گزارشِ متنی UTF-8 است (Φ = بایت‌های `CE A6`) و خروجیِ `--json` کاملاً ASCII است (Φ = `\u03a6`)، پس گارچ نمی‌شود. روشِ **تأییدشده‌ی بایت‌به‌بایت در Windows PowerShell ۵٫۱** (همان روشِ Quick-startِ README و اسکریپت `run_beamgenius.bat`)، هدایتِ سطحِ دستور با `cmd /c` است: خروجیِ UTF-8 تمیز، **بدون BOM** و با انتقالِ exit code؛ در مقابل، عملگرِ `>`ِ خودِ PowerShell ۵٫۱ فایلِ UTF-16LE می‌سازد (نه UTF-8). دستورهایِ `cmd /c`ِ پایینِ این بخش همان دستورهایِ تأییدشده‌ی Quick-startِ README هستند و مستقیماً قابلِ کپی‌اند؛ توجّهِ زیر توضیح می‌دهد که چرا نباید از `>` یا `Out-File`ِ خودِ PowerShell ۵٫۱ استفاده کنید.

```powershell
# ذخیره‌یِ گزارشِ متنی (مثالِ ۲؛ فایل در دستگاهِ کاریِ جاری ساخته می‌شود)
cmd /c "python -m beamgenius.cli --bw 400 --h 500 --d 435 --clear-cover 40 --stirrup-dia 10 --fc 35 --fy 400 --mu 150000000 --vu 150000 --aggregate 20 --exposure NOT_EXPOSED --member-class BEAM --reinforcement-type LONGITUDINAL --anchorage-length 600 --support SIMPLE --stirrup-legs 2 --stirrup-spacing 150 --tie-dia 10 --tie-clear-spacing 100 > design_report.txt"
# ذخیره‌یِ خروجیِ JSON (مثالِ ۲؛ همان دستور با --json)
cmd /c "python -m beamgenius.cli --json --bw 400 --h 500 --d 435 --clear-cover 40 --stirrup-dia 10 --fc 35 --fy 400 --mu 150000000 --vu 150000 --aggregate 20 --exposure NOT_EXPOSED --member-class BEAM --reinforcement-type LONGITUDINAL --anchorage-length 600 --support SIMPLE --stirrup-legs 2 --stirrup-spacing 150 --tie-dia 10 --tie-clear-spacing 100 > design_report.json"
```

توجه: `>`ِ `cmd` بایت‌هایِ خامِ UTF-8ِ خروجیِ فرآیند را مستقیماً در فایل می‌کوبد و `cmd /c` کدِ خروجیِ درونی را انتقال می‌دهد (`0` = `PASS` و قابلِ نهایی‌سازی؛ در غیرِ این‌صورت `1`؛ فایل در دستگاهِ کاریِ جاری ساخته می‌شود). **استفاده نکنید** از عملگرِ `>`ِ خودِ PowerShell ۵٫۱ (فایلِ UTF-16LE می‌سازد، نه UTF-8؛ علامت Φ مانند `5Φ16` گارچ/mojibake می‌شود) یا از `| Out-File -Encoding utf8` (خروجی را اول با کُدپیجِ کنسول دیکد می‌کند؛ BOM + گارچ — تأییدشده‌ی بایت‌به‌بایت، ۲۰۲۶-۱۱-۲۷). برای نمایشِ رویِ ترمینالِ PowerShell پیش‌تر `chcp 65001` را اجرا کنید یا از `run_beamgenius.bat` استفاده کنید که `chcp 65001` و `PYTHONUTF8=1` را تنظیم می‌کند (مسیرِ `D:\BeamGenius\project` در آن سخت‌کد شده است).

در نمونه‌ی فوق، بخش‌های بزرگ (`check_verdict_reason`، `as_design`، `candidates`، `compliant_candidate_count`، `selection_rationale`، `anchorage_evidence`، `per_candidate_checks`، `development_length_steps`، `flexural_extension`، `diagnostics`) برای خلاصه‌بودن حذف شده‌اند؛ کلیدهای آورده‌شده با خروجیِ واقعی هم‌خوانی دارند و رشته‌های «...» فقط به‌جای متنِ کاملِ مربوطه‌اند.

---

## محدودیت‌های شناخته‌شده

BeamGenius V1 در محدوده‌ای اعلام‌شده از قوانین کار می‌کند؛ برخی قوانین همچنان قفل (blocked) مانده‌اند. این مواردِ محدودیتِ محدوده‌ی V1 هستند، نه خطا؛ و در خروجی گزارش می‌شوند تا تفسیرِ وضعیتِ غلط نشود.

### محدودیت‌ها در V1:

| مورد | وضعیت | دلیل |
|---|---|---|
| تأییدِ طولِ توسعه (Development Length) | **PARTIAL** | قوانینِ طولِ توسعه‌ی کششی (بندِ ۹‌۲۱‌۳، قوانینِ `BG-DEV-LENGTH-*` / `BG-DEV-*`) پیاده‌سازی و قابل‌اجرا هستند؛ مواردِ خارج از این قوانین (برشِ میله، ادامه‌ی میله در ناحیه‌ی مومنتِ منفی، تیه‌های پوسته‌ای، شاخه‌ی ψ_r فولادِ فشاری) همچنان قفل‌شده‌اند (sentinelِ `BG-DEV-LENGTH-PENDING`). |
| انکدری/برشِ میله (Cutoff & anchorage) | **BLOCKED** | در V1 فقط شاخه‌ی تکیه‌گاهِ بندِ ۹‌۱۱‌۶‌۳‌۳ (مقایسه‌ی طولِ توسعه در تکیه‌گاه) با قاعده‌ی `BG-ANCH-SUPPORT-001` تأیید و قابل‌اجرا است — فقط اگر ورودی‌های انکدری داده شوند؛ شاخه‌ی نقطه‌ی خمِ همین بند در V1 سیم‌کشی نشده است (مدل ورودی‌ای برای تعیینِ نقطه‌ی خم ندارد). مواردِ دیگرِ انکدری همچنان قفل‌شده‌اند: ادامه‌ی میله در رویه‌ی تکیه‌گاه (بندهای «۹‌۱۱‌۶‌۳‌۱ / ۹‌۱۱‌۶‌۳‌۲»)، برش در ناحیه‌ی کششی (بندِ ۹‌۱۱‌۶‌۲‌۵)، سیستمِ جانبیِ اصلی (بندِ ۹‌۱۱‌۶‌۳‌۲، جمله‌ی سوم)، هوکِ استاندارد (بندهای «۹‌۱۱‌۶‌۳‌۳ (escape) / ۹‌۲۱‌۳‌۳») و انکدریِ مکانیکی (بندهای «۹‌۲۱‌۳‌۵‌۱ / ۹‌۱۱‌۶‌۳‌۳ (escape)»). |
| تیه‌های پوسته‌ای (skin reinforcement) | **BLOCKED** | در محدوده‌ی sentinelِ `BG-DEV-LENGTH-PENDING`؛ در V1 مدل‌سازی نشده است. |
| طرح‌های چندلایه و بسته (bundled) | **BLOCKED** | موتور فقط یک لایه‌ی افقی از میله‌های بدون‌بسته (unbundled) را مدل‌سازی می‌کند: طرحِ چندلایه با `LAYOUT_MULTIPLE_LAYERS_UNSUPPORTED` و طرحِ بسته (bundled) با `LAYOUT_BUNDLED_UNSUPPORTED` قفل می‌شود — برای هر ترکیبِ قطر. |
| تیه‌های چرخشی (torsion) | **BLOCKED** | طراحیِ ترکیبیِ برش/تیه‌ی چرخشی در V1 پیاده‌سازی نشده است (sentinelِ `BG-TORSION-PENDING`). |

### محدودیت در جزئیات بتن:

| مورد | وضعیت | دلیل |
|---|---|---|
| بتن در معرضِ هوا/تماس با زمین (air/earth) | **PARTIAL** | قوانینِ طراحیِ پوشش برای این محیط پیاده‌شده‌اند (حداقل پوششِ ۵۰ میلی‌متر، بندِ ۹‌۴‌۹‌۵‌۱، جدولِ ۹‌۴‌۶)، اما محاسباتِ مکانیزم‌های دوام/حفاظت بتن (کربناسیون، نفوذ کلراید و...) در V1 وجود ندارد. |
| بتن در محیطِ خوردگی/خاص | **BLOCKED** | پوشش برای محیط‌های خوردگی/غیرمعمولی (پوسته‌ی ۹‌پ۱) هنوز منبعِ مستقلِ تأییدشده ندارد و قفل است. |
| بتن مسلط با فیبر (Fiber-reinforced) | **BLOCKED** | بتنِ تقویت‌شده با فیبر در V1 بررسی نشده است (فیلدِ `is_steel_fiber_normal_rc` پیش‌فرض `False` است). |
| فولاد فشاری (دوفولادی / doubly reinforced) | **BLOCKED** | تیرهای دو فولادی (کششی + فشاری) در V1 قابلِ بررسی نیستند؛ قوانینِ ظرفیتِ خمشیِ دوفولادی قفل‌شده‌اند. |
| تیرهای L/T و فلنج‌دار (flanged) | **BLOCKED** | مقاطعِ فلنج‌دار (T/L) در V1 مدل‌سازی نشده‌اند (فلنج در محاسباتِ خمشی لحاظ نمی‌شود). |

این محدودیت‌ها در خروجیِ BeamGenius گزارش می‌شوند: وقتی قاعده‌ی قفل‌شده‌ای درگیر باشد، فیلدِ `overall_status` مقدارِ `UNVERIFIED_RULE_BLOCKED` دارد، همراه با `finalization.blockers` و `limitations`؛ و نباید به‌عنوانِ خطا تفسیر شوند. برای مواردِ قفل‌شده، مراجعه به یک مهندسِ مورداعتماد و استناد به منبعِ دقیق توصیه می‌شود.

### محدودیت‌های گزارش (بخش `LIMITATIONS`)

دو محدودیتِ گزارش در هر خروجی گزارش می‌شود تا تفسیرِ وضعیت غلط نشود:

| محدودیت | شرایط ظهور | پیام |
|---|---|---|
| **Finalization scope** | فقط در طرح `FINAL` (و خارج از حالت check) | `is_finalizable=True` یعنی نهایی‌سازیِ قوانینِ مدل‌شده در محدوده‌ی اعلام‌شده است، **نه تأیید آماده‌به‌ساختن**. `constructability_verified` همیشه `False` است؛ بررسی‌های `NOT_EVALUATED` یعنی ارزیابی نشده (به‌خاطر نبودِ ورودیِ لازم، کاربردنداشتن به این طرح، یا خارج‌بودن از محدوده‌ی V1) و هرگز به‌معنای «عبور» نیستند؛ تأییدِ اتصال فقط برای بند ۹‑۱۱‑۶‑۳‑۳ است. تصمیم آماده‌به‌ساختن با مهندس است. |
| **Effective-depth conflict** | وقتی عمقِ فرضیِ ورودی با عمقِ حقیقیِ کاندیدِ توصیه‌شده یکی نباشد | `As,req` با عمقِ ورودی و بررسی‌های ظرفیت/حداقل فولادِ کاندید با عمقِ حقیقی محاسبه شده‌اند؛ ممکن است دو محاسبه از عمق‌های متفاوت استفاده کنند. قبل از نهایی‌کردن، مغایره را برطرف کنید. |

> در هر دو حالت، مقدارهای واقعی از خودِ نتیجه خوانده می‌شود (نه ثابت‌شده)؛ و
> محدودیت Effective-depth conflict تنها زمانی چاپ می‌شود که تشخیص
> `CONFLICTING_DESIGN_ASSUMPTION_VS_CANDIDATE_GEOMETRY` (شدت WARNING) در بخش
> `DIAGNOSTICS` وجود داشته باشد. این تشخیصِ WARNING در شمارش `warnings`
> (که فقط مقادیر غیرمختص را می‌شمارد) حساب **نمی‌شود**، پس `Warnings` می‌تواند
> `0` باشد حتی با وجودِ این تشخیص.

---

## جمع‌بندی وضعیت

یک طراحی معتبر یعنی:

1. همه‌ی بررسی‌هایِ الزامیِ ارزیابی‌شده «PASS»ند (بررسی‌هایِ اختیاریِ درخواست‌نشده می‌توانند «NOT_EVALUATED» بمانند).
2. هیچ شرطِ **قفل‌کننده**‌ای فعال نیست؛ به‌دقت: قفل‌هایِ محدوده‌ی `DESIGN` و **هر** شرطِ `BLOCKED` در **هر دو** محدوده (از جمله `ENUMERATION`) نهایی‌سازی را قفل می‌کنند، اما یک `FAILURE` در محدوده‌ی `ENUMERATION` که به یک کاندیدایِ **ردشده** تعلق دارد، در `finalization.blockers` گزارش می‌شود و به‌تنهایی نهایی‌سازیِ کاندیدایِ انتخاب‌شده را مسدود نمی‌کند (به‌همین‌دلیل فهرستِ `blockers` می‌تواند حتی در وضعیتِ `FINAL` خالی نباشد). بنابراین `is_finalizable=True` و وضعیتِ پیشنهاد `FINAL` است (نهایی‌سازیِ نرم‌افزاری، **نه** تأییدِ آماده‌به‌ساختن).
3. کاندیدِ توصیه‌شده بر اساس قاعده‌ی تصویب‌شده‌ی پروژه‌ای BG-PROJ-SEL-001 انتخاب شده است (ترتیبِ قطعی: کمینه‌ی مازادِ مساحتِ فولاد، سپس تعدادِ میله، سپس حاشیه‌ی ظرفیت، سپس قطرِ واحد، سپس پیچیدگیِ طرح، و در پایان معیارِ قطعیِ تساوی‌شکنی)؛ جستجو **حدّدار** است و **جامع** نیست و حاشیه‌ها و محدودیت‌ها همراهِ پیشنهاد گزارش شده‌اند. تصمیمِ نهایی با مهندس است.

یک طراحیِ «پیشنهادی» یا «ناتمام» یعنی:

1. حداقل یک بررسیِ الزامیِ **کاندیدایِ انتخاب‌شده یا محدوده‌ی `DESIGN`** «FAIL» است (توجه: «FAIL» در یک کاندیدایِ ردشده‌ی `ENUMERATION` به‌تنهایی این حالت را نمی‌سازد؛ آن فقط در `finalization.blockers` گزارش می‌شود)، یا قاعده‌ای قفل‌شده / ورودیِ گمشده قضاوت را مانع کرده است (`UNVERIFIED_RULE_BLOCKED`).
2. نهایی‌سازی کامل نشده است (`is_finalizable=False`) و وضعیتِ پیشنهاد `PROVISIONAL` است — یک پیشنهادِ طراحیِ کششی، نه طراحیِ نهایی‌شده یا قابل‌ساختن (`construction_readiness=NOT_ESTABLISHED`).

BeamGenius V1 شما را به نقاط مهم هدایت می‌کند، اما نهایی‌سازی را به خودتان می‌گذارد.

---

## پشتیبانی و منابع

- منبع اصلی: *Reinforced Concrete Structures, Vol. 1* — Davood Mostofinejad
- قوانین کد ملی: *Mabhas 9* — قانون ملی ساختمان ایران
- سند فنی (technical): `docs/` در محل نصب BeamGenius
- مثال‌ها و تست‌ها: دو محورِ «Showcase» و «Testing» در محلِ نصب

---

**آخرین به‌روزرسانی:** ۲۷ نوامبر ۲۰۲۶ (نسخه ۱؛ schema ۱.۱۲ — اصلاحِ توضیح‌هایِ مستندات؛ بدونِ تغییرِ رفتارِ محاسباتی)