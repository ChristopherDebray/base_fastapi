from src.shared.entity.base_entity import BaseEntity


def test_new_entity_gets_an_id_and_matching_timestamps() -> None:
    entity = BaseEntity()

    assert entity.id
    assert entity.created_at == entity.updated_at
    assert entity.created_at is not None and entity.created_at.tzinfo is None


def test_soft_delete_marks_the_entity_as_deleted() -> None:
    entity = BaseEntity()

    entity.soft_delete()

    assert entity.is_deleted()
