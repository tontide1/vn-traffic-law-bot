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


def list_documents(conn) -> list[dict]:
    """Mọi văn bản của Bản corpus đang nạp (không lọc `is_index`: văn bản chỉ được
    tra cứu qua VBHN vẫn là văn bản của corpus)."""
    # 12 văn bản có `title` = '' (không phải NULL) nên phải NULLIF, nếu không tên rỗng.
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT doc_id, number AS so_hieu,"
            " COALESCE(NULLIF(btrim(title), ''), label) AS ten,"
            " status AS trang_thai FROM documents ORDER BY doc_id"
        )
        return list(cur.fetchall())


def document_with_provisions(conn, doc_id: str) -> dict | None:
    """Một văn bản + toàn bộ provision của nó theo thứ tự văn bản (tab "Toàn văn").

    Trả `None` nếu `doc_id` không có trong Bản corpus. `provisions.status` là trạng thái
    hiệu lực của **provision** (`live`/`amended`/`repealed`), khác `documents.status`.
    """
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT doc_id, number AS so_hieu,"
            " COALESCE(NULLIF(btrim(title), ''), label) AS ten,"
            " status AS trang_thai, effective AS ngay_hieu_luc,"
            " status_note AS ghi_chu FROM documents WHERE doc_id = %s",
            (doc_id,),
        )
        document = cur.fetchone()
        if document is None:
            return None
        cur.execute(
            "SELECT id, address, kind, text, status FROM provisions"
            " WHERE doc_id = %s ORDER BY doc_order",
            (doc_id,),
        )
        return {"document": document, "provisions": list(cur.fetchall())}
