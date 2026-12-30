# الجولة المتوصّلة: الممر وقاعة الكوتشيهات وقاعة الأطفال

## التركيب
1. افتح مشروع Unity فيه URP (اتجرّبت على 6000.0.23f1)، وانسخ محتويات فولدر `Assets` من الـ ZIP جوّه `Assets` بتاع المشروع.
2. من القايمة: **Showroom > Connect The Three Halls**. لازم الـ Console يكتب `TOUR OK: scenes=3, doors=4/4`.
3. افتح مشهد `ShowroomTour/Scenes/GalleryHall` ودوس Play، أو اعمل Build على طول: المشاهد متضافة والممر أولهم.

ما تدوسش Generate Lighting، الإضاءة مخبوزة. وتقدر تشغّل الأمر تاني في أي وقت: بيعيد بناء اللي ضافه هو بس (`ShowroomTour_Rig` في كل مشهد).

## التحكم
| | الموبايل | الكمبيوتر |
|---|---|---|
| المشي | العصاية المدوّرة تحت على الشمال، أو زوم بصباعين | WASD أو الأسهم، أو بكرة الماوس |
| البصّ حواليك | اسحب بصباع واحد | اسحب بالماوس |
| دخول قاعة | اضغط على الباب | اضغط على الباب |

## التعديل
- البيبان ومقاساتها ومكان كل زرار: جدول `Doors` في `Editor/ShowroomTourSetup.cs`. باب جديد = سطر جديد.
- شكل الزرار وألوانه: `Shaders/ShowroomDoorHologram.shader`. حجمه: `HoloSize`.
- حجم العصاية: `ring.sizeDelta` و`knob.sizeDelta` في نفس السكربت.
- صور العصاية وكلمتين «ادخل» و«رجوع»: `python common/signs/make_tour_ui.py`.

## ملاحظة على Unity 6000.0
الأمر بيشغّل Render Graph Compatibility Mode في إعدادات Graphics. من غيره الـ Build بيطلع شاشة سودا مع MSAA 4x في النسخة دي.
