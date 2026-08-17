"""Engine e sessão do SQLite via SQLModel. Trocar por Postgres depois é só mudar DATABASE_URL."""
from typing import Iterator

from sqlmodel import Session, SQLModel, create_engine

import config

DATABASE_URL = f"sqlite:///{config.SQLITE_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


def criar_tabelas() -> None:
    import models  # noqa: F401  (garante que os modelos sejam registrados antes do create_all)

    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
