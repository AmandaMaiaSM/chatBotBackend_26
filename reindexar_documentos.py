"""Reprocessa todos os documentos já anexados com a configuração atual de
chunking (CHUNK_SIZE/CHUNK_OVERLAP em config.py). Necessário depois de
recalibrar esses parâmetros — documentos já indexados continuam com o
chunking antigo até serem reindexados.

Uso: python reindexar_documentos.py
"""
from sqlmodel import Session, select

import ingest
from db import engine
from models import Documento


def main() -> None:
    with Session(engine) as session:
        documentos = list(session.exec(select(Documento)).all())

    print(f"Reindexando {len(documentos)} documento(s)...")
    for documento in documentos:
        print(f"  - [{documento.id}] {documento.nome_arquivo} (coleção {documento.colecao_id})")
        ingest.ingerir_documento(documento.colecao_id, documento.id)

    print("Concluído.")


if __name__ == "__main__":
    main()
