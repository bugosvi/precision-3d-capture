# סורק תלת-ממד ביתי – אלקטרוניקה

תכנון האלקטרוניקה לסורק פוטוגרמטריה אוטומטי בסגנון OpenScan: לוח HAT ל-Raspberry Pi 4 ולוח טבעת תאורה, כפרויקטי KiCad 9. התוכנה שמריצה את הסורק היא [OpenScan3](https://github.com/OpenScan-org/OpenScan3).

**מצב: rev A – סכמה ו-Layout לשני הלוחות, כולל מודלים תלת-ממדיים וקובצי ייצור.** שני הלוחות עוברים ERC ו-DRC של KiCad בלי שגיאות ובלי אזהרות. אף לוח עוד לא יוצר ולא נבדק, והקבצים לא נפתחו בממשק הגרפי של KiCad אלא רק דרך כלי שורת הפקודה שלו. לפני הזמנה צריך לעבור על [רשימת הבדיקות](docs/design-notes.md#לפני-שמזמינים).

![Scanner HAT](docs/board/scanner-hat-3d.png)

## מה יש כאן

| לוח | מה הוא עושה | הלוח |
|---|---|---|
| **Scanner HAT** (`hardware/scanner-hat/`) | כניסת 12V עם הגנות, ממיר 5V/5A שמזין את ה-Pi, שני דרייברי TMC2209 שקטים (UART + StallGuard), ארבעה בולעי זרם אנלוגיים ללדים (בלי PWM על הלדים, אפס הבהוב), כניסות endstop וטריגר מבודד למצלמה | 85x56 מ"מ, 4 שכבות, 124 רכיבים, כולם בצד העליון מלבד שקע 40 הפינים |
| **Ring light** (`hardware/ring-light/`) | 12 לדים Nichia Optisolis (5000K, CRI מעל 95) בארבע מחרוזות, בשתי קבוצות שנשלטות בנפרד | 54x54 מ"מ, 2 שכבות, במידות של יחידת הצילום של OpenScan Mini / Midi |

| | |
|---|---|
| ![HAT מלמעלה](docs/board/scanner-hat-top.png) | ![טבעת התאורה](docs/board/ring-light-top.png) |

## איפה מה

```
hardware/scanner-hat/   פרויקט KiCad של ה-HAT: סכמה (5 גיליונות) ולוח
hardware/ring-light/    פרויקט KiCad של הטבעת: סכמה ולוח
hardware/lib/           סמלים, footprint ומודלים תלת-ממדיים לרכיבים שאין בספריות של KiCad
docs/design-notes.md    הסבר על כל בלוק, חישובים, מיפוי פינים, ה-Layout, התאמה מכנית, נושאים פתוחים
docs/schematic/         הסכמות כ-PDF וכ-PNG
docs/board/             תמונות של הלוחות ו-PDF של כל שכבה בנפרד
docs/bom/               רשימות רכיבים (CSV)
docs/netlist/           רשימת החיבורים בטקסט, רשת בכל שורה
fab/                    קובצי ייצור: Gerber + קדיחה (zip), קובץ מיקומים, מודל STEP של הלוח המורכב
config/openscan3/       קונפיגורציית מכשיר ל-OpenScan3
tools/                  הסקריפטים שמייצרים את הסכמות ואת הלוחות
```

כדאי להתחיל מ-[docs/design-notes.md](docs/design-notes.md), מה-[PDF של הסכמה](docs/schematic/scanner-hat.pdf) ומה-[PDF של שכבות הלוח](docs/board/scanner-hat-layers.pdf).

## מודלים תלת-ממדיים

- `fab/scanner-hat/scanner-hat.step` ו-`fab/ring-light/ring-light.step`: הלוח המורכב עם כל הרכיבים. נפתח ב-Fusion 360, FreeCAD, Onshape וכדומה, ומתאים לתכנון מארז.
- ב-KiCad: פותחים את קובץ ה-`.kicad_pcb` ולוחצים Alt+3.

לתשעה סוגי רכיבים אין מודל בספרייה של KiCad. ארבעה מוצגים עם מודל של מארז זהה בשם אחר, והלד, מחבר הטבעת, הנתיך, הסליל והטרימר מוצגים כגוף פשוט במידות החיצוניות מדף הנתונים. לתכנון מארז זה מספיק; לפרטים קטנים לא.

## פתיחה ב-KiCad

צריך KiCad 9. פותחים את `hardware/scanner-hat/scanner-hat.kicad_pro` או את `hardware/ring-light/ring-light.kicad_pro`. ספריות הפרויקט נטענות אוטומטית.

## יצירה מחדש ובדיקה

הסכמות והלוחות נכתבים על ידי סקריפטים ב-Python, ולא שורטטו ביד:

```bash
python3 tools/build.py                  # כותב מחדש את הסכמות
python3 tools/build.py --check          # בנוסף: ERC, בדיקת footprints, PDF / PNG / BOM / netlist
python3 tools/build.py --pcb            # בנוסף: בונה את הלוחות, ממלא שטחי נחושת, DRC, תמונות ו-PDF שכבות
python3 tools/build.py --pcb --fab      # בנוסף: Gerber, קדיחה, מיקומים ו-STEP אל fab/
python3 tools/build.py --pcb --route    # מריץ מחדש את ה-autorouter של ה-HAT לפני הבנייה
```

מה צריך להיות מותקן:

- `--check`: `kicad-cli` (חלק מ-KiCad 9) ו-`pdftoppm` (חבילת poppler-utils).
- `--pcb`: בנוסף מודול ה-Python `pcbnew` שמגיע עם KiCad.
- `--route`: בנוסף Java 25 ו-[Freerouting](https://github.com/freerouting/freerouting) 2.6.0. המיקום של קובץ ה-jar נקבע במשתנה `FREEROUTING_JAR` (פרטים בראש `tools/pcbgen/autoroute.py`). הריצה אורכת כשתי דקות.

הפקודה מסתיימת בקוד שגיאה אם ה-ERC או ה-DRC מדווחים על משהו, או אם ל-footprint יש פדים שלא תואמים לפינים של הסמל.

`--route` נדרש רק אחרי שינוי במיקום הרכיבים או במסלולים שצוירו ביד ב-`tools/pcb_hat.py`. התוצאה של ה-autorouter שמורה ב-`hardware/scanner-hat/autoroute.json` יחד עם חתימה של המיקום, והבנייה נעצרת עם הודעה אם השניים לא מתאימים.

אם ספריות KiCad לא מותקנות ב-`/usr/share/kicad`, מגדירים את `KICAD9_SYMBOL_DIR` ואת `KICAD9_FOOTPRINT_DIR`.

שים לב: הסקריפט דורס עריכות שנעשו ביד ב-KiCad, גם בסכמה וגם בלוח.

## נושאים פתוחים

הרשימה המלאה ב-[design-notes.md](docs/design-notes.md#נושאים-פתוחים). העיקריים:

- ה-HAT ארוך מ-HAT רגיל ומגיע מעל שקעי ה-USB וה-Ethernet של ה-Pi, ולכן הוא חייב לשבת על מגביה (riser) של 40 פינים. הגובה המדויק צריך מדידה.
- רוב קווי האותות ב-HAT נותבו על ידי autorouter. הם עוברים DRC, אבל אף אדם עוד לא עבר עליהם.
- ה-footprints של שקע ה-DC, הסליל והלד צריכים השוואה לרכיבים שיירכשו בפועל.
- מספרי LCSC וזמינות רכיבים עוד לא נבדקו.
- StallGuard דורש סקריפט קטן שמגדיר את הדרייברים דרך UART. עד אז עובדים עם מתג endstop רגיל.
