# D5 store version 1

أساس جاهز لإنتاج قاعات معارض 3D خفيفة على الموبايل: الشكل بيتكتب بـ Python، والإضاءة بتتخبز في Blender، والناتج حزمة Unity (URP) تشتغل بضغطة واحدة.

القاعتين الدائرية `rotunda` والمستطيلة `colonnade` اتشالوا من المشروع. صورهم وكودهم محفوظين كمراجع في `docs/references/`.

أي قاعة جديدة بتبدأ من القالب في `halls/_template`.

## استخدم قاعة جاهزة في Unity
محتاج Python بس، من غير Blender:
```
python showroom.py package all
```
هتلاقي ZIP لكل قاعة في `dist/` وجواه خطوات التركيب. محتاج Unity ‏2022.3 LTS أو أحدث مع URP.

القاعتين ينفع يبقوا في نفس المشروع: الخامات والشيدرز وسكربت الـ Setup مشتركين في `Assets/ShowroomCommon`.

## اعمل قاعة جديدة
```
pip install -r requirements.txt             # Python 3.13، وBlender بينزل كمكتبة
python showroom.py new garden --id GardenHall --title "Garden Hall"
python showroom.py build garden
python showroom.py draft garden
```
الشرح الكامل في [docs/NEW_HALL.md](docs/NEW_HALL.md)، وقواعد الشكل والخامات في [docs/STYLE.md](docs/STYLE.md).

## الأوامر
| الأمر | بيعمل إيه | الوقت التقريبي على 2 cores |
|---|---|---|
| `list` | القاعات وأرقامها | فوري |
| `new` | قاعة جديدة من القالب | فوري |
| `build` | الشكل وفحصه | ثواني |
| `draft` | صور للشكل من غير Bake | دقايق |
| `bake` | خبز الإضاءة 2048 | 45 دقيقة أو أكتر |
| `light` | خلط الإضاءة وتنضيفها والانعكاسات | دقايق |
| `export` | ملفات Unity | دقيقة أو اتنين |
| `preview` | صور من ملفات Unity | دقايق |
| `package` | ZIP للقاعة | ثواني |
| `check` | فحص المشروع قبل أي commit | ثواني |

`make` بيشغّل الكل ورا بعض، و`--quick` بيقلل الدقة للتجربة.

## الهيكل
```
showroom.py              كل الأوامر
common/                  المشترك بين كل القاعات
  build_lib.py             أجزاء البناء: خامات، حيطان، عواميد، زخارف
  pipeline/                الخبز والتنضيف والتصدير والمعاينة
  textures/  signs/        الخامات، وأداة اللافتات العربي
  unity/                   الشيدرز وسكربت الـ Setup
halls/
  _template/               القالب اللي أمر new بينسخه
docs/                    STYLE.md و NEW_HALL.md، ومراجع القاعات والاستاندات في references/
work/  dist/             ملفات مؤقتة وناتج، مش بيترفعوا
```

## الحالة
- القاعتين اتراجعوا في Blender من ملفات Unity النهائية، والسكربتات والشيدرز اتفحصت بالـ compilers.
- لسه ما اتجربوش جوه Unity نفسه. أول تجربة: ركّب الـ ZIP، شغّل Setup، واتأكد إن الـ Console كتب `SETUP OK`.

المصادر والرخص في [CREDITS.md](CREDITS.md).
