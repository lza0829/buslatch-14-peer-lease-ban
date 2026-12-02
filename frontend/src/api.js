const 基 = "/api";

async function 拆错(r) {
  const 文 = await r.text();
  try {
    const j = JSON.parse(文);
    if (j.detail && typeof j.detail === "object") {
      return new Error(`${j.detail.错码}｜${j.detail.讯}`);
    }
    return new Error(typeof j.detail === "string" ? j.detail : 文);
  } catch {
    return new Error(文);
  }
}

export async function 取(path) {
  const r = await fetch(基 + path);
  if (!r.ok) throw await 拆错(r);
  return r.json();
}

export async function 递(path, body) {
  const r = await fetch(基 + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body ?? {}),
  });
  if (!r.ok) throw await 拆错(r);
  return r.json();
}
