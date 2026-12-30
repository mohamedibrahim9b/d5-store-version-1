# Sneakers Hall - Unity URP (جاهزة)

القاعة دي مخبوزة وجاهزة، ومش محتاج Blender ولا Bake في Unity.

## الملفات
- `Sneakers-Hall-Unity.zip`: الحزمة كاملة (Assets + سكربت الـ Setup + الخامات المشتركة). دي أسهل طريقة.
- `unity/`: نفس الملفات لوحدها: `SneakersHall.fbx`، `atlas.json`، وفولدر `Light/` فيه الـ EXR وملف الـ Data.

## التركيب
1. افتح مشروع Unity ‏2022.3 LTS أو أحدث وفيه URP شغال.
2. فك الـ ZIP وانسخ الفولدرين اللي جوه `Assets` لـ Assets بتاعة مشروعك:
   - `SneakersHall`: ملفات القاعة.
   - `ShowroomCommon`: الخامات والشيدرز وسكربت الـ Setup، مشتركين بين القاعات.
3. افتح Scene جديدة وشغّل **Showroom > Setup Sneakers Hall**.
4. لازم الـ Console يكتب `SETUP OK`. لو كتب `SETUP FAILED`، السطر نفسه بيقول السبب.
5. شغّل **Showroom > Take Sneakers Hall Screenshots** وقارن فولدر `Screenshots` بفولدر `Previews`.

## ممنوع
- ما تضغطش Generate Lighting.
- ما تنقلش القاعة من (0,0,0)، لأن الانعكاسات محسوبة على مكانها.

## الأرقام
10360 مثلث، 24 draw call، Lightmap واحدة، ومن غير إضاءة حية.
