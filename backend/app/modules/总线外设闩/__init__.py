"""板级总线占用租约与驱动会话主链。"""
from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone

from app.modules import 邻板租约禁串


class 闩异常(Exception):
    pass


def 现在() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 新号(前缀: str) -> str:
    return f"{前缀}-{uuid.uuid4().hex[:10]}"


def 租约号(板号: str) -> str:
    """租约号板前缀与板号同源：租约-{板号}-{随机}，页上可点验。"""
    return f"{邻板租约禁串.租约板号前缀(板号)}{uuid.uuid4().hex[:10]}"


def 初始化(c) -> None:
    c.executescript(
        """
CREATE TABLE IF NOT EXISTS 板卡册 (
  板号 TEXT PRIMARY KEY,
  名 TEXT NOT NULL,
  入册时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 总线台 (
  总线键 TEXT PRIMARY KEY,
  板号 TEXT NOT NULL,
  总线名 TEXT NOT NULL,
  协议 TEXT NOT NULL,
  占用态 TEXT NOT NULL DEFAULT '空闲',
  持有租约 TEXT NOT NULL DEFAULT '',
  冻结 TEXT NOT NULL DEFAULT '否',
  更新时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 外设册 (
  外设号 TEXT PRIMARY KEY,
  板号 TEXT NOT NULL,
  总线键 TEXT NOT NULL,
  名 TEXT NOT NULL,
  地址摘要 TEXT NOT NULL,
  入册时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 租约簿 (
  租约号 TEXT PRIMARY KEY,
  板号 TEXT NOT NULL DEFAULT '',
  总线键 TEXT NOT NULL,
  持有会话 TEXT NOT NULL,
  世代 INTEGER NOT NULL DEFAULT 1,
  态 TEXT NOT NULL DEFAULT '有效',
  开时 TEXT NOT NULL,
  释时 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 会话廊 (
  会话号 TEXT PRIMARY KEY,
  外设号 TEXT NOT NULL,
  总线键 TEXT NOT NULL,
  租约号 TEXT NOT NULL DEFAULT '',
  态 TEXT NOT NULL DEFAULT '关',
  幂等键 TEXT NOT NULL DEFAULT '',
  开时 TEXT NOT NULL DEFAULT '',
  关时 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 冲突账 (
  冲突号 TEXT PRIMARY KEY,
  总线键 TEXT NOT NULL,
  败方会话 TEXT NOT NULL,
  胜出租约 TEXT NOT NULL DEFAULT '',
  错码 TEXT NOT NULL,
  记时 TEXT NOT NULL
);
"""
    )
    _迁移租约板号(c)


def _迁移租约板号(c) -> None:
    """旧库租约簿补权威板号列（按总线台回钉），新库为空操作。"""
    cols = {r[1] for r in c.execute("PRAGMA table_info(租约簿)").fetchall()}
    if "板号" not in cols:
        c.execute("ALTER TABLE 租约簿 ADD COLUMN 板号 TEXT NOT NULL DEFAULT ''")
        c.execute(
            "UPDATE 租约簿 SET 板号=COALESCE("
            "(SELECT 板号 FROM 总线台 WHERE 总线台.总线键=租约簿.总线键), '')"
        )


def 演示复位(c) -> dict:
    初始化(c)
    for t in ("冲突账", "会话廊", "租约簿", "外设册", "总线台", "板卡册"):
        c.execute(f"DELETE FROM {t}")
    ts = 现在()
    c.execute("INSERT INTO 板卡册(板号,名,入册时) VALUES(?,?,?)", ("板甲", "主控板甲", ts))
    c.execute("INSERT INTO 板卡册(板号,名,入册时) VALUES(?,?,?)", ("板乙", "扩展板乙", ts))
    buses = [
        ("板甲:SPI0", "板甲", "SPI0", "SPI"),
        ("板甲:I2C1", "板甲", "I2C1", "I2C"),
        ("板甲:UART0", "板甲", "UART0", "UART"),
        ("板乙:SPI0", "板乙", "SPI0", "SPI"),
    ]
    for 键, 板, 名, 协议 in buses:
        c.execute(
            "INSERT INTO 总线台(总线键,板号,总线名,协议,占用态,持有租约,冻结,更新时) VALUES(?,?,?,?,?,?,?,?)",
            (键, 板, 名, 协议, "空闲", "", "否", ts),
        )
    peri = [
        ("外设闪存", "板甲", "板甲:SPI0", "片外闪存", "0x00"),
        ("外设传感", "板甲", "板甲:I2C1", "温湿度", "0x40"),
        ("外设串口屏", "板甲", "板甲:UART0", "串口屏", "tty"),
        ("外设乙闪", "板乙", "板乙:SPI0", "乙板闪存", "0x00"),
    ]
    for 号, 板, 键, 名, 址 in peri:
        c.execute(
            "INSERT INTO 外设册(外设号,板号,总线键,名,地址摘要,入册时) VALUES(?,?,?,?,?,?)",
            (号, 板, 键, 名, 址, ts),
        )
    c.commit()
    return 总览(c)


def 总览(c) -> dict:
    return {
        "板卡数": c.execute("SELECT COUNT(*) FROM 板卡册").fetchone()[0],
        "总线数": c.execute("SELECT COUNT(*) FROM 总线台").fetchone()[0],
        "外设数": c.execute("SELECT COUNT(*) FROM 外设册").fetchone()[0],
        "占用总线": c.execute("SELECT COUNT(*) FROM 总线台 WHERE 占用态='占用'").fetchone()[0],
        "开会话": c.execute("SELECT COUNT(*) FROM 会话廊 WHERE 态='开'").fetchone()[0],
        "有效租约": c.execute("SELECT COUNT(*) FROM 租约簿 WHERE 态='有效'").fetchone()[0],
        "冲突行": c.execute("SELECT COUNT(*) FROM 冲突账").fetchone()[0],
    }


def _记失败闭(c, 总线键: str, 外设号: str, 会话号: str, 胜出租约: str, 错码: str, 幂等键: str, ts: str) -> None:
    """失败闭留痕：败方会话落「关」、冲突账记错码。不写任何占用绿。"""
    c.execute(
        "INSERT INTO 会话廊(会话号,外设号,总线键,租约号,态,幂等键,开时,关时) VALUES(?,?,?,?,?,?,?,?)",
        (会话号, 外设号, 总线键, "", "关", 幂等键 or "", "", ts),
    )
    c.execute(
        "INSERT INTO 冲突账(冲突号,总线键,败方会话,胜出租约,错码,记时) VALUES(?,?,?,?,?,?)",
        (新号("冲突"), 总线键, 会话号, 胜出租约, 错码, ts),
    )


def 开会话(c, 外设号: str, 幂等键: str = "", 持租约号: str = "") -> dict:
    p = c.execute("SELECT * FROM 外设册 WHERE 外设号=?", (外设号,)).fetchone()
    if not p:
        raise 闩异常("外设不存在")
    if 幂等键 and not 持租约号:
        old = c.execute(
            "SELECT * FROM 会话廊 WHERE 幂等键=? AND 态='开'", (幂等键,)
        ).fetchone()
        if old:
            return dict(old)
    bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (p["总线键"],)).fetchone()
    if not bus:
        raise 闩异常("总线不存在")
    if bus["冻结"] == "是":
        raise 闩异常("总线已冻结")
    本板号 = bus["板号"]
    ts = 现在()
    try:
        if 持租约号:
            # 同票租板臂：开写口先对拍租约权威板号/总线键，不看总线名字符串相似。
            try:
                t = 邻板租约禁串.同票核(c, 持租约号, p["总线键"], 本板号)
            except 邻板租约禁串.邻租异常 as e:
                _记失败闭(c, p["总线键"], 外设号, 新号("会话"), 持租约号, e.错码, 幂等键, ts)
                c.commit()
                raise
            if t["态"] != "待领":
                错码 = 邻板租约禁串.错码租约无证
                _记失败闭(c, p["总线键"], 外设号, 新号("会话"), 持租约号, 错码, 幂等键, ts)
                c.commit()
                raise 邻板租约禁串.邻租异常(错码, f"租约{持租约号}态={t['态']}，撕证后再开整拒")
            if bus["占用态"] == "占用":
                _记失败闭(c, p["总线键"], 外设号, 新号("会话"), bus["持有租约"], "总线已占用", 幂等键, ts)
                c.commit()
                raise 闩异常("总线已占用")
            会话号 = 新号("会话")
            c.execute(
                "UPDATE 租约簿 SET 态=?, 持有会话=? WHERE 租约号=?",
                ("有效", 会话号, 持租约号),
            )
            c.execute(
                "INSERT INTO 会话廊(会话号,外设号,总线键,租约号,态,幂等键,开时,关时) VALUES(?,?,?,?,?,?,?,?)",
                (会话号, 外设号, p["总线键"], 持租约号, "开", 幂等键 or "", ts, ""),
            )
            c.execute(
                "UPDATE 总线台 SET 占用态=?, 持有租约=?, 更新时=? WHERE 总线键=?",
                ("占用", 持租约号, ts, p["总线键"]),
            )
            c.commit()
            return {
                "会话号": 会话号,
                "租约号": 持租约号,
                "租约板号": t["板号"],
                "本板号": 本板号,
                "总线键": p["总线键"],
                "态": "开",
            }
        if bus["占用态"] == "占用" and bus["持有租约"]:
            _记失败闭(c, p["总线键"], 外设号, 新号("会话"), bus["持有租约"], "总线已占用", 幂等键, ts)
            c.commit()
            raise 闩异常("总线已占用")
        会话号 = 新号("会话")
        约号 = 租约号(本板号)
        c.execute(
            "INSERT INTO 租约簿(租约号,板号,总线键,持有会话,世代,态,开时,释时) VALUES(?,?,?,?,?,?,?,?)",
            (约号, 本板号, p["总线键"], 会话号, 1, "有效", ts, ""),
        )
        c.execute(
            "INSERT INTO 会话廊(会话号,外设号,总线键,租约号,态,幂等键,开时,关时) VALUES(?,?,?,?,?,?,?,?)",
            (会话号, 外设号, p["总线键"], 约号, "开", 幂等键 or "", ts, ""),
        )
        c.execute(
            "UPDATE 总线台 SET 占用态=?, 持有租约=?, 更新时=? WHERE 总线键=?",
            ("占用", 约号, ts, p["总线键"]),
        )
        c.commit()
        return {
            "会话号": 会话号,
            "租约号": 约号,
            "租约板号": 本板号,
            "本板号": 本板号,
            "总线键": p["总线键"],
            "态": "开",
        }
    except sqlite3.Error:
        # 半截串写回滚：提交前任何写失败，整笔撤销，禁幽灵开。
        c.rollback()
        raise


def 关会话(c, 会话号: str) -> dict:
    s = c.execute("SELECT * FROM 会话廊 WHERE 会话号=?", (会话号,)).fetchone()
    if not s:
        raise 闩异常("会话不存在")
    if s["态"] != "开":
        raise 闩异常("会话未开")
    ts = 现在()
    租约号 = s["租约号"]
    c.execute(
        "UPDATE 会话廊 SET 态=?, 关时=? WHERE 会话号=?",
        ("关", ts, 会话号),
    )
    if 租约号:
        c.execute(
            "UPDATE 租约簿 SET 态=?, 释时=? WHERE 租约号=?",
            ("已释", ts, 租约号),
        )
        bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (s["总线键"],)).fetchone()
        if bus and bus["持有租约"] == 租约号:
            c.execute(
                "UPDATE 总线台 SET 占用态=?, 持有租约=?, 更新时=? WHERE 总线键=?",
                ("空闲", "", ts, s["总线键"]),
            )
    c.commit()
    return {"会话号": 会话号, "态": "关", "释租约": 租约号}


def 演示占线(c) -> dict:
    演示复位(c)
    return 开会话(c, "外设闪存")


def 演示发票(c, 外设号: str) -> dict:
    """邻板湾夹具口：按外设所在板/总线先开一张待领租约，租约号带本板前缀。

    用于点验「持本板租约开写绿 / 持邻板租约红」。
    """
    p = c.execute("SELECT * FROM 外设册 WHERE 外设号=?", (外设号,)).fetchone()
    if not p:
        raise 闩异常("外设不存在")
    bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (p["总线键"],)).fetchone()
    if not bus:
        raise 闩异常("总线不存在")
    ts = 现在()
    约号 = 租约号(bus["板号"])
    c.execute(
        "INSERT INTO 租约簿(租约号,板号,总线键,持有会话,世代,态,开时,释时) VALUES(?,?,?,?,?,?,?,?)",
        (约号, bus["板号"], p["总线键"], "", 1, "待领", ts, ""),
    )
    c.commit()
    return {
        "租约号": 约号,
        "租约板号": bus["板号"],
        "总线键": p["总线键"],
        "态": "待领",
    }


def 核证(c) -> dict:
    占用 = [
        dict(r)
        for r in c.execute("SELECT * FROM 总线台 WHERE 占用态='占用'").fetchall()
    ]
    开 = [
        dict(r)
        for r in c.execute("SELECT * FROM 会话廊 WHERE 态='开'").fetchall()
    ]
    租 = [
        dict(r)
        for r in c.execute("SELECT * FROM 租约簿 WHERE 态='有效'").fetchall()
    ]
    问题 = []
    租映射 = {r["租约号"]: r for r in 租}
    开会话映射 = {r["会话号"]: r for r in 开}
    for b in 占用:
        租约号 = b["持有租约"]
        if not 租约号 or 租约号 not in 租映射:
            问题.append(f"总线{b['总线键']}占用但无有效租约")
            continue
        t = 租映射[租约号]
        if t["总线键"] != b["总线键"]:
            问题.append(f"租约{租约号}总线键漂移")
        if t["持有会话"] not in 开会话映射:
            问题.append(f"租约{租约号}持有会话未开")
        else:
            s = 开会话映射[t["持有会话"]]
            if s["租约号"] != 租约号:
                问题.append(f"会话{s['会话号']}租约号不一致")
            if s["总线键"] != b["总线键"]:
                问题.append(f"会话{s['会话号']}总线键不一致")
    for s in 开:
        if not s["租约号"] or s["租约号"] not in 租映射:
            问题.append(f"开会话{s['会话号']}无有效租约")
        else:
            t = 租映射[s["租约号"]]
            if t["板号"] != _会话本板号(c, s):
                问题.append(f"会话{s['会话号']}租约板号与本板总线键不同票")
    for t in 租:
        bus = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", (t["总线键"],)).fetchone()
        if not bus or bus["占用态"] != "占用" or bus["持有租约"] != t["租约号"]:
            问题.append(f"有效租约{t['租约号']}未反映在总线占用")
        elif t["板号"] != bus["板号"]:
            问题.append(f"租约{t['租约号']}板号{t['板号']}≠总线板号{bus['板号']}（邻板租约）")
    租板核 = 邻板租约禁串.租板核证(c)
    for r in 租板核:
        if not r["核对位"]:
            问题.append(
                f"租板核失败：总线{r['总线键']}本板{r['本板号']}≠租约板{r['租约板号']}"
            )
    return {
        "核对位": len(问题) == 0,
        "问题": 问题,
        "占用总线数": len(占用),
        "开会话数": len(开),
        "有效租约数": len(租),
        "租板核": 租板核,
    }


def _会话本板号(c, s) -> str:
    bus = c.execute("SELECT 板号 FROM 总线台 WHERE 总线键=?", (s["总线键"],)).fetchone()
    return bus["板号"] if bus else ""
