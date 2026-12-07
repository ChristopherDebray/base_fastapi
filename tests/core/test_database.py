import pytest
from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import TABLE_PREFIX, Base


def test_declaring_a_table_without_the_prefix_is_rejected() -> None:
    with pytest.raises(TypeError, match=TABLE_PREFIX):

        class Unprefixed(Base):
            __tablename__ = "unprefixed"
            id: Mapped[int] = mapped_column(primary_key=True)


def test_constraints_and_indexes_are_named_after_the_prefixed_table() -> None:
    class Parent(Base):
        __tablename__ = f"{TABLE_PREFIX}_parents"
        id: Mapped[int] = mapped_column(primary_key=True)

    class Child(Base):
        __tablename__ = f"{TABLE_PREFIX}_children"
        __table_args__ = (UniqueConstraint("code"),)
        id: Mapped[int] = mapped_column(primary_key=True)
        code: Mapped[str] = mapped_column()
        parent_id: Mapped[int] = mapped_column(ForeignKey(Parent.id), index=True)

    table = Base.metadata.tables[f"{TABLE_PREFIX}_children"]
    names = {str(item.name) for item in [*table.constraints, *table.indexes]}
    Base.metadata.remove(table)
    Base.metadata.remove(Base.metadata.tables[f"{TABLE_PREFIX}_parents"])

    assert names == {
        "pk_app_children",
        "uq_app_children_code",
        "fk_app_children_parent_id_app_parents",
        "ix_app_children_parent_id",
    }
