import React, { useEffect, useState } from "react";
import { listAppointments, listPets, listVets, createAppointment } from "./api.js";

const STATUS_TEXT = {
  booked: "已挂号",
  "checked-in": "已签到",
  done: "已就诊",
  cancelled: "已取消",
  "no-show": "爽约",
};

const TYPE_TEXT = { CONSULT: "门诊", VACCINE: "疫苗", SURGERY: "手术" };

const SLOTS = [540, 600, 660, 720, 780, 840, 900, 960, 1020, 1080];

function hhmm(min) {
  const h = String(Math.floor(min / 60)).padStart(2, "0");
  const m = String(min % 60).padStart(2, "0");
  return h + ":" + m;
}

export default function App() {
  const [rows, setRows] = useState([]);
  const [pets, setPets] = useState([]);
  const [vets, setVets] = useState([]);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    petId: "P-01",
    vetId: "V-01",
    date: "2026-12-23",
    startMin: 540,
    type: "CONSULT",
  });

  async function load() {
    try {
      const res = await listAppointments({});
      setRows(res.items);
      const p = await listPets({});
      setPets(p.items);
      const v = await listVets();
      setVets(v.items);
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => { load(); }, []);

  async function submit() {
    try {
      await createAppointment({
        petId: form.petId,
        vetId: form.vetId,
        date: form.date,
        startMin: Number(form.startMin),
        type: form.type,
      });
      setError("");
      await load();
    } catch (e) {
      setError((e.code || "") + " " + e.message);
    }
  }

  return (
    <main>
      <h1>vetcare 宠物诊所 · 预约挂号台</h1>
      {error ? <p role="alert">{error}</p> : null}

      <section>
        <h2>挂号表单</h2>
        <label>宠物
          <select value={form.petId} onChange={(e) => setForm({ ...form, petId: e.target.value })}>
            {pets.map((p) => <option key={p.id} value={p.id}>{p.id} {p.name}</option>)}
          </select>
        </label>
        <label>医生
          <select value={form.vetId} onChange={(e) => setForm({ ...form, vetId: e.target.value })}>
            {vets.map((v) => <option key={v.id} value={v.id}>{v.id} {v.name}</option>)}
          </select>
        </label>
        <label>日期
          <input type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} />
        </label>
        <label>时段
          <select value={form.startMin} onChange={(e) => setForm({ ...form, startMin: e.target.value })}>
            {SLOTS.map((s) => <option key={s} value={s}>{hhmm(s)}</option>)}
          </select>
        </label>
        <label>类型
          <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
            {Object.keys(TYPE_TEXT).map((t) => <option key={t} value={t}>{TYPE_TEXT[t]}</option>)}
          </select>
        </label>
        <button onClick={submit}>提交挂号</button>
      </section>

      <table>
        <thead>
          <tr><th>预约号</th><th>宠物</th><th>医生</th><th>日期</th><th>时段</th><th>类型</th><th>状态</th></tr>
        </thead>
        <tbody>
          {rows.map((a) => (
            <tr key={a.id}>
              <td>{a.id}</td>
              <td>{a.petId}</td>
              <td>{a.vetId}</td>
              <td>{a.date}</td>
              <td>{hhmm(a.startMin)}–{hhmm(a.endMin)}</td>
              <td>{TYPE_TEXT[a.type] || a.type}</td>
              <td>{STATUS_TEXT[a.status] || a.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}
