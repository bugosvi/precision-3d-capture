# סורק תלת-ממד ביתי – אלקטרוניקה

תכנון האלקטרוניקה לסורק פוטוגרמטריה אוטומטי בסגנון OpenScan: לוח HAT ל-Raspberry Pi 4 ולוח טבעת תאורה, כפרויקטי KiCad 9. התוכנה שמריצה את הסורק היא [OpenScan3](https://github.com/OpenScan-org/OpenScan3).

**מצב: rev A, סכמה בלבד.** אין עדיין Layout, והלוח לא נבנה ולא נבדק. השלב הבא אחרי שתעבור על הסכמה הוא תכנון ה-PCB.

## מה יש כאן

| לוח | מה הוא עושה |
|---|---|
| **Scanner HAT** (`hardware/scanner-hat/`) | כניסת 12V עם הגנות, ממיר 5V/5A שמזין את ה-Pi, שני דרייברי TMC2209 שקטים (UART + StallGuard), ארבעה בולעי זרם אנלוגיים ללדים (בלי PWM על הלדים, אפס הבהוב), כניסות endstop וטריגר מבודד למצלמה |
| **Ring light** (`hardware/ring-light/`) | 12 לדים Nichia Optisolis (5000K, CRI מעל 95) בארבע מחרוזות, בשתי קבוצות שנשלטות בנפרד |

![גיליון הדרייברים](docs/schematic/scanner-hat-4.png)

## איפה מה

```
hardware/scanner-hat/   פרויקט KiCad של ה-HAT (גיליון ראשי + power, rpi, motors, lights)
hardware/ring-light/    פרויקט KiCad של הטבעת
hardware/lib/           סמלים לרכיבים שאין בספריות של KiCad
docs/design-notes.md    הסבר על כל בלוק, חישובים, מיפוי פינים, נושאים פתוחים
docs/schematic/         הסכמות כ-PDF וכ-PNG
docs/bom/               רשימות רכיבים (CSV)
docs/netlist/           רשימת החיבורים בטקסט, רשת בכל שורה
config/openscan3/       קונפיגורציית מכשיר ל-OpenScan3
tools/                  הסקריפטים שמייצרים את הסכמה
```

כדאי להתחיל מ-[docs/design-notes.md](docs/design-notes.md) ומה-[PDF של ה-HAT](docs/schematic/scanner-hat.pdf).

## פתיחה ב-KiCad

צריך KiCad 9. פותחים את `hardware/scanner-hat/scanner-hat.kicad_pro` או את `hardware/ring-light/ring-light.kicad_pro`. ספריית הסמלים של הפרויקט נטענת אוטומטית.

## יצירה מחדש ובדיקה

הסכמות נכתבות על ידי סקריפט Python (בלי תלויות מעבר לספרייה הסטנדרטית), שקורא את הסמלים מההתקנה של KiCad:

```bash
python3 tools/build.py            # כותב מחדש את hardware/
python3 tools/build.py --check    # בנוסף: ERC, בדיקת footprints, וייצוא PDF / PNG / BOM / netlist
```

`--check` דורש את `kicad-cli` (חלק מ-KiCad 9) ואת `pdftoppm` (חבילת poppler-utils), ומסתיים בקוד שגיאה אם ה-ERC מדווח על משהו או אם ל-footprint יש פדים שלא תואמים לפינים של הסמל.

אם ספריות KiCad לא מותקנות ב-`/usr/share/kicad`, מגדירים את `KICAD9_SYMBOL_DIR` ואת `KICAD9_FOOTPRINT_DIR`.

שים לב: הסקריפט דורס עריכות שנעשו ביד ב-KiCad.

## נושאים פתוחים

הרשימה המלאה ב-[design-notes.md](docs/design-notes.md#נושאים-פתוחים). העיקריים:

- בחירת המכניקה (Mini או Midi), שקובעת את קוטר הטבעת ואת מספר הצעדים בקונפיגורציה.
- ללד של Nichia עוד אין footprint.
- StallGuard דורש סקריפט קטן שמגדיר את הדרייברים דרך UART. עד אז עובדים עם מתג endstop רגיל.
- מספרי LCSC וזמינות רכיבים עוד לא נבדקו.
