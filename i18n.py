# Steadeye - eye-contact helper for video calls
# Copyright (C) 2026 Faisal Alfatehi
#
# This program is free software; you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation; either version 2 of the
# License, or (at your option) any later version. This program is distributed WITHOUT ANY WARRANTY.
# See the LICENSE file for details.
"""All window texts in English and Arabic. t("key") returns the text in the current language."""

LANG = {"lang": "en"}

S = {
    "en": {
        "take_pic": "Take eye picture",
        "retake_pic": "Retake eye picture",
        "take_pic_1": "Step 1:  Take eye picture",
        "hint_first": "Start here: take your eye picture (30 seconds)",
        "hint_ready": "Step 2: press OFF to turn it ON.\nStep 3: pick \"Steadeye Camera\" in Teams/Zoom.",
        "hint_running": "ON. In Teams/Zoom pick \"Steadeye Camera\".\nCtrl+Alt+X turns it off.",
        "cmp_real": "Your real camera", "cmp_others": "What others see",
        "b_skip_sides": "Skip sides",
        "on": "ON", "off": "OFF",
        "status_on": "Eyes locked to the centre",
        "status_off": "Normal camera",
        "hotkeys": "Ctrl+Alt+G on/off   ·   Ctrl+Alt+X off now",
        "advanced": "Advanced", "about": "About", "language": "عربي",
        "compare": "Compare ON vs OFF", "compare_off": "Hide comparison",
        "compare_hint": "Left: your real camera   |   Right: what others see",
        "strength": "Lock strength (100 = eyes stay centred)",
        "notes_keys": "Notes box: Ctrl+Alt+N show/hide, J next, K back",
        "data_folder": "Open my data folder",
        "record": "Record 10 s demo (OFF | ON)", "recording": "Recording... %d s",
        "recorded": "Saved to Videos\\Steadeye",
        "light_dark": "Too dark: add light in front of you",
        "light_backlit": "Bright light behind you: face a window or lamp instead",
        "light_closer": "You moved much closer since your eye pictures: retake them for the sharpest look",
        "light_further": "You moved much further since your eye pictures: retake them for the best look",
        "light_changed": "Lighting changed since your eye pictures: retake them for the best look",
        "already_running": "Steadeye is already running. Look for its window (or near the clock).",
        # capture window
        "cap_title": "Take your eye pictures",
        "cap_intro": "Sit the way you will sit in the call.\n"
                     "Easy: 1 picture, head straight. Good if you keep your head fairly still.\n"
                     "Better: 3 pictures (also a little left and right). Best: 5 (bigger turns too).\n"
                     "Each time, look at the red dot on the high beep for 4 seconds.\n"
                     "The dot sits where the other person's face will be.\n\n"
                     "Nothing is recorded before you press Start. Nothing leaves this computer.",
        "step0": "Face the screen normally.",
        "step1": "Turn your head a little to the LEFT.\nKeep your eyes on the red dot.",
        "step2": "Turn your head a little to the RIGHT.\nKeep your eyes on the red dot.",
        "step3": "Turn your head MORE to the LEFT (like glancing at a second screen).\nKeep your eyes on the red dot.",
        "step4": "Turn your head MORE to the RIGHT, about the same amount.\nKeep your eyes on the red dot.",
        "turn_more": "The bigger turns should be bigger than the small ones. Turn a bit further both ways.",
        "b_easy": "Easy (1)", "b_quick": "Better (3)", "b_best": "Best (5)",
        "help_link": "Use in Teams/Zoom",
        "help_title": "Use Steadeye in your call app",
        "help_body": "Keep Steadeye open, then pick the camera \"Steadeye Camera\":\n\n"
                     "Teams:  ... (top right) > Settings > Devices > Camera\n"
                     "Zoom:  arrow next to Start Video > Steadeye Camera\n"
                     "Google Meet:  ... > Settings > Video > Camera\n"
                     "Discord:  User Settings > Voice & Video > Camera\n\n"
                     "Then press ON in Steadeye.\n"
                     "Don't see Steadeye Camera? Close and reopen the call app.",
        "count": "Picture %d of %d:  %d",
        "look_now": "Look at the red dot now", "hold": "Hold still...",
        "fail_title": "That didn't work",
        "fail_text": "Face the camera, keep your eyes open, and make sure the room is not dark.",
        "next": "Good. Next picture...",
        "done_title": "Got all %d",
        "done_text": "Eyes open in every row (straight, left, right)? Press Keep.\nBlinked or glare on glasses? Press Retake.",
        "redo_title": "Side pictures: try once more?",
        "turn_same": "Both side pictures were turned the same way. Turn LEFT for the first one, RIGHT for the second.",
        "turn_small": "One turn was too small. Turn your head a little more (about the same both ways).",
        "turn_big": "One turn was too far. Turn just a little, about the same amount both ways.",
        "turn_uneven": "You turned much more one way than the other. Try to turn about the same amount both ways.",
        "b_start": "Start", "b_cancel": "Cancel", "b_keep": "Keep", "b_retake": "Retake",
        "b_again": "Try again", "b_redo": "Redo sides", "b_ok": "OK",
        "about_title": "About Steadeye",
        "about_body": "An eye-contact helper for video calls: for people with social anxiety, ADHD or nerves,\n"
                      "for presenters, teachers and creators.\n\n"
                      "You are responsible for following the rules of any meeting, exam, interview or platform\n"
                      "you use it in. Do not use Steadeye to deceive people or for anything illegal.\n\n"
                      "Free software under the GNU GPL (version 2 or later). No warranty.\n"
                      "Copyright (C) 2026 Faisal Alfatehi.",
    },
    "ar": {
        "take_pic": "التقط صورة العين",
        "retake_pic": "أعد التقاط صورة العين",
        "take_pic_1": "الخطوة 1:  التقط صورة العين",
        "hint_first": "ابدأ هنا: التقط صورة عينيك (30 ثانية)",
        "cmp_real": "كاميرتك الحقيقية", "cmp_others": "ما يراه الآخرون",
        "b_skip_sides": "تخطَّ الجانبية",
        "hint_ready": "الخطوة 2: اضغط الزر للتشغيل.\nالخطوة 3: اختر \"Steadeye Camera\" في Teams/Zoom.",
        "hint_running": "يعمل. اختر \"Steadeye Camera\" في Teams/Zoom.\nللإيقاف: Ctrl+Alt+X",
        "on": "تشغيل", "off": "إيقاف",
        "status_on": "العينان مثبّتتان على المنتصف",
        "status_off": "الكاميرا العادية",
        "hotkeys": "تشغيل أو إيقاف   Ctrl+Alt+G\nإيقاف فوري   Ctrl+Alt+X",
        "advanced": "خيارات متقدمة", "about": "حول", "language": "English",
        "compare": "قارن: تشغيل وإيقاف",
        "compare_off": "أخفِ المقارنة",
        "compare_hint": "اليسار: كاميرتك الحقيقية   |   اليمين: ما يراه الآخرون",
        "strength": "قوة التثبيت (100 = العينان في المنتصف)",
        "notes_keys": "مربع الملاحظات: Ctrl+Alt+N إظهار/إخفاء",
        "data_folder": "افتح مجلد بياناتي",
        "record": "سجّل عرضاً 10 ثوانٍ (إيقاف | تشغيل)",
        "recording": "جارٍ التسجيل... %d",
        "recorded": "حُفظ في Videos\\Steadeye",
        "light_dark": "المكان مظلم: أضف إضاءة أمامك",
        "light_backlit": "إضاءة قوية خلفك: اجلس مقابل النافذة أو المصباح",
        "light_closer": "اقتربت كثيراً منذ التقاط الصور: أعد التقاطها لأوضح نتيجة",
        "light_further": "ابتعدت كثيراً منذ التقاط الصور: أعد التقاطها لأفضل نتيجة",
        "light_changed": "تغيّرت الإضاءة منذ التقاط الصور: أعد التقاطها لأفضل نتيجة",
        "already_running": "Steadeye يعمل بالفعل. ابحث عن نافذته.",
        "cap_title": "التقط صور عينيك",
        "cap_intro": "اجلس كما ستجلس في المكالمة.\n"
                     "سهل: صورة واحدة والرأس مستقيم. مناسب إذا كان رأسك ثابتاً تقريباً.\n"
                     "أفضل: 3 صور (وقليلاً لليسار واليمين). الأفضل: 5 صور (ولفّات أكبر).\n"
                     "في كل مرة، انظر إلى النقطة الحمراء عند الصوت العالي لمدة 4 ثوانٍ.\n"
                     "النقطة في مكان وجه الشخص الآخر.\n\n"
                     "لا يُسجّل شيء قبل أن تضغط ابدأ. ولا يغادر شيء جهازك.",
        "step0": "انظر إلى الشاشة بشكل طبيعي.",
        "step1": "أدِر رأسك قليلاً إلى اليسار.\nوابقِ عينيك على النقطة الحمراء.",
        "step2": "أدِر رأسك قليلاً إلى اليمين.\nوابقِ عينيك على النقطة الحمراء.",
        "step3": "أدِر رأسك أكثر إلى اليسار.\nوابقِ عينيك على النقطة الحمراء.",
        "step4": "أدِر رأسك أكثر إلى اليمين، بنفس المقدار.\nوابقِ عينيك على النقطة الحمراء.",
        "turn_more": "يجب أن تكون اللفّات الكبيرة أكبر من الصغيرة. أدِر رأسك أكثر قليلاً.",
        "b_easy": "سهل (1)", "b_quick": "أفضل (3)", "b_best": "الأفضل (5)",
        "help_link": "الاستخدام في Teams/Zoom",
        "help_title": "استخدم Steadeye في برنامج المكالمة",
        "help_body": "أبقِ Steadeye مفتوحاً، ثم اختر الكاميرا \"Steadeye Camera\":\n\n"
                     "Teams:  ... > Settings > Devices > Camera\n"
                     "Zoom:  Start Video > Steadeye Camera\n"
                     "Google Meet:  ... > Settings > Video > Camera\n"
                     "Discord:  User Settings > Voice & Video > Camera\n\n"
                     "ثم اضغط تشغيل في Steadeye.\n"
                     "لا تظهر Steadeye Camera؟ أغلق برنامج المكالمة وافتحه من جديد.",
        "count": "الصورة %d من %d:  %d",
        "look_now": "انظر إلى النقطة الحمراء الآن",
        "hold": "اثبت...",
        "fail_title": "لم ينجح ذلك",
        "fail_text": "واجه الكاميرا، وأبقِ عينيك مفتوحتين، وتأكد أن المكان غير مظلم.",
        "next": "ممتاز. الصورة التالية...",
        "done_title": "تم التقاط %d",
        "done_text": "العينان مفتوحتان في كل صف؟ اضغط احتفظ.\nرمشت أو هناك لمعان على النظارة؟ اضغط أعد.",
        "redo_title": "لنُعد الصور الجانبية",
        "turn_same": "أدرت رأسك لنفس الجهة مرتين. لليسار أولاً، ثم لليمين.",
        "turn_small": "إحدى اللفّات صغيرة جداً. أدِر رأسك أكثر قليلاً (بنفس المقدار للجهتين).",
        "turn_big": "إحدى اللفّات كبيرة جداً. أدِر رأسك قليلاً فقط، بنفس المقدار للجهتين.",
        "turn_uneven": "أدرت رأسك لجهة أكثر من الأخرى. حاول أن تكون متساوية.",
        "b_start": "ابدأ", "b_cancel": "إلغاء", "b_keep": "احتفظ",
        "b_retake": "أعد", "b_again": "حاول مجدداً",
        "b_redo": "أعد الجانبية", "b_ok": "حسناً",
        "about_title": "حول Steadeye",
        "about_body": "مساعد للتواصل البصري في مكالمات الفيديو: لمن لديهم قلق اجتماعي\n"
                       "أو فرط حركة وتشتت انتباه أو توتر، وللمقدمين والمعلمين وصانعي المحتوى.\n\n"
                       "أنت مسؤول عن اتباع قواعد أي اجتماع أو اختبار أو مقابلة أو منصة تستخدمه فيها.\n"
                       "لا تستخدم Steadeye لخداع الناس أو لأي شيء غير قانوني.\n\n"
                       "برنامج حر بموجب رخصة GNU GPL (الإصدار 2 أو أحدث)، بدون أي ضمان.\n"
                       "Copyright (C) 2026 Faisal Alfatehi.",
    },
}


def set_lang(code):
    LANG["lang"] = code if code in S else "en"


def t(key):
    return S[LANG["lang"]].get(key) or S["en"].get(key, key)


def rtl():
    return LANG["lang"] == "ar"
