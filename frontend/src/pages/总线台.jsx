import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";
import Table from "../Table.jsx";

export default function 总线台() {
  const [rows, setRows] = useState([]);
  const reload = () => 取("/总线台").then(setRows);
  useEffect(() => { reload(); }, []);
  return (
    <div>
      <h1 className="题">总线台</h1>
      <p className="述">每条总线的板号、协议、占用态与持有租约。占用绿必须对得上本板号同票有效租约；租约板前缀属邻板即红。</p>
      <div className="行"><button className="次" onClick={reload}>刷新</button></div>
      <Table rows={rows} />
    </div>
  );
}
