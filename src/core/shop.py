# -*- coding: utf-8 -*-
"""منطق فروشگاه اسکین‌ها — لایه خالص و مستقل از UI (فاز ۳ — وظیفه ۳).

قرارداد سند فاز ۳:
    purchase_skin(skin_id) → {'success': bool, 'message': str}

قواعد (هشدار ۵ سند فاز ۳ — عدالت بازی):
    * اسکین‌ها فقط بصری‌اند؛ هیچ مزیت گیم‌پلی‌ای نمی‌دهند.
    * خرید با سکه درون‌بازی است؛ هیچ پرداخت واقعی وجود ندارد.
    * اسکین تکراری و بودجه ناکافی هرگز خرج نمی‌شوند (خطای امن).
    * پس از خرید موفق، اسکین به‌صورت خودکار «انتخاب» هم می‌شود تا
      کاربر بدون سردرگمی نتیجه خریدش را ببیند.

این ماژول «منطق» است؛ رابط کاربری فروشگاه در screens/shop.py است و
با callbackهای همین ماژول کار می‌کند (تزریق storage برای تست).
"""

import logging

from src.constants import SKINS, SKIN_CATEGORIES
from src.strings_fa import FA

log = logging.getLogger(__name__)

# مقادیر استاندارد نتیجه خرید — قرارداد بین core و UI
RESULT_OK = "success"


def get_skin_catalog(category=None):
    """کاتالوگ کامل اسکین‌ها (اختیاری: فقط یک دسته).

    خروجی: list[dict] مرتب‌شده بر اساس قیمت — هر آیتم کلید id هم دارد.
    """
    items = []
    for skin_id, data in SKINS.items():
        if category is not None and data["category"] != category:
            continue
        item = dict(data)
        item["id"] = skin_id
        items.append(item)
    items.sort(key=lambda s: (s["category"], s["price"]))
    return items


def get_equipped_id(storage, category):
    """شناسه اسکین انتخاب‌شده برای یک دسته (arrow/wheel)."""
    from src.config import SAVE_KEY_EQUIPPED_ARROW, SAVE_KEY_EQUIPPED_WHEEL
    key = (SAVE_KEY_EQUIPPED_ARROW if category == "arrow"
           else SAVE_KEY_EQUIPPED_WHEEL)
    return storage.load()["skins"][key]


def equip_skin(skin_id, storage=None):
    """انتخاب اسکین خریداری‌شده — فقط بصری؛ فوراً ذخیره می‌شود."""
    from src.config import (SAVE_KEY_EQUIPPED_ARROW, SAVE_KEY_EQUIPPED_WHEEL)
    from src.storage import get_default_manager

    storage = storage if storage is not None else get_default_manager()
    skin = SKINS.get(skin_id)
    if skin is None:
        return False
    if skin_id not in storage.get_owned_skins():
        return False
    data = storage.load()
    key = (SAVE_KEY_EQUIPPED_ARROW if skin["category"] == "arrow"
           else SAVE_KEY_EQUIPPED_WHEEL)
    data["skins"][key] = skin_id
    storage.save(data)
    log.info("اسکین انتخاب شد: %s", skin_id)
    return True


def purchase_skin(skin_id, storage=None):
    """خرید اسکین با سکه درون‌بازی — عین قرارداد شبه‌کد سند فاز ۳.

    Returns:
        dict — {'success': bool, 'message': str} (متن از strings_fa)
    """
    from src.storage import get_default_manager

    storage = storage if storage is not None else get_default_manager()
    skin = SKINS.get(skin_id)
    if skin is None:
        return {"success": False, "message": FA["shop_already_owned"]}

    owned = storage.get_owned_skins()
    if skin_id in owned:
        return {"success": False, "message": FA["shop_already_owned"]}

    price = int(skin["price"])
    if storage.get_coins() < price:
        return {"success": False, "message": FA["shop_no_coins"]}

    # خرید: کسر سکه (add_coins منفی امن است) + افزودن مالکیت
    storage.add_coins(-price)
    storage.add_owned_skin(skin_id)
    # انتخاب خودکار پس از خرید — کاربر نتیجه را بلافاصله می‌بیند
    equip_skin(skin_id, storage)
    log.info("اسکین %s با %s سکه خریداری شد", skin_id, price)
    return {"success": True, "message": FA["shop_purchase_ok"]}


def filter_skins(items, mode, owned):
    """فیلتر فهرست اسکین برای UI — mode: all/owned/locked (سند فاز ۳).

    تابع خالص است تا بدون Kivy هم تست‌پذیر باشد.
    """
    if mode == "owned":
        return [s for s in items if s["id"] in owned]
    if mode == "locked":
        return [s for s in items if s["id"] not in owned]
    return list(items)
