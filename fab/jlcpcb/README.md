# הזמנה ב-JLCPCB

שני מסלולים. הקבצים נוצרים ב-`python3 tools/jlcpcb_export.py`.

| | מסלול א׳ — SMT במפעל (מומלץ) | מסלול ב׳ — לוח ריק |
|---|---|---|
| HAT | Gerber + BOM + CPL; JLCPCB מרכיבים את כל ה-SMD כולל TMC2209 QFN | רק Gerber; קונים הכול מ-`parts-kit-*-all.csv` |
| טבעת | רק Gerber (לדים לא במלאי) | אותו דבר |
| בצד | מחברי HAT + לדים/מחברי טבעת | כל הרכיבים |

פיצול מסלול א׳ במלל: [`PATH-A-SPLIT.txt`](PATH-A-SPLIT.txt).

---

## מסלול א׳ — הרכבת SMD ב-JLCPCB

### Scanner HAT

| קובץ | תפקיד |
|---|---|
| `scanner-hat-gerbers.zip` | ייצור הלוח |
| `scanner-hat-bom.csv` | BOM להרכבה — **כולל** U3/U4 `C2150710` (TMC2209 QFN) |
| `scanner-hat-cpl.csv` | מיקומים (צד עליון) |

הגדרות: 4 שכבות, 85×56 מ"מ, 1.6 מ"מ, **ENIG**, Economic PCBA, צד עליון בלבד. כמות לוחות 5, הרכבה 2+.

אחרי העלאה: לאשר כיווני U3/U4, U1, L1, C1, D3; Extended; X-ray לשני ה-TMC.

### מה קונים בצד (אחרי SMT)

| קובץ | תוכן |
|---|---|
| `parts-kit-scanner-hat.csv` | מחברים through-hole J1–J10 בלבד |
| `parts-kit-ring-light.csv` | 12× Nichia NF2W757G-F1 + 2× PH (C160353) |
| `ring-light-gerbers.zip` | לוח טבעת ריק |
| `ring-light-cpl-all.csv` | מיקומים להלחמת הטבעת |

### Ring light

רק `ring-light-gerbers.zip` — 2 שכבות, 54×54, ENIG או HASL, בלי SMT.

---

## מסלול ב׳ — לוחות ריקים + קיט מלא

| קובץ | תוכן |
|---|---|
| `*-gerbers.zip` | שני הלוחות, בלי PCBA |
| `parts-kit-scanner-hat-all.csv` | כל רכיבי ה-HAT (SMD + מחברים) |
| `parts-kit-ring-light-all.csv` | לדים + מחברי PH |

---

## תחליפים

| רכיב | בתוכנית | בקבצים |
|---|---|---|
| C7 | T520 330u 10V | `C134173` 330u **6.3V** |
| L1 | SRP1038C-150M | `C151872` MWSA1004S-150MT |
| J1 | 5.5/2.1 5A | `C381116` DC-005-5A-**2.0** (בצד, לא בהרכבה) |

## יצירה מחדש

```bash
python3 tools/jlcpcb_export.py
```
