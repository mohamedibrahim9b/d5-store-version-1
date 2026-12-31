# Sneakers Hall - Unity URP

الإضاءة مخبوزة جاهزة من Blender، ومش محتاج Bake في Unity.

## التركيب
1. افتح مشروع Unity ‏2022.3 LTS أو أحدث وفيه URP شغال.
2. لو عندك نسخة قديمة من القاعة، امسح `Assets/SneakersHall` الأول.
3. انسخ الفولدرين اللي جوه `Assets` لـ Assets بتاعة مشروعك:
   - `SneakersHall`: ملفات القاعة دي.
   - `ShowroomCommon`: الخامات والشيدرز وسكربت الـ Setup، مشتركين بين كل القاعات. لو موجود عندك من قاعة تانية وافق على الاستبدال.
4. افتح Scene جديدة وشغّل **Showroom > Setup Sneakers Hall**.
5. لازم الـ Console يكتب `SETUP OK`. لو كتب `SETUP FAILED`، السطر نفسه بيقول السبب.
6. شغّل **Showroom > Take Sneakers Hall Screenshots** وقارن فولدر `Screenshots` بفولدر `Previews`.

## ممنوع
- ما تضغطش Generate Lighting.
- ما تنقلش القاعة من (0,0,0)، لأن الانعكاسات محسوبة على مكانها.

## المنتجات والاستاندات
حطها وشيلها براحتك، القاعة مخبوزة وهي فاضية. الإضاءة بتوصلها من الـ ambient والانعكاس، ومش هترمي ضل على الأرض من نفسها.

## الأرقام
9,950 مثلث، 6 قطعة، 23 draw call، Lightmap واحدة، ومن غير إضاءة حية.
