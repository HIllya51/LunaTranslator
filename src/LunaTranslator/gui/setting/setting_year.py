from qtsymbols import *
import gobject
import os, time, json
from gui.usefulwidget import WebviewWidget
from datetime import datetime, timedelta
from myutils.config import savehook_new_data, globalconfig, extradatas

timestamps = [1609459200, 1672531200, 1704067200, 1720032000]


def split_range_into_days(times):
    everyday = {}
    for start, end in times:
        if start == 0:
            everyday[0] = end
            continue

        start_date = datetime.fromtimestamp(start)
        end_date = datetime.fromtimestamp(end)

        current_date = start_date
        while current_date <= end_date:
            end_of_day = current_date.replace(
                hour=23, minute=59, second=59, microsecond=0
            )
            end_of_day = end_of_day.timestamp() + 1

            if end_of_day >= end_date.timestamp():
                useend = end_date.timestamp()
            else:
                useend = end_of_day
            duration = useend - current_date.timestamp()
            today = end_of_day - 1
            if today not in everyday:
                everyday[today] = 0
            everyday[today] += duration
            current_date += timedelta(days=1)
            current_date = current_date.replace(
                hour=0, minute=0, second=0, microsecond=0
            )
    return everyday


def calc_uid_times(inf):
    everytimes = {}
    for uid, ls in inf.items():
        x = 0
        for s, e in ls:
            x += e - s
        if int(x):
            everytimes[uid] = x

    return everytimes


def _window_months():
    """统计窗口：截至上个月的近 12 个整月，按时间正序返回 (year, month)。
    getthisyearinfo 的筛选口径（year*12+month+12 >= 当前月）与此一致：
    1 月打开时窗口就是去年 1~12 月——年度总结在年初展示的是上一年。"""
    now = datetime.now()
    out = []
    for back in range(12, 0, -1):
        y, m = now.year, now.month - back
        while m <= 0:
            m += 12
            y -= 1
        out.append((y, m))
    return out


def getthisyearinfo(allinfos):
    # 严格取窗口内的整月（不含本月）：月份键按 1~12 复用，本月数据若
    # 混进来会和去年同月号撞在一起（_window_months 只给 12 个槽）
    win = set(_window_months())
    yearinfos = {}
    for uid, ls in allinfos.items():
        yearinfos[uid] = []
        for s, e in ls:
            date = datetime.fromtimestamp(s)
            if (date.year, date.month) in win:
                yearinfos[uid].append((s, e))
        if len(yearinfos[uid]) == 0:
            yearinfos.pop(uid)
    return yearinfos


def geteverygameeveryday(yearinfos):
    x = {}
    for uid, ls in yearinfos.items():
        x[uid] = split_range_into_days(ls)
    return x


def group_by_month(timerangeindays):
    every = {}
    for uid, ls in timerangeindays.items():

        inmonths = {}
        for day, time in ls.items():
            # 将时间戳转换为日期对象（时间戳为毫秒，需要除以1000）
            date = datetime.fromtimestamp(day)
            if date.month not in inmonths:
                inmonths[date.month] = 0
            inmonths[date.month] += time
        every[uid] = inmonths
    return every


def have_game_days_count(everydays):
    days = set()
    for info in everydays.values():
        for d in info:
            days.add(d)
    return len(days)


def everymonths_game_images(everymonth):
    months = {}
    for i in range(1, 13):
        months[i] = {}
    for uid in everymonth:
        for m, tm in everymonth[uid].items():
            months[m][uid] = tm
    return months


def getuidimage_local(uid):
    data = savehook_new_data.get(uid)
    if not data:
        return
    main = savehook_new_data[uid].get("currentmainimage")
    if (main in savehook_new_data[uid].get("imagepath_all", [])) and os.path.exists(
        extradatas["localedpath"].get(main, main)
    ):
        return os.path.abspath(extradatas["localedpath"].get(main, main))
    else:
        for _ in savehook_new_data[uid].get("imagepath_all", []):
            if os.path.exists(extradatas["localedpath"].get(_, _)):
                return os.path.abspath(extradatas["localedpath"].get(_, _))


def getuidimage(uid):
    l = getuidimage_local(uid)
    if l:
        return l
    data = savehook_new_data.get(uid)
    if not data:
        return
    main = savehook_new_data[uid].get("currentmainimage")
    if (main in savehook_new_data[uid].get("imagepath_all", [])) and main.startswith(
        "http"
    ):
        return main
    else:
        for _ in savehook_new_data[uid].get("imagepath_all", []):
            if _.startswith("http"):
                return _


def guji_word(everytimes, alleverytimes):
    cnt_zishu = 0
    for uid in everytimes:
        data = savehook_new_data.get(uid)
        if not data:
            continue
        if not everytimes[uid]:
            return
        cnt_zishu += (
            data.get("statistic_wordcount", 0) * everytimes[uid] / alleverytimes[uid]
        )
    return cnt_zishu


def getimages(xx):
    uids = list(xx.keys())
    uids.sort(key=lambda x: -xx[x])
    tu = []
    for uid in uids:
        img = getuidimage(uid)
        if img:
            tu.append(img)
    return tu


def getallgamelabels(yearinfos):
    developers = {}
    webtags = {}
    # 可以考虑玩的最多的游戏的标签，和玩的时间最长的标签
    for uid in yearinfos:
        data = savehook_new_data.get(uid)
        if not data:
            continue
        img = getuidimage(uid)
        if not img:
            continue
        for dev in data["developers"]:
            if dev not in developers:
                developers[dev] = []
            developers[dev].append(img)
        for tag in data["webtags"]:
            if tag not in webtags:
                webtags[tag] = []
            webtags[tag].append(img)
    return developers, webtags


def _game_title(uid):
    data = savehook_new_data.get(uid)
    return (data or {}).get("title") or uid


def _month_series(everymonth_time):
    """近 12 个月按时间正序（含空月），标签用"YYYY-MM"。
    返回 (labels, hours, year_of_month)。"""
    labels, hours, years = [], [], []
    for y, m in _window_months():
        labels.append("%d-%02d" % (y, m))
        years.append(y)
        hours.append(round(everymonth_time.get(m, 0) / 3600, 2))
    return labels, hours, years


def _streaks(everydays):
    """最长连续游玩天数 + 当前连击（截至今天）。"""
    days = set()
    for info in everydays.values():
        days.update(int(d // 86400) for d in info)
    if not days:
        return 0, 0
    best = cur = 1
    prev = None
    for d in sorted(days):
        cur = cur + 1 if (prev is not None and d == prev + 1) else 1
        best = max(best, cur)
        prev = d
    today = int(time.time() // 86400)
    streak = 0
    while (today - streak) in days:
        streak += 1
    return best, streak


def _hour_histogram(yearinfos):
    """24 小时分布（按会话起点计，秒）。"""
    hist = [0] * 24
    for ls in yearinfos.values():
        for s, e in ls:
            hist[datetime.fromtimestamp(s).hour] += e - s
    return [round(x / 3600, 2) for x in hist]


def _weekday_histogram(everydays):
    """周一..周日的游玩时长（小时）。"""
    acc = [0] * 7
    for info in everydays.values():
        for d, t in info.items():
            acc[datetime.fromtimestamp(d).weekday()] += t
    return [round(x / 3600, 2) for x in acc]


def _top_games(everytimes, everymonth_uid_time, yearinfos, n=10):
    """时长前 N 的游戏：标题/封面/时长/月度分布/会话数/首末时间。"""
    top = []
    for uid in sorted(everytimes, key=lambda u: -everytimes[u])[:n]:
        img = getuidimage(uid)
        if not img:
            continue
        months = [round(everymonth_uid_time.get(m, {}).get(uid, 0) / 3600, 2)
                  for m in range(1, 13)]
        ss = yearinfos[uid]
        top.append(dict(
            title=_game_title(uid), image=img,
            hours=round(everytimes[uid] / 3600, 1), months=months,
            sessions=len(ss),
            first=datetime.fromtimestamp(min(s for s, _ in ss)).strftime("%Y-%m-%d"),
            last=datetime.fromtimestamp(max(e for _, e in ss)).strftime("%Y-%m-%d"),
        ))
    return top


def _session_stats(yearinfos):
    """会话数/平均/最长单次会话（小时）。"""
    durs = [e - s for ls in yearinfos.values() for s, e in ls if e > s]
    if not durs:
        return 0, 0, 0
    return len(durs), round(sum(durs) / len(durs) / 3600, 2), round(max(durs) / 3600, 1)


def _wordcount_thisyear(db):
    """今年真实阅读字数（game_word_count 按年累计，取代按比例估算）。
    返回 (总量, 按月 12 项)。"""
    try:
        rows = db.querywordcount(None)
    except Exception:
        return 0, [0] * 12
    win = {(y, m): i for i, (y, m) in enumerate(_window_months())}
    total = 0
    months = [0] * 12
    for row in rows:
        d = datetime.fromtimestamp(row[0])
        i = win.get((d.year, d.month))
        if i is None:
            continue
        months[i] += row[1]
        total += row[1]
    return total, months


def _month_top_covers(month_uid_time):
    """某月各游戏按当月时长降序 -> [(uid, 秒, 封面)]，跳过无封面的。"""
    out = []
    for u, t in sorted(month_uid_time.items(), key=lambda x: -x[1]):
        img = getuidimage(u)
        if img:
            out.append((u, t, img))
    return out


def _label_counts(labels):
    """{label: [img,...]} -> [{name, count}]，按出现次数降序。"""
    out = []
    for name, imgs in labels.items():
        if name and imgs:
            out.append(dict(name=name, count=len(imgs)))
    out.sort(key=lambda x: -x["count"])
    return out


def _calendar_days(everydays):
    """日历热力图：{YYYY-MM-DD: hours}（近 12 个月）。"""
    out = {}
    for info in everydays.values():
        for d, t in info.items():
            k = datetime.fromtimestamp(d).strftime("%Y-%m-%d")
            out[k] = out.get(k, 0) + t / 3600
    return {k: round(v, 2) for k, v in out.items()}


def yearsummary(self, basel: QHBoxLayout):
    import json
    allinfos = gobject.base.somedatabase.all()  # {uid:[[s,e]]}
    yearinfos = getthisyearinfo(allinfos)  # {uid:[[s,e]]}
    everytimes = calc_uid_times(yearinfos)  # {uid:time}
    everydays = geteverygameeveryday(yearinfos)  # {uid:{day_tms:time}}
    everymonth = group_by_month(everydays)  # {uid:{month:time}}
    everymonth_uid_time = everymonths_game_images(everymonth)  # {month:{uid:time}}
    everymonth_time = {k: sum(v.values()) for k, v in everymonth_uid_time.items()}
    developer, webtags = getallgamelabels(yearinfos)
    labels, hours, _years = _month_series(everymonth_time)
    best_streak, cur_streak = _streaks(everydays)
    words, words_m = _wordcount_thisyear(gobject.base.somedatabase)
    sessions, avg_session, longest_session = _session_stats(yearinfos)
    total_h = sum(everytimes.values()) / 3600
    days = have_game_days_count(everydays)
    from myutils.utils import nowisdark
    from myutils.config import getlanguse
    from language import Languages

    data = dict(
        year=_window_months()[-1][0],
        dark=nowisdark(),
        lang="zh" if getlanguse() in (Languages.Chinese, Languages.TradChinese) else "en",
        games=len(everytimes),
        hours=round(total_h, 1),
        days=days,
        avg_per_day=round(total_h / days, 2) if days else 0,
        avg_per_game=round(total_h / len(everytimes), 1) if everytimes else 0,
        words=words, words_m=words_m,
        sessions=sessions, avg_session=avg_session, longest_session=longest_session,
        streak_best=best_streak, streak_now=cur_streak,
        months=labels, month_hours=hours,
        hour_hist=_hour_histogram(yearinfos),
        weekday_hours=_weekday_histogram(everydays),
        calendar=_calendar_days(everydays),
        top=_top_games(everytimes, everymonth_uid_time, yearinfos),
        # 每月前 4：{title,image,hours}（按当月时长降序）。没有封面的
        # 游戏不进卡片（只有文字会很空）
        top_month={
            str(m): [
                dict(title=_game_title(u), image=img, hours=round(t / 3600, 1))
                for u, t, img in _month_top_covers(v)
            ][:4]
            for m, v in everymonth_uid_time.items()
        },
        developers=_label_counts(developer),
        tags=_label_counts(webtags),
    )
    with open(
        r"LunaTranslator\htmlcode/yearsummary/yearsummary.value.js", "w", encoding="utf8"
    ) as ff2:
        ff2.write("window.__YEAR__=" + json.dumps(data, ensure_ascii=False) + ";\n")

    link = os.path.abspath(r"LunaTranslator\htmlcode/yearsummary/yearsummary.html")
    try:
        _ = WebviewWidget(self)
        _.navigate(link)
    except:
        _ = QWidget()
        os.startfile(link)
    basel.addWidget(_)
