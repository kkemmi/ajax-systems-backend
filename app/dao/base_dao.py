"""Базовий DAO: універсальні CRUD-операції над однією таблицею.

Імена таблиць і стовпців беруться лише з констант класів (не від клієнта),
а всі значення передаються параметрами %s: SQL-ін'єкції неможливі.
"""
from app import database as db


class BaseDao:
    TABLE = ""
    PK = ""
    COLUMNS = ()          # стовпці, які можна вставляти/оновлювати (без PK)

    # ---------- читання ----------
    def find_all(self, filters=None):
        sql, params = f"SELECT * FROM {self.TABLE}", []
        if filters:
            clauses = []
            for col, val in filters.items():
                self._check_column(col)
                clauses.append(f"{col} = %s")
                params.append(val)
            sql += " WHERE " + " AND ".join(clauses)
        return db.query_all(sql + f" ORDER BY {self.PK}", params)

    def find_by_id(self, item_id):
        return db.query_one(f"SELECT * FROM {self.TABLE} WHERE {self.PK} = %s", (item_id,))

    def find_by(self, **conditions):
        """SELECT * ... WHERE col1 = v1 AND col2 = v2 ..."""
        clauses, params = [], []
        for col, val in conditions.items():
            self._check_column(col)
            clauses.append(f"{col} = %s")
            params.append(val)
        return db.query_all(f"SELECT * FROM {self.TABLE} WHERE " + " AND ".join(clauses) +
                            f" ORDER BY {self.PK}", params)

    def find_one_by(self, **conditions):
        rows = self.find_by(**conditions)
        return rows[0] if rows else None

    def exists(self, item_id):
        return self.find_by_id(item_id) is not None

    # ---------- запис ----------
    def insert(self, data):
        cols = list(data)
        for c in cols:
            self._check_column(c)
        sql = (f"INSERT INTO {self.TABLE} ({', '.join(cols)}) "
               f"VALUES ({', '.join(['%s'] * len(cols))})")
        new_id, _ = db.execute(sql, [data[c] for c in cols])
        return new_id

    def update(self, item_id, data):
        cols = list(data)
        for c in cols:
            self._check_column(c)
        sql = (f"UPDATE {self.TABLE} SET " + ", ".join(f"{c} = %s" for c in cols) +
               f" WHERE {self.PK} = %s")
        _, rowcount = db.execute(sql, [data[c] for c in cols] + [item_id])
        return rowcount

    def delete(self, item_id):
        _, rowcount = db.execute(f"DELETE FROM {self.TABLE} WHERE {self.PK} = %s", (item_id,))
        return rowcount

    def _check_column(self, col):
        if col != self.PK and col not in self.COLUMNS:
            raise ValueError(f"Невідомий стовпець {col} у таблиці {self.TABLE}")
