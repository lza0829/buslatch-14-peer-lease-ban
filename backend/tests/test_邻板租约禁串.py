"""邻板租约禁串 · 同票租板臂测试。

两匣分册断言：
- 租板同票匣：本板前缀租约开写绿，租约板号与总线板号对拍；
- 租板缺口匣：撕证后再串、邻板租约号、板前缀手改一律红，失败闭无幽灵开。
另含半截串写回滚直写测试与同名总线权威字段测试。
"""
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules import 邻板租约禁串, 总线外设闩
from tests.租板匣运行 import 匣运行


def test_租板同票匣_本板租约开写绿():
    with TestClient(app) as client:
        匣运行(client).跑("租板同票匣.json")


def test_租板缺口匣_串租约全红且失败闭():
    with TestClient(app) as client:
        匣运行(client).跑("租板缺口匣.json")


def test_核证回交本板号租约板号租约号核对位():
    with TestClient(app) as client:
        client.post("/演示/复位")
        票 = client.post("/演示/发票", json={"外设号": "外设闪存"}).json()
        client.post(
            "/会话廊/开", json={"外设号": "外设闪存", "租约号": 票["租约号"]}
        )
        v = client.get("/总线验").json()
        assert v["核对位"] is True
        核 = next(r for r in v["租板核"] if r["总线键"] == "板甲:SPI0")
        assert 核["本板号"] == "板甲"
        assert 核["租约板号"] == "板甲"
        assert 核["租约号"] == 票["租约号"]
        assert 核["核对位"] is True


def test_看租约板字段不看总线名字符串相似():
    """板乙 SPI0 与板甲 SPI0 总线名完全相同，权威只认租约簿板号字段。"""
    with TestClient(app) as client:
        client.post("/演示/复位")
        乙票 = client.post("/演示/发票", json={"外设号": "外设乙闪"}).json()
        assert 乙票["租约板号"] == "板乙"
        r = client.post(
            "/会话廊/开", json={"外设号": "外设闪存", "租约号": 乙票["租约号"]}
        )
        assert r.status_code == 409
        assert r.json()["detail"]["错码"] == 邻板租约禁串.错码邻板租约
        b = next(x for x in client.get("/总线台").json() if x["总线键"] == "板甲:SPI0")
        assert b["占用态"] == "空闲" and b["持有租约"] == ""
        assert client.get("/冲突账").json()[0]["错码"] == "邻板租约"
        assert client.get("/总线验").json()["核对位"] is True


def test_撕证后再开不得挂邻板租约且本板占用不绿():
    with TestClient(app) as client:
        client.post("/演示/复位")
        票 = client.post("/演示/发票", json={"外设号": "外设闪存"}).json()
        s = client.post(
            "/会话廊/开", json={"外设号": "外设闪存", "租约号": 票["租约号"]}
        ).json()
        assert s["态"] == "开"
        client.post("/会话廊/关", json={"会话号": s["会话号"]})
        r = client.post(
            "/会话廊/开", json={"外设号": "外设闪存", "租约号": 票["租约号"]}
        )
        assert r.status_code == 409
        assert r.json()["detail"]["错码"] == 邻板租约禁串.错码租约无证
        b = next(x for x in client.get("/总线台").json() if x["总线键"] == "板甲:SPI0")
        assert b["占用态"] == "空闲"
        assert all(x["态"] != "开" for x in client.get("/会话廊").json())
        assert client.get("/总线验").json()["核对位"] is True


def test_租约号板前缀手改整拒():
    with TestClient(app) as client:
        client.post("/演示/复位")
        乙票 = client.post("/演示/发票", json={"外设号": "外设乙闪"}).json()
        尾 = 乙票["租约号"].split("-", 2)[2]
        改号 = f"租约-板甲-{尾}"
        r = client.post(
            "/会话廊/开", json={"外设号": "外设闪存", "租约号": 改号}
        )
        assert r.status_code == 409
        assert r.json()["detail"]["错码"] == 邻板租约禁串.错码租约无证
        assert all(x["租约号"] != 改号 for x in client.get("/租约簿").json())


def test_半截串写提交失败整笔回滚无幽灵开(monkeypatch):
    """已落开未提交时让 commit 抛错：拉起禁幽灵开，占用不得转绿。"""
    with TestClient(app) as client:
        client.post("/演示/复位")
        票 = client.post("/演示/发票", json={"外设号": "外设闪存"}).json()
        from app.db import 连接 as 原连接
        真连接 = 原连接

        class 炸连接:
            def __init__(self, *a, **k):
                self._真 = 真连接(*a, **k)

            def commit(self):
                raise sqlite3.OperationalError("模拟半截提交失败")

            def __getattr__(self, 名):
                return getattr(self._真, 名)

        import app.routers.核心 as 路由
        monkeypatch.setattr(路由, "连接", 炸连接)
        with pytest.raises(sqlite3.OperationalError):
            client.post(
                "/会话廊/开", json={"外设号": "外设闪存", "租约号": 票["租约号"]}
            )
        monkeypatch.undo()

    # 新连接核验：无开会话、台仍空闲、租约仍待领且持有会话为空。
    c = 真连接()
    try:
        assert c.execute("SELECT COUNT(*) FROM 会话廊 WHERE 态='开'").fetchone()[0] == 0
        b = c.execute("SELECT * FROM 总线台 WHERE 总线键=?", ("板甲:SPI0",)).fetchone()
        assert b["占用态"] == "空闲" and b["持有租约"] == ""
        t = c.execute("SELECT * FROM 租约簿 WHERE 租约号=?", (票["租约号"],)).fetchone()
        assert t["态"] == "待领" and t["持有会话"] == ""
        assert 总线外设闩.核证(c)["核对位"] is True
    finally:
        c.close()
