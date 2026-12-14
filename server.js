// Backend «Дневник тренировок»: Bun + SQLite, REST API, сессии, роли.
import { Database } from "bun:sqlite";

const DB_FILE = process.env.DB_FILE || "dnevnik.db";
const PORT = Number(process.env.PORT) || 3210;
const SESSION_DAYS = 7;

const db = new Database(DB_FILE, { create: true });
db.exec("PRAGMA foreign_keys = ON;");
db.exec(await Bun.file(new URL("./schema.sql", import.meta.url)).text());


const json = (data, status = 200, extra = {}) =>
  new Response(data === null ? "" : JSON.stringify(data), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", ...extra },
  });
const fail = (status, message, fields) =>
  json(fields ? { error: message, fields } : { error: message }, status);

const MUSCLE_GROUPS = ["Грудь", "Спина", "Ноги", "Плечи", "Руки", "Пресс"];

function cookieToken(req) {
  const auth = req.headers.get("authorization") || "";
  if (auth.startsWith("Bearer ")) return auth.slice(7).trim();
  const raw = req.headers.get("cookie") || "";
  const m = raw.match(/(?:^|;\s*)sid=([^;]+)/);
  return m ? m[1] : null;
}

function currentUser(req) {
  const token = cookieToken(req);
  if (!token) return null;
  const row = db
    .query(
      `SELECT u.id, u.name, u.email, u.role, s.token
         FROM sessions s JOIN users u ON u.id = s.user_id
        WHERE s.token = ? AND s.expires_at > datetime('now')`
    )
    .get(token);
  return row || null;
}

function createSession(userId) {
  const token = crypto.randomUUID().replace(/-/g, "") + crypto.randomUUID().replace(/-/g, "");
  const expires = new Date(Date.now() + SESSION_DAYS * 864e5).toISOString();
  db.query("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)").run(token, userId, expires);
  return token;
}

// --- проверка входных данных ---------------------------------------------

const text = (v, min, max) => (typeof v === "string" ? v.trim() : "").length >= min &&
  (typeof v === "string" ? v.trim() : "").length <= max;

function validateWorkout(body) {
  const fields = {};
  const date = typeof body.date === "string" ? body.date.trim() : "";
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) fields.date = "Дата в формате ГГГГ-ММ-ДД";
  else if (Number.isNaN(Date.parse(date))) fields.date = "Такой даты нет";

  const title = typeof body.title === "string" ? body.title.trim() : "";
  if (title.length < 2) fields.title = "Название: не меньше 2 символов";
  else if (title.length > 80) fields.title = "Название: не больше 80 символов";

  const note = typeof body.note === "string" ? body.note.trim() : "";
  if (note.length > 300) fields.note = "Заметка: не больше 300 символов";

  const sets = [];
  if (!Array.isArray(body.sets) || body.sets.length === 0) {
    fields.sets = "Добавьте хотя бы один подход";
  } else if (body.sets.length > 40) {
    fields.sets = "Не больше 40 подходов";
  } else {
    body.sets.forEach((s, i) => {
      const weight = Number(s?.weight);
      const reps = Number(s?.reps);
      const exerciseId = Number(s?.exercise_id);
      if (!Number.isInteger(exerciseId) || exerciseId <= 0) {
        fields.sets = `Подход ${i + 1}: выберите упражнение`;
      } else if (!Number.isFinite(weight) || weight < 0 || weight > 500) {
        fields.sets = `Подход ${i + 1}: вес от 0 до 500 кг`;
      } else if (!Number.isInteger(reps) || reps < 1 || reps > 200) {
        fields.sets = `Подход ${i + 1}: повторения от 1 до 200`;
      }
      sets.push({ exercise_id: exerciseId, weight, reps, position: i + 1 });
    });
  }
  return { fields, value: { date, title, note, sets } };
}

function workoutPayload(id) {
  const w = db.query("SELECT * FROM workouts WHERE id = ?").get(id);
  if (!w) return null;
  const sets = db
    .query(
      `SELECT s.id, s.exercise_id, s.weight, s.reps, e.name AS exercise, e.muscle_group
         FROM workout_sets s JOIN exercises e ON e.id = s.exercise_id
        WHERE s.workout_id = ? ORDER BY s.position, s.id`
    )
    .all(id);
  const volume = sets.reduce((sum, s) => sum + s.weight * s.reps, 0);
  const topWeight = sets.reduce((max, s) => Math.max(max, s.weight), 0);
  return { ...w, sets, volume, sets_count: sets.length, top_weight: topWeight };
}

function saveSets(workoutId, sets) {
  db.query("DELETE FROM workout_sets WHERE workout_id = ?").run(workoutId);
  const insert = db.query(
    "INSERT INTO workout_sets (workout_id, exercise_id, weight, reps, position) VALUES (?, ?, ?, ?, ?)"
  );
  for (const s of sets) insert.run(workoutId, s.exercise_id, s.weight, s.reps, s.position);
}

function ownsExercise(userId, exerciseId) {
  return !!db.query("SELECT 1 FROM exercises WHERE id = ? AND user_id = ?").get(exerciseId, userId);
}

// --- маршруты -------------------------------------------------------------

async function handle(req) {
  const url = new URL(req.url);
  const path = url.pathname.replace(/\/+$/, "") || "/";
  const method = req.method;
  const seg = path.split("/").filter(Boolean); // api/...

  if (path === "/api/health") return json({ status: "ok" });

  if (!path.startsWith("/api/")) return null;

  const body = ["POST", "PUT", "PATCH"].includes(method)
    ? await req.json().catch(() => ({}))
    : {};

  // --- регистрация и вход ---
  if (path === "/api/auth/register" && method === "POST") {
    const fields = {};
    const name = typeof body.name === "string" ? body.name.trim() : "";
    const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
    const password = typeof body.password === "string" ? body.password : "";
    if (name.length < 3) fields.name = "Имя: не меньше 3 символов";
    if (!/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i.test(email)) fields.email = "Некорректный email";
    if (password.length < 6) fields.password = "Пароль: не меньше 6 символов";
    if (Object.keys(fields).length) return fail(400, "Проверьте поля формы", fields);
    if (db.query("SELECT 1 FROM users WHERE email = ?").get(email))
      return fail(400, "Пользователь с таким email уже есть", { email: "Email занят" });

    const hash = await Bun.password.hash(password, { algorithm: "argon2id" });
    const info = db
      .query("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'user')")
      .run(name, email, hash);
    const start = [
      ["Жим лёжа", "Грудь"],
      ["Приседания со штангой", "Ноги"],
      ["Становая тяга", "Спина"],
      ["Подтягивания", "Спина"],
      ["Планка", "Пресс"],
    ];
    const addEx = db.query("INSERT INTO exercises (user_id, name, muscle_group) VALUES (?, ?, ?)");
    for (const [n, g] of start) addEx.run(info.lastInsertRowid, n, g);
    const token = createSession(info.lastInsertRowid);
    return json({ token, user: { id: info.lastInsertRowid, name, email, role: "user" } }, 201);
  }

  if (path === "/api/auth/login" && method === "POST") {
    const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
    const password = typeof body.password === "string" ? body.password : "";
    const user = db.query("SELECT * FROM users WHERE email = ?").get(email);
    if (!user || !(await Bun.password.verify(password, user.password_hash)))
      return fail(401, "Неверный email или пароль");
    const token = createSession(user.id);
    return json({ token, user: { id: user.id, name: user.name, email: user.email, role: user.role } });
  }

  if (path === "/api/auth/logout" && method === "POST") {
    const token = cookieToken(req);
    if (token) db.query("DELETE FROM sessions WHERE token = ?").run(token);
    return new Response(null, { status: 204, headers: { "set-cookie": "sid=; Path=/; Max-Age=0" } });
  }

  const user = currentUser(req);
  if (path === "/api/auth/me") {
    if (!user) return fail(401, "Нужен вход");
    return json({ user: { id: user.id, name: user.name, email: user.email, role: user.role } });
  }

  // дальше все маршруты требуют входа
  if (!user) return fail(401, "Нужен вход: войдите в аккаунт");

  if (path === "/api/exercises") {
    if (method === "GET") {
      return json(db.query("SELECT * FROM exercises WHERE user_id = ? ORDER BY name").all(user.id));
    }
    if (method === "POST") {
      const fields = {};
      const name = typeof body.name === "string" ? body.name.trim() : "";
      const group = typeof body.muscle_group === "string" ? body.muscle_group : "";
      if (name.length < 2 || name.length > 60) fields.name = "Название: от 2 до 60 символов";
      if (!MUSCLE_GROUPS.includes(group)) fields.muscle_group = "Выберите группу мышц";
      if (Object.keys(fields).length) return fail(400, "Проверьте поля формы", fields);
      if (db.query("SELECT 1 FROM exercises WHERE user_id = ? AND name = ?").get(user.id, name))
        return fail(400, "Такое упражнение уже есть", { name: "Упражнение уже добавлено" });
      const info = db
        .query("INSERT INTO exercises (user_id, name, muscle_group) VALUES (?, ?, ?)")
        .run(user.id, name, group);
      return json(db.query("SELECT * FROM exercises WHERE id = ?").get(info.lastInsertRowid), 201);
    }
  }

  if (seg[1] === "exercises" && seg[2]) {
    const ex = db.query("SELECT * FROM exercises WHERE id = ? AND user_id = ?").get(Number(seg[2]), user.id);
    if (!ex) return fail(404, "Упражнение не найдено");
    if (method === "DELETE") {
      const used = db.query("SELECT 1 FROM workout_sets WHERE exercise_id = ?").get(ex.id);
      if (used) return fail(400, "Упражнение есть в тренировках: удалить нельзя");
      db.query("DELETE FROM exercises WHERE id = ?").run(ex.id);
      return new Response(null, { status: 204 });
    }
    if (method === "PUT") {
      const name = typeof body.name === "string" ? body.name.trim() : "";
      const group = typeof body.muscle_group === "string" ? body.muscle_group : "";
      const fields = {};
      if (name.length < 2 || name.length > 60) fields.name = "Название: от 2 до 60 символов";
      if (!MUSCLE_GROUPS.includes(group)) fields.muscle_group = "Выберите группу мышц";
      if (Object.keys(fields).length) return fail(400, "Проверьте поля формы", fields);
      db.query("UPDATE exercises SET name = ?, muscle_group = ? WHERE id = ?").run(name, group, ex.id);
      return json(db.query("SELECT * FROM exercises WHERE id = ?").get(ex.id));
    }
  }

  if (path === "/api/workouts") {
    if (method === "GET") {
      const q = (url.searchParams.get("q") || "").trim().toLowerCase();
      const rows = db
        .query(
          `SELECT w.id, w.date, w.title, w.note, w.created_at,
                  COUNT(s.id) AS sets_count,
                  COALESCE(SUM(s.weight * s.reps), 0) AS volume
             FROM workouts w LEFT JOIN workout_sets s ON s.workout_id = w.id
            WHERE w.user_id = ?
            GROUP BY w.id
            ORDER BY w.date DESC, w.id DESC`
        )
        .all(user.id);
      const marks = db.query("SELECT COUNT(*) AS c FROM workout_sets s JOIN workouts w ON w.id = s.workout_id WHERE w.user_id = ?").get(user.id).c;
      const volume = rows.reduce((s, r) => s + r.volume, 0);
      const list = q ? rows.filter((r) => r.title.toLowerCase().includes(q)) : rows;
      return json({
        items: list,
        totals: {
          workouts: rows.length,
          sets: marks,
          volume,
          last_date: rows.length ? rows[0].date : null,
        },
      });
    }
    if (method === "POST") {
      const { fields, value } = validateWorkout(body);
      for (const s of value.sets)
        if (!ownsExercise(user.id, s.exercise_id)) fields.sets = "Упражнение не найдено";
      if (Object.keys(fields).length) return fail(400, "Проверьте поля формы", fields);
      const info = db
        .query("INSERT INTO workouts (user_id, date, title, note) VALUES (?, ?, ?, ?)")
        .run(user.id, value.date, value.title, value.note);
      saveSets(info.lastInsertRowid, value.sets);
      return json(workoutPayload(info.lastInsertRowid), 201);
    }
  }

  if (seg[1] === "workouts" && seg[2] && !seg[3]) {
    const id = Number(seg[2]);
    const own = db.query("SELECT id FROM workouts WHERE id = ? AND user_id = ?").get(id, user.id);
    if (!own) return fail(404, "Тренировка не найдена");
    if (method === "GET") return json(workoutPayload(id));
    if (method === "PUT") {
      const { fields, value } = validateWorkout(body);
      for (const s of value.sets)
        if (!ownsExercise(user.id, s.exercise_id)) fields.sets = "Упражнение не найдено";
      if (Object.keys(fields).length) return fail(400, "Проверьте поля формы", fields);
      db.query("UPDATE workouts SET date = ?, title = ?, note = ? WHERE id = ?")
        .run(value.date, value.title, value.note, id);
      saveSets(id, value.sets);
      return json(workoutPayload(id));
    }
    if (method === "DELETE") {
      db.query("DELETE FROM workouts WHERE id = ?").run(id);
      return new Response(null, { status: 204 });
    }
  }

  if (path === "/api/stats" && method === "GET") {
    const totals = db
      .query(
        `SELECT COUNT(DISTINCT w.id) AS workouts, COUNT(s.id) AS sets,
                COALESCE(SUM(s.weight * s.reps), 0) AS volume
           FROM workouts w LEFT JOIN workout_sets s ON s.workout_id = w.id
          WHERE w.user_id = ?`
      )
      .get(user.id);
    const records = db
      .query(
        `SELECT e.name AS exercise, MAX(s.weight) AS top_weight, MAX(s.weight * s.reps) AS top_volume
           FROM workout_sets s
           JOIN workouts w ON w.id = s.workout_id
           JOIN exercises e ON e.id = s.exercise_id
          WHERE w.user_id = ? AND s.weight > 0
          GROUP BY e.id ORDER BY top_weight DESC`
      )
      .all(user.id);
    const byDate = db
      .query(
        `SELECT w.date, SUM(s.weight * s.reps) AS volume
           FROM workouts w JOIN workout_sets s ON s.workout_id = w.id
          WHERE w.user_id = ? GROUP BY w.date ORDER BY w.date`
      )
      .all(user.id);
    return json({ totals, records, by_date: byDate, groups: MUSCLE_GROUPS });
  }

  // --- админ ---
  if (path === "/api/admin/users" && method === "GET") {
    if (user.role !== "admin") return fail(401, "Нет доступа: только для администратора");
    const rows = db
      .query(
        `SELECT u.id, u.name, u.email, u.role, u.created_at,
                (SELECT COUNT(*) FROM workouts w WHERE w.user_id = u.id) AS workouts
           FROM users u ORDER BY u.id`
      )
      .all();
    return json({ items: rows, me: user.id });
  }

  if (seg[1] === "admin" && seg[2] === "users" && seg[3]) {
    if (user.role !== "admin") return fail(401, "Нет доступа: только для администратора");
    const id = Number(seg[3]);
    const target = db.query("SELECT * FROM users WHERE id = ?").get(id);
    if (!target) return fail(404, "Пользователь не найден");
    if (method === "PATCH") {
      if (!["user", "admin"].includes(body.role)) return fail(400, "Роль: user или admin", { role: "Неверная роль" });
      if (target.id === user.id && body.role !== "admin")
        return fail(400, "Нельзя снять права с себя", { role: "Это ваш аккаунт" });
      db.query("UPDATE users SET role = ? WHERE id = ?").run(body.role, id);
      return json(db.query("SELECT id, name, email, role FROM users WHERE id = ?").get(id));
    }
    if (method === "DELETE") {
      if (target.id === user.id) return fail(400, "Нельзя удалить свой аккаунт");
      db.query("DELETE FROM users WHERE id = ?").run(id);
      return new Response(null, { status: 204 });
    }
  }

  return fail(404, "Такого адреса нет");
}

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
};

Bun.serve({
  port: PORT,
  hostname: "127.0.0.1",
  async fetch(req) {
    const api = await handle(req);
    if (api) return api;
    const url = new URL(req.url);
    let path = url.pathname === "/" ? "/login.html" : url.pathname;
    if (!/\.[a-z0-9]+$/i.test(path)) path = "/login.html";
    const file = Bun.file(`public${path}`);
    if (!(await file.exists())) return new Response("Страница не найдена", { status: 404 });
    const ext = path.slice(path.lastIndexOf("."));
    return new Response(file, { headers: { "content-type": MIME[ext] || "application/octet-stream" } });
  },
});

console.log(`Сервер: http://127.0.0.1:${PORT}  база: ${DB_FILE}`);
