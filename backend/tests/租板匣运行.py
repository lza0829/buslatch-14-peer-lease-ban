"""租板夹具通用运行器：读 fixtures 下两匣 JSON，逐步驱动 HTTP 口并断言。"""
from __future__ import annotations

import json
import pathlib

夹具根 = pathlib.Path(__file__).resolve().parent.parent.parent / "fixtures"


class 匣运行:
    def __init__(self, client):
        self.c = client
        self.存: dict = {}
        self.最近红 = None

    def _取号(self, 名: str) -> str:
        return self.存[名]

    def _台行(self, 总线键: str) -> dict:
        for r in self.c.get("/总线台").json():
            if r["总线键"] == 总线键:
                return r
        raise AssertionError(f"总线台无{总线键}")

    def _最新冲突(self) -> dict:
        rows = self.c.get("/冲突账").json()
        return rows[0]

    def _冲突行(self) -> list[dict]:
        return self.c.get("/冲突账").json()

    def _无幽灵开(self) -> None:
        会话 = self.c.get("/会话廊").json()
        租约 = {r["租约号"]: r for r in self.c.get("/租约簿").json()}
        台 = {r["总线键"]: r for r in self.c.get("/总线台").json()}
        for s in 会话:
            if s["态"] != "开":
                continue
            assert s["租约号"], f"幽灵开：开会话{s['会话号']}无租约号"
            t = 租约.get(s["租约号"])
            assert t and t["态"] == "有效", f"幽灵开：租约{s['租约号']}非有效"
            b = 台[s["总线键"]]
            assert t["板号"] == b["板号"], (
                f"幽灵开：租约板号{t['板号']}≠总线板号{b['板号']}"
            )
            assert b["占用态"] == "占用" and b["持有租约"] == s["租约号"]

    def 跑(self, 名: str) -> None:
        匣 = json.loads((夹具根 / 名).read_text(encoding="utf-8"))
        for 步 in 匣["步骤"]:
            self._一步(步)

    def _一步(self, 步: dict) -> None:
        动 = 步.get("动作")
        if 动 == "复位":
            assert self.c.post("/演示/复位").status_code == 200
            self.存.clear()
            return
        if 动 == "发票":
            r = self.c.post("/演示/发票", json={"外设号": 步["外设号"]})
            assert r.status_code == 200, r.text
            self.存[步["存"]] = r.json()
            return
        if 动 == "开":
            body = {"外设号": 步["外设号"]}
            if "租约号存" in 步:
                body["租约号"] = self.存[步["租约号存"]]["租约号"]
            elif "租约号" in 步:
                body["租约号"] = 步["租约号"]
            前号 = {x["冲突号"] for x in self._冲突行()} if "断言红" in 步 else set()
            r = self.c.post("/会话廊/开", json=body)
            if "断言红" in 步:
                assert r.status_code == 409, r.text
                detail = r.json()["detail"]
                assert detail["错码"] == 步["断言红"], r.text
                self.最近红 = detail
                self.存[步["存"]] = detail
                # 精确定位本笔留痕：同秒时间戳排序不稳，按冲突号集合差取新增行。
                新行 = [x for x in self._冲突行() if x["冲突号"] not in 前号]
                assert 新行 and all(x["错码"] == 步["断言红"] for x in 新行)
                assert any(x["胜出租约"] == body["租约号"] for x in 新行)
            else:
                assert r.status_code == 200, r.text
                self.存[步["存"]] = r.json()
            return
        if 动 == "关":
            s = self.存[步["会话存"]]
            r = self.c.post("/会话廊/关", json={"会话号": s["会话号"]})
            assert r.status_code == 200, r.text
            return
        if 动 == "手改前缀":
            源 = self.存[步["源存"]]["租约号"]
            尾 = 源.split("-", 2)[2]
            self.存[步["存"]] = {"租约号": f"租约-{步['板号']}-{尾}"}
            return
        self._断言(步)

    def _断言(self, 步: dict) -> None:
        类 = 步.get("断言")
        if 类 == "字段同":
            assert self.存[步["存"]][步["字段"]] == 步["期望"]
        elif 类 == "前缀同":
            assert self.存[步["存"]]["租约号"].startswith(f"租约-{步['板号']}-")
        elif 类 == "绿":
            assert self.存[步["存"]][步["字段"]] == 步["期望"]
        elif 类 == "占用绿":
            b = self._台行(步["总线键"])
            约号 = self.存[步["租约号存"]]["租约号"]
            assert b["占用态"] == "占用" and b["持有租约"] == 约号
        elif 类 == "占用空闲":
            b = self._台行(步["总线键"])
            assert b["占用态"] == "空闲" and b["持有租约"] == ""
        elif 类 == "核证通过":
            v = self.c.get("/总线验").json()
            assert v["核对位"] is True, v["问题"]
            assert all(r["核对位"] for r in v["租板核"])
        elif 类 == "无幽灵开":
            self._无幽灵开()
        elif 类 == "冲突记错码":
            assert any(r["错码"] == 步["错码"] for r in self._冲突行())
        elif 类 == "前缀手改整拒":
            改号 = self.存["改号"]["租约号"]
            assert all(r["租约号"] != 改号 for r in self.c.get("/租约簿").json())
        else:
            raise AssertionError(f"未知断言{步}")
