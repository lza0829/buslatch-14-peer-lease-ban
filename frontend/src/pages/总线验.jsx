import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";
import Table from "../Table.jsx";

export default function 总线验() {
  const [v, setV] = useState(null);
  const reload = () => 取("/总线验").then(setV);
  useEffect(() => { reload(); }, []);
  return (
    <div>
      <h1 className="题">总线验</h1>
      <p className="述">
        占用态、开会话、有效租约三方同票。租板核证回交本板号、租约板号、租约号、核对位；
        租约板号与总线板号对拍，邻板租约错码同屏。
      </p>
      <div className="行"><button className="次" onClick={reload}>重新核证</button></div>
      {v && (
        <>
          <p className={v.核对位 ? "通" : "断"}>{v.核对位 ? "核对位通过" : "核对位失败"}</p>
          <div className="格">
            <div className="格项"><b>{v.占用总线数}</b><span>占用总线数</span></div>
            <div className="格项"><b>{v.开会话数}</b><span>开会话数</span></div>
            <div className="格项"><b>{v.有效租约数}</b><span>有效租约数</span></div>
          </div>
          <h2 className="题" style={{ fontSize: "1rem", marginTop: "1rem" }}>租板核证（租约板号对拍总线板号）</h2>
          {v.租板核?.length
            ? <Table rows={v.租板核.map((r) => ({ ...r, 核对位: r.核对位 ? "绿" : "红" }))} />
            : <p className="空">暂无占用台</p>}
          {!!v.问题?.length && <pre className="码">{v.问题.join("\n")}</pre>}
        </>
      )}
    </div>
  );
}
