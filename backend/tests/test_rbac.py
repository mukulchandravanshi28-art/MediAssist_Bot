from app.rbac import accessible_collections, rbac_filter, SQL_RAG_ROLES


def test_role_collections():
    assert accessible_collections("nurse") == ["general", "nursing"]
    assert "billing" not in accessible_collections("nurse")
    assert set(accessible_collections("admin")) == {"general", "clinical", "nursing", "billing", "equipment"}


def test_sql_roles():
    assert "billing_executive" in SQL_RAG_ROLES
    assert "admin" in SQL_RAG_ROLES
    assert "nurse" not in SQL_RAG_ROLES


def test_qdrant_filter_contains_role():
    flt = rbac_filter("doctor")
    assert flt.must[0].key == "access_roles"
    assert "doctor" in flt.must[0].match.any
