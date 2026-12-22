# vorbal-say-he

השמעת מספרים, ספרות וסכומים בעברית בשיחות Vorbal, מהקלטות של מילים בודדות.

הספרייה הופכת מספר לרשימת הקלטות לפי כללי הדקדוק, ושולחת אותה ל-Vorbal בבקשה אחת. Vorbal מנגנת את הקבצים ברצף. אין לה תלויות חוץ מ-Python 3.9 ומעלה.

```python
from vorbal_say_he import ASTERISK_HE, number_tokens, to_text, play

tokens = number_tokens(1250)          # ["1000", "200", "and_ve", "50"]
to_text(tokens)                       # "אלף מאתיים וחמישים"
urls = ASTERISK_HE.urls(tokens, "https://files.example.com/sounds-he/")
play(API_KEY, APP_UUID, urls, session_uuid=session_uuid)
```

## מה היא אומרת

| פונקציה | דוגמה | נשמע |
|---|---|---|
| `number_tokens(n)` | `125500` | מאה עשרים וחמישה אלף וחמש מאות |
| `number_tokens(n, "m")` | `105` | מאה וחמישה |
| `digits_tokens(s)` | `"052-1234567"` | אפס חמש שתיים אחת... |
| `money_tokens(x)` | `"12.30"` | שנים עשר שקלים ושלושים אגורות |

- מספרים מ-0 עד 999,999,999.
- `"f"`, ברירת המחדל, היא לשון נקבה, למספר לבד ולספירה. `"m"` היא לשון זכר. אלפים ומיליונים תמיד נספרים בזכר.
- לפני המילה האחרונה באה "ו". היא נאמרת "וּ" לפני שווא ולפני ב, מ, פ (וּשמונה, וּמאה), ו"וְ" בכל מקום אחר. את "וַ" (וַחמישים) הספרייה לא משתמשת, כי בטלפון זה נשמע לא טבעי.

## ההקלטות

התיקייה `sounds-asterisk-he` מכילה 81 קובצי WAV (8kHz, מונו, 16 ביט). כל קובץ הוא מילה אחת מתוך חבילת אסטריסק העברית 1.0.5, שהקליט נעם אבירם.

לבדיקות אפשר להשמיע את הקבצים ישירות מהריפוזיטורי הזה:

```
https://raw.githubusercontent.com/Vorbal-IO/vorbal-say-he/main/sounds-asterisk-he/
```

GitHub לא מיועד להגשת קבצים בעומס, ולכן בשימוש קבוע כדאי להעלות את התיקייה לאחסון משלכם בכתובת HTTPS. השרת צריך לדווח על גודל הקובץ, ב-`Content-Length` או בתשובת `206`.

**חסרות 5 הקלטות לסכומים:** שני, שקל, שקלים, אגורה, אגורות. כל עוד הן חסרות, `files()` ו-`urls()` זורקות `MissingSoundError` עם רשימת המילים החסרות. כשההקלטות קיימות, מוסיפים אותן כך:

```python
full = ASTERISK_HE.with_files({"shnei": "shnei", "shekel": "shekel", "shekels": "shkalim",
                               "agora": "agora", "agorot": "agorot"})
```

## רישיון ההקלטות

ההקלטות מופצות ברישיון Creative Commons Attribution-No Derivative Works 3.0, שנמצא ב-`LICENSE.TXT` שבתיקיית ההקלטות. הרישיון מתיר שימוש מסחרי ומחייב קרדיט לנעם אבירם. אסור לערוך את ההקלטות עצמן, אבל המרה לפורמט אחר מותרת. בקובץ `LICENSOR.TXT` מבקשים פנייה לבעלי הזכויות לפני שימוש במוצר מסחרי.

## בדיקות

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```
