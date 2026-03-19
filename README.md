# MongoDB Sharded Cluster — University DB

## Запуск
```bash
# Запустить контейнеры
docker compose up -d

# Подождать ~30 секунд, затем инициализировать replica sets
docker exec configsvr mongosh --port 27019 --eval \
  'rs.initiate({_id:"configReplSet",configsvr:true,members:[{_id:0,host:"configsvr:27019"}]})'

docker exec shard1 mongosh --port 27018 --eval \
  'rs.initiate({_id:"shard1ReplSet",members:[{_id:0,host:"shard1:27018"}]})'

docker exec shard2 mongosh --port 27018 --eval \
  'rs.initiate({_id:"shard2ReplSet",members:[{_id:0,host:"shard2:27018"}]})'

docker exec shard3 mongosh --port 27018 --eval \
  'rs.initiate({_id:"shard3ReplSet",members:[{_id:0,host:"shard3:27018"}]})'

# Подождать 5 секунд
sleep 5

# Добавить шарды и включить шардирование через mongos
docker exec mongos mongosh --port 27017 --eval '
  sh.addShard("shard1ReplSet/shard1:27018");
  sh.addShard("shard2ReplSet/shard2:27018");
  sh.addShard("shard3ReplSet/shard3:27018");
  sh.enableSharding("university_db");
  sh.shardCollection("university_db.grades",   { student_id: "hashed" });
  sh.shardCollection("university_db.students", { _id: "hashed" });
  sh.shardCollection("university_db.courses",  { _id: "hashed" });
  sh.shardCollection("university_db.teachers", { _id: "hashed" });
  sh.shardCollection("university_db.groups",   { _id: "hashed" });
'

# Загрузить тестовые данные
pip install pymongo
python3 scripts/seed_data.py
```

## Порты
| Сервис       | Порт  |
|-------------|-------|
| mongos      | 27017 |
| configsvr   | 27019 |
| shard1      | 27021 |
| shard2      | 27022 |
| shard3      | 27023 |
