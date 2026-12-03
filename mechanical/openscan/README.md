# חלקי OpenScan (לא שלי)

הקבצים בתיקייה הזאת הם העתק של קובצי STL מתוך [OpenScan-Design](https://github.com/OpenScan-org/OpenScan-Design), התכנון המכני של OpenScan Mini V2.4 ו-Midi V2.4. לא תכננתי אותם ולא שיניתי אותם.

- מקור: `https://github.com/OpenScan-org/OpenScan-Design`
- commit: `97ad6fa477382877efcc01d277b37c3bbeb0dcef` (13 באוגוסט 2026)
- שינוי יחיד: שמות הקבצים. הוסר " (Meshed)" והתיקיות קיבלו שמות קצרים. התוכן זהה בית לבית.

## רישיון – לקרוא לפני שמשתפים

במאגר של OpenScan-Design **אין קובץ רישיון**, וגם GitHub מדווח שאין לו רישיון. המשמעות המשפטית של זה: כל הזכויות שמורות ליוצרים, גם אם הקבצים פתוחים לקריאה ולהדפסה לשימוש עצמי. לכן:

- המאגר הזה פרטי, והקבצים נמצאים כאן כדי שיהיה לך הכול במקום אחד לבנייה אישית.
- אם המאגר יהפוך לציבורי או יועבר למישהו אחר, צריך למחוק את התיקייה `mechanical/openscan/` ולהפנות למקור, או לקבל אישור מ-OpenScan (info@openscan.eu).
- הסקריפט `tools/fetch_openscan.py --copy-stl` מוריד את אותם קבצים מהמקור ומשחזר את התיקייה, כך שאפשר למחוק אותה בלי לאבד דבר.

## מה יש כאן

| תיקייה | מקור ב-OpenScan-Design | תוכן |
|---|---|---|
| `mini/` | `files/Mini/V2.4/STL` | בסיס, רוטור (שלם, בשני חלקים, בשלושה חלקים), גלגל שיניים בשלושה מרווחים |
| `midi/` | `files/Midi/V2.4/STL` | אותו דבר במידות Midi |
| `imaging-unit/` | `files/Imaging-Unit/STL` | יחידת הצילום: חלקים 1, 2, 3, 4, 6 |
| `turntables-mini/` | `files/turntables/Mini_and_Classic/STL` | משטחי הנחה לחפצים בקטרים שונים |
| `turntables-midi/` | `files/turntables/Midi/STL` | אותו דבר ל-Midi |

מה לא הועתק, ולמה:

- `4-electronics-cover`, `5-base-cover`: מתאימים ל-shield של OpenScan. במקומם מדפיסים את `mechanical/print/base-cover-*.stl` ואת `electronics-cover.stl`.
- `5-Light-Polarizer`: מקטב את כל הלדים. במקומו מדפיסים את `mechanical/print/light-polarizer-mask.stl`.
- כיפות התאורה (`optional-*-dome`) ושבלונת החיתוך: אופציונליים, נמצאים במקור.

רשימת ההדפסה המלאה, עם כמויות והגדרות: [mechanical/README.md](../README.md).
