# סורק תלת-ממד ביתי בפוטוגרמטריה

כל מה שצריך כדי לבנות סורק תלת-ממד אוטומטי בסגנון OpenScan: לוחות האלקטרוניקה, החלקים להדפסה, רשימת קניות, מדריך בנייה והתוכנה.

הסורק מסובב את החפץ על שולחן, מזיז מצלמה על קשת סביבו, ומצלם עשרות עד מאות תמונות בתאורה אחידה. מהתמונות בונים מודל תלת-ממדי בתוכנת פוטוגרמטריה.

| | |
|---|---|
| ![Scanner HAT](docs/board/scanner-hat-3d.png) | ![המארז על בסיס ה-Midi](docs/mechanical/scanner-base-midi.png) |

## ממה הסורק בנוי

| חלק | מה זה | איפה במאגר |
|---|---|---|
| Raspberry Pi 4 | המחשב של הסורק | קונים ([רשימת קניות](docs/shopping-list.md)) |
| **Scanner HAT** | לוח שיושב על ה-Pi: כניסת 12V, ממיר 5V שמזין את ה-Pi, שני דרייברי מנוע שקטים (TMC2209), דרייבר לדים בלי הבהוב, כניסות למתגי קצה | `hardware/scanner-hat/` (KiCad 9); הזמנת JLCPCB ב-`fab/jlcpcb/` |
| **Ring light** | טבעת של 12 לדים בנאמנות צבע גבוהה סביב העדשה, בשתי קבוצות נפרדות | `hardware/ring-light/` (KiCad 9); הזמנת JLCPCB ב-`fab/jlcpcb/` |
| מצלמה | Arducam IMX519, 16MP | קונים |
| מכניקה מודפסת | **OpenScan Midi V2.4** (חפצים עד כ-15 ס"מ), עם שלושה חלקים שתוכננו כאן: מארז לאלקטרוניקה ומסכת מקטב | `mechanical/` |
| שני מנועי NEMA17, ספק 12V, ברגים, כבלים | | קונים |
| תוכנה | [OpenScan3](https://github.com/OpenScan-org/OpenScan3), עם הגדרות ל-HAT שלנו | `software/` |

## מאיפה מתחילים

קוראים לפי הסדר הזה:

1. **[רשימת קניות](docs/shopping-list.md)** – הלוחות, הרכיבים הראשיים, מה להזמין מ-AliExpress, ברגים וכלים.
2. **[מה מדפיסים](mechanical/README.md)** – רשימת קובצי ה-STL והגדרות ההדפסה.
3. **[מדריך בנייה](docs/build-guide.md)** – הלחמות, בדיקת האלקטרוניקה על השולחן, הרכבה.
4. **[תוכנה](docs/software.md)** – התקנת OpenScan3, התאמה ל-HAT, כיול, ותוכנות למחשב.
5. [הערות תכנון](docs/design-notes.md) – למי שרוצה להבין או לשנות את האלקטרוניקה: חישובים, מיפוי פינים, ה-Layout.

## מצב הפרויקט

**הגרסה שנבחרה: Midi.** המסמכים כתובים ל-Midi. הקבצים של ה-Mini (חלקים להדפסה והגדרות) נשארו במאגר כחלופה, ולא צריך אותם לבנייה.

**זה תכנון שלם על הנייר, ושום דבר ממנו עוד לא נבנה.** אף לוח לא יוצר, אף חלק לא הודפס, והתוכנה לא רצה על החומרה הזו.

מה נבדק, והכול במחשב בלבד:

- שתי הסכמות עוברות ERC ושני הלוחות עוברים DRC של KiCad 9, בלי שגיאות ובלי אזהרות.
- החלקים המודפסים שתוכננו כאן נבדקו במודל מול ה-Pi 4, שני הלוחות והחלקים של OpenScan: 41 בדיקות התאמה, כולן עוברות ([הפירוט](docs/mechanical/checks.txt)).
- קובצי ההגדרות של OpenScan3 תואמים את מבנה הנתונים שלה.

מה פתוח, לפי סדר החשיבות:

1. **אישור בתצוגת JLCPCB לפני תשלום.** חבילת ההזמנה מוכנה ב-[`fab/jlcpcb/`](fab/jlcpcb/README.md) (Gerber + BOM + CPL עם LCSC). עדיין צריך לאשר כיוונים בתצוגה שלהם, ואת התחליפים שסומנו שם (C7, L1, J1). הלדים של Nichia לא במלאי — קונים בנפרד.
2. **מעבר של אדם על הניתוב.** רוב קווי האותות ב-HAT נותבו אוטומטית. ה-footprints של שקע ה-12V, הסליל והלד צריכים השוואה לרכיבים שנקנים בפועל. ראה [לפני שמזמינים](docs/design-notes.md#לפני-שמזמינים).
3. **גובה הערימה.** המרווח בין ה-Pi ל-HAT תלוי במגביה שנקנה. מודדים אותו לפני שמדפיסים את כיסוי האלקטרוניקה.
4. **כבל המצלמה** עובר בין הלוחות וצריך להסיט אותו מעט ליד אחד העמודים. לא נוסה.
5. **אורכי הכבלים** (מצלמה, טבעת) הם הערכה, לא מדידה.
6. **כיווני המנועים** בקובצי ההגדרות הם ניחוש, ומתקנים אותם בהפעלה הראשונה.
7. **רישיון החלקים של OpenScan.** קובצי ה-STL שב-`mechanical/openscan/` הועתקו מהמאגר של OpenScan, שאין בו קובץ רישיון. כל עוד המאגר הזה פרטי ולשימוש עצמי זה סביר; לפני שמשתפים אותו, לקרוא את [ההערה שם](mechanical/openscan/README.md).
8. **Homing בלי מתג (StallGuard)** דורש סקריפט שעוד לא נכתב. עד אז עובדים עם מתג קצה רגיל.

## מבנה המאגר

```
docs/shopping-list.md     רשימת קניות
docs/build-guide.md       מדריך בנייה
docs/software.md          תוכנה: התקנה, הגדרות, כיול
docs/design-notes.md      הערות תכנון של האלקטרוניקה
docs/schematic/           הסכמות כ-PDF וכ-PNG
docs/board/               תמונות של הלוחות ו-PDF של כל שכבה
docs/bom/                 רשימות רכיבים של הלוחות (CSV)
docs/netlist/             רשימת החיבורים בטקסט
docs/mechanical/          תמונות של המכניקה ותוצאות בדיקות ההתאמה

hardware/scanner-hat/     פרויקט KiCad של ה-HAT
hardware/ring-light/      פרויקט KiCad של הטבעת
hardware/lib/             סמלים, footprint ומודלים שאין בספריות של KiCad
fab/                      קובצי ייצור: Gerber, קדיחה, מיקומים, STEP
fab/jlcpcb/               חבילת הזמנה ל-JLCPCB: Gerber + BOM/CPL עם LCSC

mechanical/print/         החלקים שתוכננו כאן, STL בכיוון ההדפסה
mechanical/step/          אותם חלקים כ-STEP, ומודל הרכבה של המארז
mechanical/openscan/      חלקי OpenScan שצריך להדפיס
mechanical/polarizer-foil-template.pdf   שבלונת חיתוך ליריעת המקטב, 1:1

software/setup-pi.sh      סקריפט התקנה שמריצים על ה-Pi
software/openscan3/       הגדרות המכשיר ל-OpenScan3, ל-Mini ול-Midi

tools/                    הסקריפטים שמייצרים את הלוחות ואת החלקים
```

## פתיחת הקבצים

- **לוחות:** KiCad 9. פותחים את `hardware/scanner-hat/scanner-hat.kicad_pro` או את `hardware/ring-light/ring-light.kicad_pro`. לתצוגה תלת-ממדית: Alt+3 בעורך הלוח.
- **חלקים להדפסה:** קובצי ה-STL נפתחים בכל slicer. קובצי ה-STEP נפתחים ב-Fusion 360, FreeCAD או Onshape.

## יצירה מחדש של הקבצים

הסכמות, הלוחות והחלקים המודפסים נכתבים על ידי סקריפטים ב-Python ולא שורטטו ביד. אין צורך להריץ אותם כדי לבנות את הסורק; הם נדרשים רק כדי לשנות את התכנון.

### לוחות

```bash
python3 tools/build.py                  # כותב מחדש את הסכמות
python3 tools/build.py --check          # בנוסף: ERC, בדיקת footprints, PDF / PNG / BOM / netlist
python3 tools/build.py --pcb            # בנוסף: בונה את הלוחות, ממלא שטחי נחושת, DRC, תמונות ו-PDF שכבות
python3 tools/build.py --pcb --fab      # בנוסף: Gerber, קדיחה, מיקומים ו-STEP אל fab/
python3 tools/build.py --pcb --route    # מריץ מחדש את ה-autorouter של ה-HAT לפני הבנייה
python3 tools/jlcpcb_export.py          # BOM/CPL עם LCSC + העתקת Gerber אל fab/jlcpcb/
```

מה צריך להיות מותקן:

- `--check`: `kicad-cli` (חלק מ-KiCad 9) ו-`pdftoppm` (חבילת poppler-utils).
- `--pcb`: בנוסף מודול ה-Python `pcbnew` שמגיע עם KiCad.
- `--route`: בנוסף Java 25 ו-[Freerouting](https://github.com/freerouting/freerouting) 2.6.0. המיקום של קובץ ה-jar נקבע במשתנה `FREEROUTING_JAR` (פרטים בראש `tools/pcbgen/autoroute.py`).

הפקודה מסתיימת בקוד שגיאה אם ה-ERC או ה-DRC מדווחים על משהו. `--route` נדרש רק אחרי שינוי במיקום הרכיבים או במסלולים שצוירו ביד ב-`tools/pcb_hat.py`.

אם ספריות KiCad לא מותקנות ב-`/usr/share/kicad`, מגדירים את `KICAD9_SYMBOL_DIR` ואת `KICAD9_FOOTPRINT_DIR`.

שים לב: הסקריפט דורס עריכות שנעשו ביד ב-KiCad, גם בסכמה וגם בלוח.

### מכניקה

```bash
pip install -r tools/requirements-mech.txt
python3 tools/fetch_openscan.py     # פעם אחת: מוריד את מודלי ה-STEP של OpenScan לבדיקות ההתאמה
python3 tools/build_mech.py         # בונה, בודק, ומייצא STL / STEP / תמונות
```

המידות נמצאות ב-`tools/mech/layout.py`. הסקריפט נכשל אם אחת מבדיקות ההתאמה נכשלת.

## מקורות

- המכניקה ורעיון הסורק: [OpenScan](https://openscan.eu), [OpenScan-Design](https://github.com/OpenScan-org/OpenScan-Design).
- הקושחה: [OpenScan3](https://github.com/OpenScan-org/OpenScan3), GPL-3.0.
