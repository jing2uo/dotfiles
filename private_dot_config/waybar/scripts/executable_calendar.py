#!/usr/bin/env python3
"""Waybar clock with a lunar (农历) calendar tooltip.

Usage:
  calendar.py          run continuously, print one JSON line per update (for waybar)
  calendar.py prev     tooltip calendar -> previous month
  calendar.py next     tooltip calendar -> next month
  calendar.py reset    tooltip calendar -> current month

Lunar data (1900-2100) comes from https://github.com/jjonline/calendar.js (MIT).
"""

import json
import os
import signal
import sys
import unicodedata
from datetime import date, datetime, timedelta

BAR_FORMAT = "\uf017  %m-%d %H:%M"
WEEK_START = 0  # 0 = Monday first, 6 = Sunday first

C_TITLE = "#ffead3"
C_WEEKDAY = "#ffcc66"
C_DAY = "#cdd6f4"
C_WEEKEND = "#f5c2e7"
C_LUNAR = "#7f849c"
C_MONTH = "#f9e2af"
C_TERM = "#a6e3a1"
C_FEST = "#f38ba8"
C_TODAY_BG = "#45475a"
C_TODAY_FG = "#ff6699"

PIDFILE = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "waybar-calendar.pid")
SIGNALS = {"prev": signal.SIGUSR1, "next": signal.SIGUSR2, "reset": signal.SIGHUP}

LUNAR_INFO = (
    0x04bd8, 0x04ae0, 0x0a570, 0x054d5, 0x0d260, 0x0d950, 0x16554, 0x056a0, 0x09ad0, 0x055d2,
    0x04ae0, 0x0a5b6, 0x0a4d0, 0x0d250, 0x1d255, 0x0b540, 0x0d6a0, 0x0ada2, 0x095b0, 0x14977,
    0x04970, 0x0a4b0, 0x0b4b5, 0x06a50, 0x06d40, 0x1ab54, 0x02b60, 0x09570, 0x052f2, 0x04970,
    0x06566, 0x0d4a0, 0x0ea50, 0x16a95, 0x05ad0, 0x02b60, 0x186e3, 0x092e0, 0x1c8d7, 0x0c950,
    0x0d4a0, 0x1d8a6, 0x0b550, 0x056a0, 0x1a5b4, 0x025d0, 0x092d0, 0x0d2b2, 0x0a950, 0x0b557,
    0x06ca0, 0x0b550, 0x15355, 0x04da0, 0x0a5b0, 0x14573, 0x052b0, 0x0a9a8, 0x0e950, 0x06aa0,
    0x0aea6, 0x0ab50, 0x04b60, 0x0aae4, 0x0a570, 0x05260, 0x0f263, 0x0d950, 0x05b57, 0x056a0,
    0x096d0, 0x04dd5, 0x04ad0, 0x0a4d0, 0x0d4d4, 0x0d250, 0x0d558, 0x0b540, 0x0b6a0, 0x195a6,
    0x095b0, 0x049b0, 0x0a974, 0x0a4b0, 0x0b27a, 0x06a50, 0x06d40, 0x0af46, 0x0ab60, 0x09570,
    0x04af5, 0x04970, 0x064b0, 0x074a3, 0x0ea50, 0x06b58, 0x05ac0, 0x0ab60, 0x096d5, 0x092e0,
    0x0c960, 0x0d954, 0x0d4a0, 0x0da50, 0x07552, 0x056a0, 0x0abb7, 0x025d0, 0x092d0, 0x0cab5,
    0x0a950, 0x0b4a0, 0x0baa4, 0x0ad50, 0x055d9, 0x04ba0, 0x0a5b0, 0x15176, 0x052b0, 0x0a930,
    0x07954, 0x06aa0, 0x0ad50, 0x05b52, 0x04b60, 0x0a6e6, 0x0a4e0, 0x0d260, 0x0ea65, 0x0d530,
    0x05aa0, 0x076a3, 0x096d0, 0x04afb, 0x04ad0, 0x0a4d0, 0x1d0b6, 0x0d250, 0x0d520, 0x0dd45,
    0x0b5a0, 0x056d0, 0x055b2, 0x049b0, 0x0a577, 0x0a4b0, 0x0aa50, 0x1b255, 0x06d20, 0x0ada0,
    0x14b63, 0x09370, 0x049f8, 0x04970, 0x064b0, 0x168a6, 0x0ea50, 0x06aa0, 0x1a6c4, 0x0aae0,
    0x092e0, 0x0d2e3, 0x0c960, 0x0d557, 0x0d4a0, 0x0da50, 0x05d55, 0x056a0, 0x0a6d0, 0x055d4,
    0x052d0, 0x0a9b8, 0x0a950, 0x0b4a0, 0x0b6a6, 0x0ad50, 0x055a0, 0x0aba4, 0x0a5b0, 0x052b0,
    0x0b273, 0x06930, 0x07337, 0x06aa0, 0x0ad50, 0x14b55, 0x04b60, 0x0a570, 0x054e4, 0x0d160,
    0x0e968, 0x0d520, 0x0daa0, 0x16aa6, 0x056d0, 0x04ae0, 0x0a9d4, 0x0a2d0, 0x0d150, 0x0f252,
    0x0d520,
)

TERM_INFO = (
    '9778397bd097c36b0b6fc9274c91aa', '97b6b97bd19801ec9210c965cc920e', '97bcf97c3598082c95f8c965cc920f',
    '97bd0b06bdb0722c965ce1cfcc920f', 'b027097bd097c36b0b6fc9274c91aa', '97b6b97bd19801ec9210c965cc920e',
    '97bcf97c359801ec95f8c965cc920f', '97bd0b06bdb0722c965ce1cfcc920f', 'b027097bd097c36b0b6fc9274c91aa',
    '97b6b97bd19801ec9210c965cc920e', '97bcf97c359801ec95f8c965cc920f', '97bd0b06bdb0722c965ce1cfcc920f',
    'b027097bd097c36b0b6fc9274c91aa', '9778397bd19801ec9210c965cc920e', '97b6b97bd19801ec95f8c965cc920f',
    '97bd09801d98082c95f8e1cfcc920f', '97bd097bd097c36b0b6fc9210c8dc2', '9778397bd197c36c9210c9274c91aa',
    '97b6b97bd19801ec95f8c965cc920e', '97bd09801d98082c95f8e1cfcc920f', '97bd097bd097c36b0b6fc9210c8dc2',
    '9778397bd097c36c9210c9274c91aa', '97b6b97bd19801ec95f8c965cc920e', '97bcf97c3598082c95f8e1cfcc920f',
    '97bd097bd097c36b0b6fc9210c8dc2', '9778397bd097c36c9210c9274c91aa', '97b6b97bd19801ec9210c965cc920e',
    '97bcf97c3598082c95f8c965cc920f', '97bd097bd097c35b0b6fc920fb0722', '9778397bd097c36b0b6fc9274c91aa',
    '97b6b97bd19801ec9210c965cc920e', '97bcf97c3598082c95f8c965cc920f', '97bd097bd097c35b0b6fc920fb0722',
    '9778397bd097c36b0b6fc9274c91aa', '97b6b97bd19801ec9210c965cc920e', '97bcf97c359801ec95f8c965cc920f',
    '97bd097bd097c35b0b6fc920fb0722', '9778397bd097c36b0b6fc9274c91aa', '97b6b97bd19801ec9210c965cc920e',
    '97bcf97c359801ec95f8c965cc920f', '97bd097bd097c35b0b6fc920fb0722', '9778397bd097c36b0b6fc9274c91aa',
    '97b6b97bd19801ec9210c965cc920e', '97bcf97c359801ec95f8c965cc920f', '97bd097bd07f595b0b6fc920fb0722',
    '9778397bd097c36b0b6fc9210c8dc2', '9778397bd19801ec9210c9274c920e', '97b6b97bd19801ec95f8c965cc920f',
    '97bd07f5307f595b0b0bc920fb0722', '7f0e397bd097c36b0b6fc9210c8dc2', '9778397bd097c36c9210c9274c920e',
    '97b6b97bd19801ec95f8c965cc920f', '97bd07f5307f595b0b0bc920fb0722', '7f0e397bd097c36b0b6fc9210c8dc2',
    '9778397bd097c36c9210c9274c91aa', '97b6b97bd19801ec9210c965cc920e', '97bd07f1487f595b0b0bc920fb0722',
    '7f0e397bd097c36b0b6fc9210c8dc2', '9778397bd097c36b0b6fc9274c91aa', '97b6b97bd19801ec9210c965cc920e',
    '97bcf7f1487f595b0b0bb0b6fb0722', '7f0e397bd097c35b0b6fc920fb0722', '9778397bd097c36b0b6fc9274c91aa',
    '97b6b97bd19801ec9210c965cc920e', '97bcf7f1487f595b0b0bb0b6fb0722', '7f0e397bd097c35b0b6fc920fb0722',
    '9778397bd097c36b0b6fc9274c91aa', '97b6b97bd19801ec9210c965cc920e', '97bcf7f1487f531b0b0bb0b6fb0722',
    '7f0e397bd097c35b0b6fc920fb0722', '9778397bd097c36b0b6fc9274c91aa', '97b6b97bd19801ec9210c965cc920e',
    '97bcf7f1487f531b0b0bb0b6fb0722', '7f0e397bd07f595b0b6fc920fb0722', '9778397bd097c36b0b6fc9274c91aa',
    '97b6b97bd19801ec9210c9274c920e', '97bcf7f0e47f531b0b0bb0b6fb0722', '7f0e397bd07f595b0b0bc920fb0722',
    '9778397bd097c36b0b6fc9210c91aa', '97b6b97bd197c36c9210c9274c920e', '97bcf7f0e47f531b0b0bb0b6fb0722',
    '7f0e397bd07f595b0b0bc920fb0722', '9778397bd097c36b0b6fc9210c8dc2', '9778397bd097c36c9210c9274c920e',
    '97b6b7f0e47f531b0723b0b6fb0722', '7f0e37f5307f595b0b0bc920fb0722', '7f0e397bd097c36b0b6fc9210c8dc2',
    '9778397bd097c36b0b70c9274c91aa', '97b6b7f0e47f531b0723b0b6fb0721', '7f0e37f1487f595b0b0bb0b6fb0722',
    '7f0e397bd097c35b0b6fc9210c8dc2', '9778397bd097c36b0b6fc9274c91aa', '97b6b7f0e47f531b0723b0b6fb0721',
    '7f0e27f1487f595b0b0bb0b6fb0722', '7f0e397bd097c35b0b6fc920fb0722', '9778397bd097c36b0b6fc9274c91aa',
    '97b6b7f0e47f531b0723b0b6fb0721', '7f0e27f1487f531b0b0bb0b6fb0722', '7f0e397bd097c35b0b6fc920fb0722',
    '9778397bd097c36b0b6fc9274c91aa', '97b6b7f0e47f531b0723b0b6fb0721', '7f0e27f1487f531b0b0bb0b6fb0722',
    '7f0e397bd097c35b0b6fc920fb0722', '9778397bd097c36b0b6fc9274c91aa', '97b6b7f0e47f531b0723b0b6fb0721',
    '7f0e27f1487f531b0b0bb0b6fb0722', '7f0e397bd07f595b0b0bc920fb0722', '9778397bd097c36b0b6fc9274c91aa',
    '97b6b7f0e47f531b0723b0787b0721', '7f0e27f0e47f531b0b0bb0b6fb0722', '7f0e397bd07f595b0b0bc920fb0722',
    '9778397bd097c36b0b6fc9210c91aa', '97b6b7f0e47f149b0723b0787b0721', '7f0e27f0e47f531b0723b0b6fb0722',
    '7f0e397bd07f595b0b0bc920fb0722', '9778397bd097c36b0b6fc9210c8dc2', '977837f0e37f149b0723b0787b0721',
    '7f07e7f0e47f531b0723b0b6fb0722', '7f0e37f5307f595b0b0bc920fb0722', '7f0e397bd097c35b0b6fc9210c8dc2',
    '977837f0e37f14998082b0787b0721', '7f07e7f0e47f531b0723b0b6fb0721', '7f0e37f1487f595b0b0bb0b6fb0722',
    '7f0e397bd097c35b0b6fc9210c8dc2', '977837f0e37f14998082b0787b06bd', '7f07e7f0e47f531b0723b0b6fb0721',
    '7f0e27f1487f531b0b0bb0b6fb0722', '7f0e397bd097c35b0b6fc920fb0722', '977837f0e37f14998082b0787b06bd',
    '7f07e7f0e47f531b0723b0b6fb0721', '7f0e27f1487f531b0b0bb0b6fb0722', '7f0e397bd097c35b0b6fc920fb0722',
    '977837f0e37f14998082b0787b06bd', '7f07e7f0e47f531b0723b0b6fb0721', '7f0e27f1487f531b0b0bb0b6fb0722',
    '7f0e397bd07f595b0b0bc920fb0722', '977837f0e37f14998082b0787b06bd', '7f07e7f0e47f531b0723b0b6fb0721',
    '7f0e27f1487f531b0b0bb0b6fb0722', '7f0e397bd07f595b0b0bc920fb0722', '977837f0e37f14998082b0787b06bd',
    '7f07e7f0e47f149b0723b0787b0721', '7f0e27f0e47f531b0b0bb0b6fb0722', '7f0e397bd07f595b0b0bc920fb0722',
    '977837f0e37f14998082b0723b06bd', '7f07e7f0e37f149b0723b0787b0721', '7f0e27f0e47f531b0723b0b6fb0722',
    '7f0e397bd07f595b0b0bc920fb0722', '977837f0e37f14898082b0723b02d5', '7ec967f0e37f14998082b0787b0721',
    '7f07e7f0e47f531b0723b0b6fb0722', '7f0e37f1487f595b0b0bb0b6fb0722', '7f0e37f0e37f14898082b0723b02d5',
    '7ec967f0e37f14998082b0787b0721', '7f07e7f0e47f531b0723b0b6fb0722', '7f0e37f1487f531b0b0bb0b6fb0722',
    '7f0e37f0e37f14898082b0723b02d5', '7ec967f0e37f14998082b0787b06bd', '7f07e7f0e47f531b0723b0b6fb0721',
    '7f0e37f1487f531b0b0bb0b6fb0722', '7f0e37f0e37f14898082b072297c35', '7ec967f0e37f14998082b0787b06bd',
    '7f07e7f0e47f531b0723b0b6fb0721', '7f0e27f1487f531b0b0bb0b6fb0722', '7f0e37f0e37f14898082b072297c35',
    '7ec967f0e37f14998082b0787b06bd', '7f07e7f0e47f531b0723b0b6fb0721', '7f0e27f1487f531b0b0bb0b6fb0722',
    '7f0e37f0e366aa89801eb072297c35', '7ec967f0e37f14998082b0787b06bd', '7f07e7f0e47f149b0723b0787b0721',
    '7f0e27f1487f531b0b0bb0b6fb0722', '7f0e37f0e366aa89801eb072297c35', '7ec967f0e37f14998082b0723b06bd',
    '7f07e7f0e47f149b0723b0787b0721', '7f0e27f0e47f531b0723b0b6fb0722', '7f0e37f0e366aa89801eb072297c35',
    '7ec967f0e37f14998082b0723b06bd', '7f07e7f0e37f14998083b0787b0721', '7f0e27f0e47f531b0723b0b6fb0722',
    '7f0e37f0e366aa89801eb072297c35', '7ec967f0e37f14898082b0723b02d5', '7f07e7f0e37f14998082b0787b0721',
    '7f07e7f0e47f531b0723b0b6fb0722', '7f0e36665b66aa89801e9808297c35', '665f67f0e37f14898082b0723b02d5',
    '7ec967f0e37f14998082b0787b0721', '7f07e7f0e47f531b0723b0b6fb0722', '7f0e36665b66a449801e9808297c35',
    '665f67f0e37f14898082b0723b02d5', '7ec967f0e37f14998082b0787b06bd', '7f07e7f0e47f531b0723b0b6fb0721',
    '7f0e36665b66a449801e9808297c35', '665f67f0e37f14898082b072297c35', '7ec967f0e37f14998082b0787b06bd',
    '7f07e7f0e47f531b0723b0b6fb0721', '7f0e26665b66a449801e9808297c35', '665f67f0e37f1489801eb072297c35',
    '7ec967f0e37f14998082b0787b06bd', '7f07e7f0e47f531b0723b0b6fb0721', '7f0e27f1487f531b0b0bb0b6fb0722',
)

TERMS = ("小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨", "立夏", "小满", "芒种", "夏至",
         "小暑", "大暑", "立秋", "处暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪", "冬至")
GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
ZODIAC = "鼠牛虎兔龙蛇马羊猴鸡狗猪"
MONTHS = "正二三四五六七八九十冬腊"
DAY_PREFIX = ("初", "十", "廿", "三")
DIGITS = "一二三四五六七八九十"
WEEKDAYS = "一二三四五六日"
LUNAR_FEST = {(1, 1): "春节", (1, 15): "元宵", (5, 5): "端午", (7, 7): "七夕", (7, 15): "中元",
              (8, 15): "中秋", (9, 9): "重阳", (12, 8): "腊八", (12, 23): "小年"}
SOLAR_FEST = {(1, 1): "元旦", (5, 1): "劳动", (10, 1): "国庆"}
BASE = date(1900, 1, 31)  # 1900 正月初一


def leap_month(y):
    return LUNAR_INFO[y - 1900] & 0xF


def leap_days(y):
    if not leap_month(y):
        return 0
    return 30 if LUNAR_INFO[y - 1900] & 0x10000 else 29


def month_days(y, m):
    return 30 if LUNAR_INFO[y - 1900] & (0x10000 >> m) else 29


def year_days(y):
    return sum(month_days(y, m) for m in range(1, 13)) + leap_days(y)


def solar_to_lunar(d):
    """Return (year, month, day, is_leap) or None if out of range."""
    offset = (d - BASE).days
    if offset < 0:
        return None
    y = 1900
    while True:
        if y > 2100:
            return None
        yd = year_days(y)
        if offset < yd:
            break
        offset -= yd
        y += 1
    leap, is_leap, m = leap_month(y), False, 1
    while True:
        md = leap_days(y) if is_leap else month_days(y, m)
        if offset < md:
            return y, m, offset + 1, is_leap
        offset -= md
        if leap == m and not is_leap:
            is_leap = True
        else:
            is_leap = False
            m += 1


def term_day(y, n):
    """Day of month of solar term n (1..24) in year y."""
    table = TERM_INFO[y - 1900]
    parts = []
    for i in range(0, 30, 5):
        s = str(int(table[i:i + 5], 16))
        parts += [s[0], s[1:3], s[3], s[4:6]]
    return int(parts[n - 1])


def solar_term(d):
    if not 1900 <= d.year <= 2100:
        return None
    for n in (2 * d.month - 1, 2 * d.month):
        if term_day(d.year, n) == d.day:
            return TERMS[n - 1]
    return None


def month_name(m, is_leap):
    return ("闰" + MONTHS[m - 1]) if is_leap else (MONTHS[m - 1] + "月")


def day_name(day):
    if day == 10:
        return "初十"
    if day == 20:
        return "二十"
    if day == 30:
        return "三十"
    return DAY_PREFIX[day // 10] + DIGITS[day % 10 - 1]


def ganzhi_year(y):
    return GAN[(y - 4) % 10] + ZHI[(y - 4) % 12] + ZODIAC[(y - 4) % 12] + "年"


def label(d):
    """Two-character label shown under a date, and its color."""
    lu = solar_to_lunar(d)
    if lu is None:
        return "\u3000\u3000", C_LUNAR
    y, m, day, is_leap = lu
    if not is_leap:
        if m == 12 and day == month_days(y, 12) and not (leap_month(y) == 12):
            return "除夕", C_FEST
        if (m, day) in LUNAR_FEST:
            return LUNAR_FEST[(m, day)], C_FEST
    if (d.month, d.day) in SOLAR_FEST:
        return SOLAR_FEST[(d.month, d.day)], C_FEST
    term = solar_term(d)
    if term:
        return term, C_TERM
    if day == 1:
        return month_name(m, is_leap)[:2], C_MONTH
    return day_name(day), C_LUNAR


def span(text, color, bold=False):
    t = f"<b>{text}</b>" if bold else text
    return f"<span color='{color}'>{t}</span>"


def add_months(d, n):
    k = d.year * 12 + d.month - 1 + n
    return date(k // 12, k % 12 + 1, 1)


CAL_FONT = "Noto Sans Mono CJK SC 16"  # ASCII must be exactly half the width of CJK
SEP = "  "
CELL = 4  # columns per day (= two CJK chars)
WIDTH = 7 * CELL + 6 * len(SEP)


def text_width(s):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def center(s, width=WIDTH):
    pad = max(0, width - text_width(s))
    return " " * (pad // 2) + s + " " * (pad - pad // 2)


def render_calendar(today, offset):
    first = add_months(today, offset)
    lu = solar_to_lunar(first.replace(day=15))
    title = f"{first.year}年{first.month}月"
    if lu:
        title += " " + ganzhi_year(lu[0])
    lines = [span(center(title), C_TITLE, True), ""]

    order = [(WEEK_START + i) % 7 for i in range(7)]
    lines.append(SEP.join(span(center(WEEKDAYS[w], CELL), C_WEEKEND if w >= 5 else C_WEEKDAY, True)
                          for w in order))

    blank = " " * CELL
    lead = (first.weekday() - WEEK_START) % 7
    days = [None] * lead
    d = first
    while d.month == first.month:
        days.append(d)
        d += timedelta(days=1)
    days += [None] * (-len(days) % 7)

    for i in range(0, len(days), 7):
        top, bottom = [], []
        for d in days[i:i + 7]:
            if d is None:
                top.append(blank)
                bottom.append(blank)
                continue
            text, color = label(d)
            num = center(str(d.day), CELL)
            if d == today:
                top.append(f"<span background='{C_TODAY_BG}'>{span(num, C_TODAY_FG, True)}</span>")
                bottom.append(f"<span background='{C_TODAY_BG}'>{span(text, C_TODAY_FG, True)}</span>")
            else:
                top.append(span(num, C_WEEKEND if d.weekday() >= 5 else C_DAY, True))
                bottom.append(span(text, color))
        lines += [SEP.join(top), SEP.join(bottom)]

    lt = solar_to_lunar(today)
    if lt:
        y, m, day, is_leap = lt
        info = f"农历{ganzhi_year(y)[:2]}年{month_name(m, is_leap)}{day_name(day)} 星期{WEEKDAYS[today.weekday()]}"
        lines += ["", span(center(info), C_DAY)]
    body = "\n".join(lines)
    return f"<span font='{CAL_FONT}'><small>{body}</small></span>"


def output(offset):
    now = datetime.now()
    print(json.dumps({"text": now.strftime(BAR_FORMAT),
                      "tooltip": render_calendar(now.date(), offset)}, ensure_ascii=False), flush=True)


def run():
    with open(PIDFILE, "w") as f:
        f.write(str(os.getpid()))
    sigs = set(SIGNALS.values())
    signal.pthread_sigmask(signal.SIG_BLOCK, sigs)
    offset = 0
    while True:
        output(offset)
        now = datetime.now()
        wait = 60 - now.second - now.microsecond / 1e6 + 0.05
        info = signal.sigtimedwait(sigs, wait)
        if info is None:
            continue
        if info.si_signo == signal.SIGUSR1:
            offset -= 1
        elif info.si_signo == signal.SIGUSR2:
            offset += 1
        else:
            offset = 0


def control(cmd):
    try:
        with open(PIDFILE) as f:
            os.kill(int(f.read().strip()), SIGNALS[cmd])
    except (OSError, ValueError):
        pass


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in SIGNALS:
        control(sys.argv[1])
    elif len(sys.argv) > 1 and sys.argv[1] == "--print":
        output(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
    else:
        try:
            run()
        except (BrokenPipeError, KeyboardInterrupt):
            pass
