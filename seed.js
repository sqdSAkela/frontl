// Наполнение базы демонстрационными данными: bun run seed.js
import { Database } from "bun:sqlite";

const db = new Database(process.env.DB_FILE || "dnevnik.db", { create: true });
db.exec("PRAGMA foreign_keys = ON;");
db.exec(await Bun.file(new URL("./schema.sql", import.meta.url)).text());

const users = db.query("SELECT COUNT(*) AS c FROM users").get().c;
if (users > 0) {
  console.log("База уже содержит данные — пропуск.");
  process.exit(0);
}

const demoHash = await Bun.password.hash("demo1234", { algorithm: "argon2id" });
const adminHash = await Bun.password.hash("admin1234", { algorithm: "argon2id" });

db.query("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)")
  .run("Лян Алеко Григорьевич", "demo@diary.kz", demoHash, "user");
db.query("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)")
  .run("Жансеитова А. М.", "admin@diary.kz", adminHash, "admin");

const ex = [
  ["Жим лёжа", "Грудь", 1],
  ["Приседания со штангой", "Ноги", 1],
  ["Становая тяга", "Спина", 1],
  ["Подтягивания", "Спина", 1],
  ["Жим гантелей сидя", "Плечи", 1],
  ["Планка", "Пресс", 1],
];
for (const [name, group, owner] of ex)
  db.query("INSERT INTO exercises (user_id, name, muscle_group) VALUES (?, ?, ?)").run(owner, name, group);

const workouts = [
  ["2026-11-24", "Грудь и трицепс", "Самочувствие хорошее, вес растёт", [
    [1, 60, 10], [1, 65, 8], [5, 20, 12], [5, 22, 10],
  ]],
  ["2026-11-28", "Ноги", "После приседаний легкая усталость", [
    [2, 80, 8], [2, 85, 6], [6, 0, 60],
  ]],
  ["2026-12-02", "Спина", "Тяга шла тяжело, спина устала", [
    [3, 90, 5], [3, 95, 4], [4, 0, 8], [4, 0, 6],
  ]],
  ["2026-12-06", "Грудь и плечи", "Новый рекорд в жиме", [
    [1, 70, 6], [1, 70, 5], [5, 24, 10],
  ]],
  ["2026-12-10", "Ноги", "Присед пошёл легче", [
    [2, 90, 6], [2, 95, 5], [6, 5, 75],
  ]],
  ["2026-12-12", "Спина и пресс", "Короткая тренировка", [
    [3, 100, 3], [4, 10, 5], [4, 10, 4], [6, 10, 60],
  ]],
];

const insW = db.query("INSERT INTO workouts (user_id, date, title, note) VALUES (1, ?, ?, ?)");
const insS = db.query(
  "INSERT INTO workout_sets (workout_id, exercise_id, weight, reps, position) VALUES (?, ?, ?, ?, ?)"
);
workouts.forEach(([date, title, note, sets]) => {
  const id = insW.run(date, title, note).lastInsertRowid;
  sets.forEach(([exercise, weight, reps], i) => insS.run(id, exercise, weight, reps, i + 1));
});

console.log("Готово: 2 пользователя, 6 упражнений, 6 тренировок.");
