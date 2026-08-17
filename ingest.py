"""Pipeline de ingestão de um documento: parsing -> chunking -> embeddings -> Chroma.

Roda em background (chamado via FastAPI BackgroundTasks a partir dos routers
de gestão) para não travar a requisição de upload.
"""
from pathlib import Path

from sqlmodel import Session

from db import engine
from gestao import colecoes as colecoes_gestao
from gestao import documentos as documentos_gestao
from models import StatusIndexacao
from rag import chunking, vectorstore
from rag.embeddings import obter_embed_model


def ingerir_documento(colecao_id: int, documento_id: int) -> None:
    with Session(engine) as session:
        documento = documentos_gestao.obter_documento(session, documento_id)
        colecao = colecoes_gestao.obter_colecao(session, colecao_id)
        if documento is None or colecao is None:
            return

        documentos_gestao.atualizar_status(session, documento_id, StatusIndexacao.processando)

        try:
            # Se for reindexação (documento substituído), remove os vetores antigos
            # antes de gravar os novos, para não deixar chunks obsoletos no índice.
            vectorstore.remover_vetores_do_documento(colecao_id, documento_id)

            llama_docs = chunking.montar_documentos(
                caminho=Path(documento.caminho),
                nome_arquivo=documento.nome_arquivo,
                colecao_nome=colecao.nome,
                documento_id=documento_id,
                data_anexacao=documento.data_anexacao.isoformat(),
            )
            nodes = chunking.dividir_em_chunks(llama_docs)

            embed_model = obter_embed_model()
            index = vectorstore.obter_index(colecao_id, embed_model)
            if nodes:
                index.insert_nodes(nodes)

            documentos_gestao.atualizar_status(session, documento_id, StatusIndexacao.concluido)
        except Exception as exc:  # falha de parsing/embedding não deve derrubar o servidor
            documentos_gestao.atualizar_status(
                session, documento_id, StatusIndexacao.erro, erro_mensagem=str(exc)
            )

        colecoes_gestao.marcar_atualizada(session, colecao_id)
