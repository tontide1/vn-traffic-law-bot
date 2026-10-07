"""Truy vấn mẫu trên corpus đã nạp (ticket 20): provision theo ID, các con của
một provision, quan hệ đi và đến (hai chiều qua view `relations_both`)."""

from psycopg.rows import dict_row


def provision_by_id(conn, provision_id: str) -> dict | None:
    """Một provision theo ID ADR-0012 (kể cả ID part `#pN`)."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT * FROM provisions WHERE id = %s", (provision_id,))
        return cur.fetchone()


def children_of(conn, provision_id: str) -> list[dict]:
    """Các provision con TRỰC TIẾP (`parent` trỏ tới ID cho trước), theo thứ tự
    văn bản."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT * FROM provisions WHERE parent = %s ORDER BY doc_order",
            (provision_id,),
        )
        return list(cur.fetchall())


def relations_of(conn, provision_id: str) -> list[dict]:
    """Mọi quan hệ đi VÀ đến của một provision, mỗi quan hệ một dòng với
    `direction` (`forward` = đi, `reverse` = đến — chiều ngược dựng khi nạp,
    không nằm trong `relations.jsonl`)."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT * FROM relations_both WHERE source_id = %s"
            " ORDER BY direction, kind",
            (provision_id,),
        )
        return list(cur.fetchall())
