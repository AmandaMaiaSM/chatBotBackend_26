"""Gera os documentos de exemplo (fictícios) usados para testar o fluxo de
ponta a ponta antes de existirem documentos reais. Rode uma vez com:
    python data/exemplos/gerar_exemplos.py
"""
from pathlib import Path

from docx import Document
from fpdf import FPDF

PASTA = Path(__file__).resolve().parent


def gerar_cartilha() -> None:
    doc = Document()
    doc.add_heading("Cartilha do Split Payment (documento fictício para testes)", level=0)

    doc.add_heading("O que é o Split Payment", level=1)
    doc.add_paragraph(
        "O Split Payment é um mecanismo fictício criado para fins de teste deste sistema. "
        "Nele, o valor do tributo é separado automaticamente no momento do pagamento de uma "
        "transação e recolhido diretamente para a Fazenda Estadual, sem passar pelo caixa do "
        "vendedor."
    )

    doc.add_heading("Como funciona na prática", level=1)
    doc.add_paragraph(
        "Quando um cliente paga uma compra sujeita ao Split Payment fictício, a instituição "
        "financeira responsável pela transação retém automaticamente 12% (doze por cento, "
        "valor fictício) do total como tributo e repassa o restante ao vendedor em até 2 dias "
        "úteis (prazo fictício)."
    )

    doc.add_heading("Quem é afetado", level=1)
    doc.add_paragraph(
        "Estão sujeitos ao Split Payment fictício os contribuintes enquadrados no regime "
        "normal de apuração que realizem vendas por meio eletrônico. Produtores rurais e "
        "microempreendedores individuais (MEI) estão dispensados, segundo este documento "
        "fictício."
    )

    doc.add_heading("Prazos de implantação (fictícios)", level=1)
    doc.add_paragraph(
        "A implantação fictícia do Split Payment neste material de teste segue três fases: "
        "Fase 1 (piloto com grandes contribuintes), Fase 2 (expansão para médios "
        "contribuintes) e Fase 3 (obrigatoriedade geral). Os prazos detalhados de cada fase "
        "estão no documento 'Cronograma de Implantação'."
    )

    doc.save(PASTA / "cartilha_split_payment.docx")


def gerar_faq() -> None:
    doc = Document()
    doc.add_heading("Perguntas Frequentes sobre o Split Payment (documento fictício)", level=0)

    doc.add_heading("O Split Payment aumenta a carga tributária?", level=1)
    doc.add_paragraph(
        "Não. Segundo este material fictício de teste, o Split Payment apenas muda o momento "
        "e a forma de recolhimento do tributo — a alíquota aplicada continua sendo a mesma "
        "prevista na legislação vigente para cada operação."
    )

    doc.add_heading("Preciso mudar meu sistema de emissão de notas?", level=1)
    doc.add_paragraph(
        "Sim, de acordo com este documento fictício. O sistema emissor de notas fiscais "
        "precisa ser atualizado para informar o identificador de transação do Split Payment, "
        "conforme leiaute a ser publicado pela SEFAZ-MA (fictício, apenas para teste)."
    )

    doc.add_heading("O que acontece se o Split Payment falhar numa transação?", level=1)
    doc.add_paragraph(
        "Neste cenário fictício, se a retenção automática falhar, a operação é registrada com "
        "status pendente e o contribuinte deve recolher manualmente o tributo por guia própria "
        "em até 5 dias úteis (prazo fictício), sem multa nesse período de tolerância."
    )

    doc.save(PASTA / "faq_split_payment.docx")


def gerar_cronograma_pdf() -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.set_font("Helvetica", size=11)

    def cabecalho_rodape():
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_y(-15)
        pdf.cell(0, 10, "SEFAZ-MA - Documento informativo ficticio - uso exclusivo para testes", align="C")

    paginas = [
        (
            "Cronograma de Implantacao do Split Payment (ficticio)",
            "Fase 1 - Piloto (ficticio)\n\n"
            "Periodo: 01/03/2027 a 31/08/2027 (datas ficticias, apenas para teste).\n"
            "Participam desta fase, neste cenario ficticio, apenas contribuintes com faturamento "
            "anual acima de R$ 50.000.000,00 (cinquenta milhoes de reais, valor ficticio) do setor "
            "de comercio eletronico.\n\n"
            "Durante a Fase 1 ficticia, a retencao do Split Payment e de 12% sobre o valor da "
            "transacao, conforme descrito na Cartilha do Split Payment.",
        ),
        (
            "Cronograma de Implantacao do Split Payment (ficticio) - continuacao",
            "Fase 2 - Expansao (ficticio)\n\n"
            "Periodo: 01/09/2027 a 28/02/2028 (datas ficticias, apenas para teste).\n"
            "Nesta fase ficticia, passam a participar contribuintes com faturamento anual acima de "
            "R$ 4.800.000,00 (quatro milhoes e oitocentos mil reais, valor ficticio).\n\n"
            "A aliquota de retencao ficticia da Fase 2 sobe para 14% sobre o valor da transacao.",
        ),
        (
            "Cronograma de Implantacao do Split Payment (ficticio) - continuacao",
            "Fase 3 - Obrigatoriedade geral (ficticio)\n\n"
            "A partir de 01/03/2028 (data ficticia, apenas para teste), o Split Payment ficticio "
            "passa a ser obrigatorio para todos os contribuintes do regime normal de apuracao, "
            "exceto produtores rurais e MEIs, conforme a Cartilha do Split Payment.\n\n"
            "A aliquota de retencao ficticia da Fase 3 e de 15% sobre o valor da transacao.",
        ),
    ]

    for titulo, corpo in paginas:
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 13)
        pdf.multi_cell(0, 8, titulo)
        pdf.ln(4)
        pdf.set_font("Helvetica", size=11)
        pdf.multi_cell(0, 7, corpo)
        cabecalho_rodape()

    pdf.output(str(PASTA / "cronograma_implantacao_split_payment.pdf"))


if __name__ == "__main__":
    gerar_cartilha()
    gerar_faq()
    gerar_cronograma_pdf()
    print("Documentos de exemplo gerados em", PASTA)
