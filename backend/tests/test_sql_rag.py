from app.sql_rag import extract_sql


def test_extract_sql_from_markdown_fence():
    raw = "```sql\nSELECT count(*) AS total FROM claims;\n```"
    assert extract_sql(raw) == "SELECT count(*) AS total FROM claims;"


def test_reject_unsafe_sql():
    try:
        extract_sql("DROP TABLE claims;")
        assert False
    except ValueError:
        assert True
