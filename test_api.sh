#!/usr/bin/env bash
# Проверка API: bash test_api.sh
B=http://127.0.0.1:3210
pass=0; fail=0
check() { # код, ожидание, имя
  if [ "$1" = "$2" ]; then echo "OK   $1  $3"; pass=$((pass+1));
  else echo "FAIL $1 != $2  $3"; fail=$((fail+1)); fi
}

code() { curl -s -o body.json -w '%{http_code}' "$@"; }

check "$(code $B/api/health)" 200 "health"
check "$(code $B/api/workouts)" 401 "список без входа"

TOKEN=$(curl -s -X POST $B/api/auth/login -H 'content-type: application/json' \
  -d '{"email":"demo@diary.kz","password":"demo1234"}' | python -c 'import sys,json;print(json.load(sys.stdin)["token"])')
AUTH="Authorization: Bearer $TOKEN"
check "$(code -X POST $B/api/auth/login -H 'content-type: application/json' -d '{"email":"demo@diary.kz","password":"wrong"}')" 401 "неверный пароль"

check "$(code $B/api/workouts -H "$AUTH")" 200 "список с токеном"
python -c 'import json;d=json.load(open("body.json"));print("     тренировок:",d["totals"]["workouts"],"объём:",d["totals"]["volume"])'

check "$(code -X POST $B/api/workouts -H "$AUTH" -H 'content-type: application/json' \
  -d '{"date":"14.12.2026","title":"A","sets":[]}')" 400 "пустые поля"
python -c 'import json;print("     ошибки:",json.load(open("body.json"))["fields"])'

check "$(code $B/api/workouts/9999 -H "$AUTH")" 404 "нет тренировки"

check "$(code -X POST $B/api/workouts -H "$AUTH" -H 'content-type: application/json' \
  -d '{"date":"2026-12-14","title":"Тест API","note":"проверка","sets":[{"exercise_id":1,"weight":80,"reps":5},{"exercise_id":1,"weight":85,"reps":3}]}')" 201 "создание"
ID=$(python -c 'import json;print(json.load(open("body.json"))["id"])')
python -c 'import json;d=json.load(open("body.json"));print("     id:",d["id"],"объём:",d["volume"])'

check "$(code -X PUT $B/api/workouts/$ID -H "$AUTH" -H 'content-type: application/json' \
  -d '{"date":"2026-12-14","title":"Тест API 2","note":"","sets":[{"exercise_id":1,"weight":90,"reps":5}]}')" 200 "изменение"
check "$(code -X DELETE $B/api/workouts/$ID -H "$AUTH")" 204 "удаление"
check "$(code $B/api/workouts/$ID -H "$AUTH")" 404 "удалённая не найдена"

check "$(code $B/api/admin/users -H "$AUTH")" 401 "админка для роли user"

ADMIN=$(curl -s -X POST $B/api/auth/login -H 'content-type: application/json' \
  -d '{"email":"admin@diary.kz","password":"admin1234"}' | python -c 'import sys,json;print(json.load(sys.stdin)["token"])')
check "$(code $B/api/admin/users -H "Authorization: Bearer $ADMIN")" 200 "админка для admin"

check "$(code -X POST $B/api/auth/register -H 'content-type: application/json' \
  -d '{"name":"Тест Тестов","email":"test@diary.kz","password":"test1234"}')" 201 "регистрация"
NEW=$(python -c 'import json;print(json.load(open("body.json"))["user"]["id"])')
check "$(code -X POST $B/api/auth/register -H 'content-type: application/json' \
  -d '{"name":"Тест Тестов","email":"test@diary.kz","password":"test1234"}')" 400 "повтор email"
check "$(code -X PATCH $B/api/admin/users/$NEW -H "Authorization: Bearer $ADMIN" -H 'content-type: application/json' -d '{"role":"admin"}')" 200 "смена роли"
check "$(code -X DELETE $B/api/admin/users/$NEW -H "Authorization: Bearer $ADMIN")" 204 "удаление пользователя"

check "$(code $B/login.html)" 200 "страница входа"
check "$(code $B/api/stats -H "$AUTH")" 200 "статистика"

echo "---"
echo "Пройдено: $pass, ошибок: $fail"
[ "$fail" = 0 ]
