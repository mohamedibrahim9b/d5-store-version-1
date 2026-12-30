# Kids Hall - Unity URP (جاهزة)

القاعة دي مخبوزة وجاهزة، ومش محتاج Blender ولا Bake في Unity.

## الملفات
- `Kids-Hall-Unity.zip`: الحزمة كاملة (Assets + سكربت الـ Setup + الخامات المشتركة). دي أسهل طريقة.
- `unity/`: نفس الملفات لوحدها: `KidsHall.fbx`، `atlas.json`، وفولدر `Light/` فيه الـ EXR وملف الـ Data.

## التركيب
1. افتح مشروع Unity ‏2022.3 LTS أو أحدث وفيه URP شغال.
2. فك الـ ZIP وانسخ الفولدرين اللي جوه `Assets` لـ Assets بتاعة مشروعك:
   - `KidsHall`: ملفات القاعة.
   - `ShowroomCommon`: الخامات والشيدرز وسكربت الـ Setup، مشتركين بين القاعات.
3. افتح Scene جديدة وشغّل **Showroom > Setup Kids Hall**.
4. لازم الـ Console يكتب `SETUP OK`. لو كتب `SETUP FAILED`، السطر نفسه بيقول السبب.
5. شغّل **Showroom > Take Kids Hall Screenshots** وقارن فولدر `Screenshots` بفولدر `Previews`.

## ممنوع
- ما تضغطش Generate Lighting.
- ما تنقلش القاعة من (0,0,0)، لأن الانعكاسات محسوبة على مكانها.

## الأرقام
27241 مثلث، 45 draw call، Lightmap واحدة، ومن غير إضاءة حية.
