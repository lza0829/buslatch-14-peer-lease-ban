import React, { useEffect, useState } from "react";
import { 取, 递 } from "../api.js";
import Table from "../Table.jsx";

export default function 会话廊() {
  const [rows, setRows] = useState([]);
  const [外设号, set外设号] = useState("外设闪存");
  const [租约号, set租约号] = useState("");
  const [err, setErr] = useState("");
  const [回包, set回包] = useState(null);
  const reload = () => 取("/会话廊").then(setRows);
  useEffect(() => { reload(); }, []);
  const 开 = () => {
    setErr("");
    set回包(null);
    递("/会话廊/开", { 外设号, 租约号: 租约号.trim() })
      .then((r) => { set回包(r); reload(); })
      .catch((e) => { setErr(String(e.message || e)); reload(); });
  };
  const 关 = (会话号) => {
    setErr("");
    递("/会话廊/关", { 会话号 }).then(reload).catch((e) => setErr(String(e.message || e)));
  };
  return (
    <div>
      <h1 className="题">会话廊</h1>
      <p className="述">
        同票租板臂：开写体租约号板前缀属邻板则回包「邻板租约」，禁止只比总线名相似；
        本板前缀开写绿。留空则走主链自发本板租约。板前缀手改整拒。
      </p>
      {err && <pre className="码">{err}</pre>}
      {回包 && (
        <pre className="通">
          {`开写绿：本板号=${回包.本板号} 租约板号=${回包.租约板号} 租约号=${回包.租约号}`}
        </pre>
      )}
      <div className="行">
        <input value={外设号} onChange={(e) => set外设号(e.target.value)} placeholder="外设号"
          style={{ background: "#0d1b26", color: "#d8e8ef", border: "1px solid #1c3342", padding: "0.45rem 0.6rem" }} />
        <input value={租约号} onChange={(e) => set租约号(e.target.value)} placeholder="租约号（留空自发本板租约）"
          style={{ background: "#0d1b26", color: "#d8e8ef", border: "1px solid #1c3342", padding: "0.45rem 0.6rem", minWidth: "20rem" }} />
        <button className="主钮" onClick={开}>开会话</button>
        <button className="次" onClick={reload}>刷新</button>
      </div>
      <Table rows={rows} />
      <div className="行" style={{ marginTop: "0.8rem" }}>
        {rows.filter((r) => r.态 === "开").map((r) => (
          <button key={r.会话号} className="次" onClick={() => 关(r.会话号)}>关闭 {r.会话号}</button>
        ))}
      </div>
    </div>
  );
}
