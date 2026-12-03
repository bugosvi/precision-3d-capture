# הזמנה ב-JLCPCB

**המסלול שנבחר עכשיו: לוחות ריקים בלבד — בלי הרכבה.**  
כל הרכיבים (כולל QFN של ה־TMC2209) מלחימים בעצמכם.

חבילה מוכנה: **[`pcb-only/`](pcb-only/README.md)**

| קובץ להעלאה | תפקיד |
|---|---|
| `pcb-only/scanner-hat-gerbers.zip` | HAT — 4 שכבות, 85×56, ENIG, כמות 5, **בלי PCBA** |
| `pcb-only/ring-light-gerbers.zip` | טבעת — 2 שכבות, 54×54, בלי SMT |

| קובץ לקנייה / הלחמה | תפקיד |
|---|---|
| `pcb-only/parts-kit-scanner-hat-all.csv` | קיט מלא ל־HAT (כולל U3/U4 `C2150710`) |
| `pcb-only/parts-kit-ring-light-all.csv` | Nichia + מחברי PH |
| `pcb-only/scanner-hat-cpl-hand.csv` | מיקומים להלחמת ה־HAT |
| `pcb-only/ring-light-cpl-all.csv` | מיקומים לטבעת |

---

## מסלול א׳ — עם SMT במפעל (אופציונלי)

אם בעתיד תרצו הרכבה במפעל: `scanner-hat-bom.csv` + `scanner-hat-cpl.csv` + Gerber, ופיצול ב־[`PATH-A-SPLIT.txt`](PATH-A-SPLIT.txt).

## תחליפים

| רכיב | בתוכנית | בקבצים |
|---|---|---|
| C7 | T520 330u 10V | `C134173` 330u **6.3V** |
| L1 | SRP1038C-150M | `C151872` MWSA1004S-150MT |
| J1 | 5.5/2.1 5A | `C381116` DC-005-5A-**2.0** |

```bash
python3 tools/jlcpcb_export.py
```
