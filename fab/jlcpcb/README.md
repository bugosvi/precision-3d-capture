# הזמנה ב-JLCPCB — הרכבה מלאה

**המסלול שנבחר: הרכבה מלאה במפעל** לשני הלוחות (כולל מחברים ו־QFN).

## Scanner HAT (הכול מורכב)

| קובץ | תפקיד |
|---|---|
| `scanner-hat-gerbers.zip` | ייצור |
| `scanner-hat-bom.csv` | BOM — כל ה־SMD + J1–J10 |
| `scanner-hat-cpl.csv` | מיקומים (כולל J3 בצד תחתון) |

הגדרות: 4 שכבות, 85×56 מ״מ, 1.6 מ״מ, **ENIG**, **הרכבה דו־צדדית** (J3 למטה), X-ray ל־U3/U4 (TMC2209 `C2150710`).

## Ring light (הרכבה מלאה + לדים מסופקים)

| קובץ | תפקיד |
|---|---|
| `ring-light-gerbers.zip` | ייצור |
| `ring-light-bom.csv` | BOM — D1–D12 Customer Supplied + J1/J2 |
| `ring-light-cpl.csv` | מיקומים (לדים למעלה, מחברים למטה) |

הגדרות: 2 שכבות, 54×54 מ״מ, ENIG, **דו־צדדי**.  
קנו `NF2W757G-F1` ×12+ (Mouser/Digi-Key) ושלחו ל־JLCPCB כ־customer supplied.

## תחליפים

| רכיב | בקבצים |
|---|---|
| C7 | `C134173` 330u **6.3V** |
| L1 | `C151872` |
| J1 (HAT) | `C381116` DC-005-5A-**2.0** |

חבילת PCB-only (בלי SMT) נשארה ב־[`pcb-only/`](pcb-only/README.md) לגיבוי.

```bash
python3 tools/jlcpcb_export.py
```
