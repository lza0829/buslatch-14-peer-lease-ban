import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";
import Table from "../Table.jsx";

export default function 租约簿() {
  const [rows, setRows] = useState([]);
  const reload = () => 取("/租约簿").then(setRows);
  useEffect(() => { reload(); }, []);
  return (
    <div>
      <h1 className="题">租约簿</h1>
      <p className="述">
        租约号板前缀与板号同源（租约-板号-尾号）。权威只看「板号」字段，
        不看总线名字符串相似；邻板前缀租约写入本板占用即红「邻板租约」。
      </p>
      <div className="行"><button className="次" onClick={reload}>刷新</button></div>
      <Table rows={rows} />
    </div>
  );
}
