# تجهيز أي جهاز عشان يشتغل المشروع

الملف ده بيقول اللي محتاجه بالظبط عشان القاعات تتفتح على Unity، وتتبني، وتتفحص. الأوامر كلها من جذر الريبو.

## 1. اللي لازم يتسطّب على الجهاز

| الحاجة | الإصدار | ليه |
|---|---|---|
| Python | **3.13** بالظبط | Blender كمكتبة (`bpy`) بتشتغل على 3.13 بس |
| Git | أي إصدار حديث | تحميل الريبو والـ push |
| Unity Hub | أحدث إصدار | تسطيب Unity |
| Unity Editor | **6000.0.23f1** (changeset `1c4764c07fb4`) | الإصدار اللي القاعات اتعملت عليه |
| Unity Build Support: Android | مع الـ SDK والـ NDK والـ OpenJDK | بس لو هتعمل APK |
| Unity Build Support: WebGL | اختياري | بس لو هتعمل نسخة الويب |
| رخصة Unity | Personal | مجانية، بتتفعّل من Unity Hub |

الـ packages اللي المشروع بيحتاجها (بتتسطّب لوحدها لما تفتح المشروع):
- Universal Render Pipeline **17.0.3**
- UGUI **2.0.0**
- Physics، وAndroid JNI، وImage Conversion، وScreen Capture (modules)

## 2. الريبو والفرع
```
git clone https://github.com/mohamedibrahim9b/d5-store-version-1.git
cd d5-store-version-1
git checkout main
```

## 3. بيئة Python
```
python3.13 -m venv work/venv
work/venv/bin/python -m pip install -r requirements.txt
work/venv/bin/python showroom.py check
```
على ويندوز: `py -3.13 -m venv work/venv` و`work\venv\Scripts\python`.

`showroom.py check` لازم يطلع OK للمشروع وكل القاعات.

## 4. Unity (Linux في السيشن بيتعمل لوحده)
- على **ويندوز أو ماك**: سطّب Unity من Hub، وفعّل الرخصة Personal.
- على **لينكس** (السيشن): `bash tools/setup.sh` بيسطّب كل حاجة ويكتب `READY`. لو كتب `NO APK` يبقى الـ APK بس ناقص.

## 5. تشغيل القاعات في Unity
1. افتح Unity Hub، واعمل مشروع **Universal 3D** جديد بإصدار 6000.0.23f1.
2. من Package Manager تأكد إن URP 17.0.3 موجود.
3. من **Edit > Project Settings > Player > Other Settings**: Color Space = **Linear**.
4. من ملف URP (Project Settings > Graphics): MSAA = **4x**.
5. فك `builds/tour/Three-Halls-Tour-Unity.zip` جوه مجلد، وانسخ محتوى `Assets` جوه `Assets` بتاع المشروع.
6. من Unity: **Showroom > Connect The Three Halls**. لازم يكتب `TOUR OK: scenes=3, doors=4/4`.
7. شغّل Play من مشهد `GalleryHall`.

الـ Connect بيفعّل Compatibility Mode لوحده، عشان MSAA يشتغل على Unity 6000.0.

## 6. الـ APK (بس لو هتعمله)
- اعمل مشروع من نفس الخطوات، وسطّب Android Build Support.
- ماتعملش APK غير لما المستخدم يوافق على الصور.
- الموافقة لازم تكون من المستخدم نفسه، مش من حد تاني.

## 7. الفحص قبل أي تسليم
```
work/venv/bin/python showroom.py check
bash tools/unity.sh flicker    # لازم FLICKER OK (محتاج Unity ومشروع متجهز من الخطوة 5)
```

## حالة الاختبار
- اتجرّب على **لينكس** بس. ويندوز وماك لسه ما اتجربوش، فالخطوات دي اتكتبت من غير تجربة هناك.
- نسخة الويب فيها خطأ `TourCalmLines` في آخر بناء، لسه ما اتصلحش.
