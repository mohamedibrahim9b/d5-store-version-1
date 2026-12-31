# قاعة جديدة خطوة بخطوة

كل قاعة فولدر واحد فيه ملفين بتكتبهم:

- `build.py`: الشكل.
- `hall.py`: الإعدادات (الإضاءة، زوايا الصور، التقسيم في Unity). كل الاختيارات مشروحة في `common/pipeline/core.py`.

## 1. ابدأ من القالب
```
python showroom.py new garden --id GardenHall --title "Garden Hall"
# أو جوه معرض معين (مثلاً d5): تتعمل في exhibitions/d5/garden
python showroom.py new garden --id GardenHall --title "Garden Hall" --exhibition d5
python showroom.py build garden
python showroom.py draft garden
```
القالب قاعة كاملة 12 × 16 متر، فهتشوف نتيجة من أول دقيقة. الصور في `work/garden/`.

## 2. الشكل
عدّل المقاسات والأجزاء في `build.py`. الأجزاء الجاهزة في `common/build_lib.py`:

| محتاج | استخدم |
|---|---|
| أرضية بلاطات بفواصل | `floor_field` |
| حيطة ببانوهات ذهب | `wall_with_panels` |
| كورنيش ووزرة وأي حلية ماشية مع الحيطان | `sweep` و`dentils` |
| إطار باب أو قوس | `Builder.sweep_facet` |
| عمود رخام مكنلّر بتاج كورنثي | `fluted_column` (من `classic_lib.py`) |
| تكرار نفس العمود أو الزرع | `place` (أول نسخة بتتبني، الباقي بيشاركوا الـ mesh) |
| عمود كورنثي من الصفر | `square_slab` و`base_rings` و`shaft` و`capital` |
| تكرار نفس العمود | `instance` |
| سقف غاطس وشريط LED | `Builder.panel` مع `COVE` أو `COFFER` |
| وردة سقف ولمبات | `rosette` و`disc_light` |
| درابزين بانحناءات | `fillet` و`rail_tube` و`bar` |
| زهور وأوراق وحلزونات | `flower` و`leaf` و`spiral` و`ribbon` |

عملت شكل أو خامة جديدة تنفع لقاعات تانية؟ حطها في `common/build_lib.py` مش في القاعة.

الأعمدة والزرع الجاهزين في `common/classic_lib.py`. استوردهم بالاسم (`from classic_lib import fluted_column, place`)، مش بـ `*`، لأن `sweep` فيه بتاخد شكل مختلف عن اللي في `build_lib`.

`build` بيفحص القاعة من أماكن وقوف الزوار ويرفض يكمّل لو لقى فتحات، أو أوجه مقلوبة (بتختفي في Unity)، أو أوجه من غير مساحة في الـ Lightmap (بتطلع سودا). ووشين فوق بعض في نفس المستوى بيبعدهم 2.5 مم لوحده لو القطعة صغيرة، وإلا بيقولك مكانهم (بيرعشوا على الموبايل).

**قبل الخبز راجع «الخطوط الرفيعة» في `docs/STYLE.md`.** الخط الرفيع بيبان حلو في الصورة وبيرعش في الحركة، وتصليحه بعد الخبز ممكن يحتاج خبز جديد.

**اعرض صور `draft` وخد الموافقة هنا.** أي تغيير في الشكل بعد كده محتاج Bake جديد.

بعد الـ build شغّل فحص الـ Lightmap، لو فيه أوجه بتشارك نفس بكسلات الـ Lightmap هتبوظ بعض الضو:
```
work/venv/bin/python common/pipeline/lightmap_overlap.py work/garden/GardenHall.blend
```
المفروض يطلع 0 px في كل حتة، أو رقم صغير جدًا على حواف الحروف.

## 3. الإضاءة
```
python showroom.py bake  garden --quick     # تجربة سريعة قليلة الدقة
python showroom.py bake  garden             # النهائي 2048
python showroom.py light garden
```
- لو غيّرت جزء واحد من غير ما تضيف أو تشيل أجزاء: `bake garden --only Door`.
- لو عايز تظبط توازن الإضاءة بس: عدّل `GROUPS` وشغّل `light`.
- الخبز بيكون على 2048 و`LIGHT_SIZE = 1024` في `hall.py` بيصغّره وقت التصدير. ما تخبزش على 1024 مباشرة، الحيطان الرفيعة بتطلع مبقّعة.
- القاعات اللي تفاصيلها أقل من 30 texel للمتر محتاجة `CLEAN_REACH` أكبر.
- بعد الخبز النهائي احفظ نسخة صغيرة منه: `python -m common.pipeline.backup save garden`. بيها تقدر تغيّر الإضاءة بعدين من غير خبز.

## 4. Unity
```
python showroom.py export  garden
python showroom.py preview garden           # صور من ملفات Unity نفسها
python showroom.py package garden           # ZIP في dist/
python showroom.py check
```
بعدها `bash tools/unity.sh setup` و`bash tools/unity.sh flicker`: الرعشة بتبان في الحركة بس، مش في الصور. القاعة الجديدة بتتفحص لوحدها من أماكن `VIEWS`، ولازم يكتب `FLICKER OK`.

كل حلول الموبايل (صيغة النور، الدهب، الانعكاس، اللافتات، فلتر الخطوط) جوه الشيدرز وسكربتات الـ Setup المشتركة، فالقاعة الجديدة بتاخدها من غير ما تعمل حاجة. الانعكاس الحي وصور اللافتات والفلتر بيشتغلوا لما القاعة تدخل الجولة (`Doors` و`Starts` في `ShowroomTourSetup.cs`).

قبل أي APK امشي على الفحص اللي في `docs/PHONE_LOOK.md`.
