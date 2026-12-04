# -*- coding: utf-8 -*-
"""منطق خالص داستان مینیمال — فاز ۳ (وظیفه ۷ سند).

هر ۱۰ مرحله یک نقطه عطف داستانی داریم؛ برای مراحل ۷۰ و بالاتر، داستان
«افسانه» (کلید ۶۰) برمی‌گردد. این ماژول بدون Kivy است تا در CI تست شود؛
نمایش کارت داستان در widgets/story_card.py است.
"""

from src.constants import STORY_MILESTONE_EVERY
from src.strings_fa import STORY_FALLBACK_KEY, STORY_MILESTONES

STORY_IMAGE_DIRNAME = "story"          # assets/images/story/story_<n>.png


def get_milestone_level(level):
    """نقطه عطف مربوط به یک مرحله — مثلاً ۴۵ → ۴۰ (هر ۱۰ مرحله)."""
    return max(STORY_MILESTONE_EVERY,
               (int(level) // STORY_MILESTONE_EVERY) * STORY_MILESTONE_EVERY)


def get_story(milestone_level):
    """متن داستان برای یک نقطه عطف (۱۰، ۲۰، ...) — نزدیک‌ترین کلید پایین‌تر.

    Returns:
        dict — {level, title, text, image}
    """
    key = get_milestone_level(milestone_level)
    if key not in STORY_MILESTONES:
        key = max(k for k in STORY_MILESTONES if k <= key)
    data = STORY_MILESTONES[key]
    image = "assets/images/%s/story_%d.png" % (STORY_IMAGE_DIRNAME, key)
    return {"level": key, "title": data["title"], "text": data["text"],
            "image": image}
