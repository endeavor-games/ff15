from src.shared_kernel import sql_types


def test_shared_enums_have_expected_pg_names():
    assert sql_types.role_enum.name == "role_type"
    assert sql_types.data_source_enum.name == "data_source"
    assert sql_types.match_format_enum.name == "match_format"
    assert sql_types.side_enum.name == "side_type"
    assert sql_types.champion_class_enum.name == "champion_class"


def test_shared_enums_bound_to_base_metadata():
    from src.shared_kernel.database import Base

    assert sql_types.role_enum.metadata is Base.metadata
