"""Regras de harmonização das trajetórias discentes da UnB (SIGRA e SIGAA).

Os dois sistemas acadêmicos da UnB publicam os mesmos conceitos com
vocabulários diferentes. Cada função aqui traduz um valor original para uma
categoria comum, e é testada em tests/test_trajetorias.py. Toda regra é uma
decisão de negócio: a justificativa está no docstring e em
docs/adr/0008-trajetorias-unb-e-comparacao-inep.md.

Nenhuma função recebe ou devolve dado que identifique a pessoa.
"""

from __future__ import annotations

import re
import unicodedata


def normalizar(texto: str | None) -> str:
    """Maiúsculas, sem acento e com espaços simples. Usado como chave de nome."""
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.upper().split())


def chave_curso(nome: str | None) -> str:
    """Chave do nome de um curso: normalizar() e hífen com um espaço de cada lado.
    "BRASILEIRA -PORTUGUES" e "BRASILEIRA - PORTUGUES" são o mesmo curso. Só para
    nomes de curso: em status e formas de saída o hífen faz parte do código."""
    return " ".join(re.sub(r"\s*-\s*", " - ", normalizar(nome)).split())


# ---------------------------------------------------------------- campus

CAMPI = {
    "CEILANDIA": "Ceilândia",
    "GAMA": "Gama",
    "PLANALTINA": "Planaltina",
}
CAMPUS_PADRAO = "Darcy Ribeiro"


def campus(unidade: str | None) -> str:
    """Campus a partir da unidade (SIGAA) ou do departamento (SIGRA).

    Os três campi fora do Plano Piloto têm uma faculdade própria, cujo nome
    contém o nome da região ("FACULDADE DO GAMA", "UnB - Faculdade do Gama").
    Toda outra unidade fica no Campus Darcy Ribeiro, como no cadastro oficial
    de cursos (curso_graduacao.csv).
    """
    u = normalizar(unidade)
    for chave, nome in CAMPI.items():
        if chave in u:
            return nome
    return CAMPUS_PADRAO


# ---------------------------------------------------------------- cotas

AMPLA = "Ampla concorrência"
RACIAL_UNB = "Cota racial UnB (negros)"
EP_RENDA_PPI = "Escola pública, baixa renda, PPI"
EP_RENDA = "Escola pública, baixa renda"
EP_PPI = "Escola pública, PPI"
EP = "Escola pública"
INDIGENA = "Indígena"
PCD = "Pessoa com deficiência"
NAO_INFORMADO = "Não informado"

GRUPO_COTA = {
    AMPLA: "Ampla concorrência",
    RACIAL_UNB: "Cota racial UnB",
    EP_RENDA_PPI: "Escola pública (Lei de Cotas)",
    EP_RENDA: "Escola pública (Lei de Cotas)",
    EP_PPI: "Escola pública (Lei de Cotas)",
    EP: "Escola pública (Lei de Cotas)",
    INDIGENA: "Indígena",
    PCD: "Pessoa com deficiência",
    NAO_INFORMADO: "Não informado",
}


def cota(texto: str | None) -> str:
    """Modalidade de cota em 9 categorias comuns aos dois sistemas.

    - SIGRA usa rótulos curtos ("Escola Púb Baixa Renda-PPI", "Negro").
    - SIGAA usa o texto da Lei 12.711/2012 ("Egresso de escola pública,
      renda ... igual ou inferior a 1,5 salários mínimo, auto-declarado preto,
      pardo ou indígena.").
    - "Negro" é a cota racial própria da UnB (desde 2004), diferente da Lei de Cotas.
    - Qualquer menção a deficiência (PcD) ou PSDA vira "Pessoa com deficiência",
      porque essas subcategorias somam poucas dezenas de alunos por curso.
    - "Alta renda" no SIGRA/SIGAA significa "independentemente da renda".
    """
    t = normalizar(texto)
    if not t or t in {"NULL", "[NULL]"}:
        return NAO_INFORMADO
    if t == "UNIVERSAL":
        return AMPLA
    if "DEFICIENCIA" in t or "PCD" in t or "PSDA" in t:
        return PCD
    if "INDIGENA" in t and "ESCOLA" not in t and "EGRESSO" not in t and "PRETO" not in t:
        return INDIGENA
    if t in {"NEGRO", "CANDIDATO NEGRO"}:
        return RACIAL_UNB
    escola = "ESCOLA" in t or "EGRESSO" in t
    if not escola:
        return NAO_INFORMADO
    baixa_renda = "BAIXA RENDA" in t or "1,5" in t
    ppi = ("PPI" in t and "NAO PPI" not in t) or "PRETO" in t
    if baixa_renda and ppi:
        return EP_RENDA_PPI
    if baixa_renda:
        return EP_RENDA
    if ppi:
        return EP_PPI
    return EP


# ---------------------------------------------------------------- forma de ingresso

def forma_ingresso(texto: str | None) -> str:
    """Forma de ingresso em 7 grupos.

    PAS, Vestibular e Enem/Sisu são as três portas de entrada regulares da
    UnB. "Enem UnB" e "Sisu" ficam juntos porque os dois usam a nota do Enem.
    """
    t = normalizar(texto)
    if not t:
        return "Não informado"
    if "AVALIACAO SERIADA" in t:
        return "PAS"
    if "SISU" in t or "ENEM" in t:
        return "Enem/Sisu"
    if t.startswith("VESTIBULAR") or t == "NOVO VESTIBULAR" or "60MAIS" in t:
        return "Vestibular"
    if "TRANSFERENCIA" in t:
        return "Transferência"
    if "DIPLOM" in t:  # SIGRA abrevia: "Portador Diplom Curso Superior"
        return "Portador de diploma"
    if "MUDANCA" in t or "DUPLA" in t or "DUPLO" in t:
        return "Mudança ou segundo curso"
    return "Convênios e outros"


# ---------------------------------------------------------------- raça/cor

def raca_cor(texto: str | None) -> str:
    """Raça/cor nas categorias do IBGE; tudo que não declara vira "Não informado".

    O SIGAA chama de "Negro" o que o IBGE chama de "Preta"; "Remanescente de
    quilombo" não é raça/cor e vira "Não informado" (são 47 pessoas na UnB toda).
    """
    t = normalizar(texto)
    if t.startswith("BRANC"):
        return "Branca"
    if t.startswith("PARD"):
        return "Parda"
    if t.startswith("PRET") or t == "NEGRO":
        return "Preta"
    if t.startswith("AMAREL"):
        return "Amarela"
    if t.startswith("INDIGEN"):
        return "Indígena"
    return "Não informado"


def sexo(texto: str | None) -> str:
    t = normalizar(texto)
    return {"F": "Feminino", "M": "Masculino"}.get(t, "Não informado")


# ---------------------------------------------------------------- idade

def faixa_etaria(data_nascimento: str | None, ano_ingresso: int) -> str:
    """Faixa etária no ano de ingresso. A data de nascimento NÃO sai daqui:
    ela é o quase-identificador mais forte do arquivo original (LGPD)."""
    try:
        ano_nasc = int(str(data_nascimento).strip()[-4:])
    except (TypeError, ValueError):
        return "Não informado"
    idade = ano_ingresso - ano_nasc
    if idade < 10 or idade > 100:
        return "Não informado"
    if idade <= 18:
        return "Até 18 anos"
    if idade <= 20:
        return "19 a 20 anos"
    if idade <= 24:
        return "21 a 24 anos"
    if idade <= 29:
        return "25 a 29 anos"
    return "30 anos ou mais"


# ---------------------------------------------------------------- desfecho

FORMADO = "formado"
EVASAO = "evasao"
TROCA = "troca_de_curso"
ATIVO = "ativo"
TRANCADO = "trancado"
OUTRO = "outro"
DESFECHOS = (FORMADO, EVASAO, TROCA, ATIVO, TRANCADO, OUTRO)

_SIGRA_TROCA = {"NOVO VESTIBULAR", "VESTIBULAR P/OUTRA HABILITACAO", "VESTIBULAR P/MESMA HABILITACAO",
                "MUDANCA DE CURSO", "MUDANCA DE TURNO", "MUDANCA DE HABILITACAO"}
# Saídas que não são decisão de abandonar o curso: o vínculo acaba por
# motivo administrativo ou externo. Ficam fora das taxas de evasão.
_SIGRA_OUTRO = {"ANULACAO DE REGISTRO", "FALECIMENTO", "DESLIGAMENTO POR FORCA DE INTERCAMBIO",
                "DESLIGAMENTO-FORCA DE CONVENIO", "DESLIGAMENTO DECISAO JUDICIAL",
                "CONCLUSAO DE ESTAGIO POS-GRAD", "OUTROS"}


def desfecho_sigra(forma_saida: str | None) -> str:
    """Desfecho de um vínculo do SIGRA a partir da forma de saída.

    - Formatura → formado.
    - Novo vestibular, mudança de curso/turno/habilitação → troca de curso
      (o aluno continua na UnB, em outro curso).
    - Desligamentos por abandono, por não cumprir condição, por reprovar 3
      vezes, jubilamento, voluntário, transferência para outra IES e
      expulsão → evasão do curso.
    - Anulação, falecimento, fim de intercâmbio ou convênio, decisão judicial
      → outro (não entram nas taxas).
    - Sem forma de saída: o SIGRA só guarda quem saiu antes da migração para o
      SIGAA (2020); um vazio aqui é dado faltante → outro.
    """
    t = normalizar(forma_saida)
    t = " ".join(t.replace(" - ", " ").split())
    if t == "FORMATURA":
        return FORMADO
    if t in _SIGRA_TROCA:
        return TROCA
    if not t or t in _SIGRA_OUTRO:
        return OUTRO
    return EVASAO


_SIGAA_NAO_EFETIVADO = {"NAO CADASTRADO", "CADASTRADO", "PRE-CADASTRADO"}


def desfecho_sigaa(status: str | None) -> str | None:
    """Desfecho de um vínculo do SIGAA a partir do status atual.

    Devolve None para quem nunca efetivou a matrícula ("NÃO CADASTRADO",
    "CADASTRADO", "PRÉ-CADASTRADO"): não é ingressante e não entra na coorte.
    "CANCELADO" vira evasão; o coletor depois reclassifica como troca de curso
    quando a mesma pessoa tem um vínculo posterior em outro curso.
    """
    t = normalizar(status)
    if t in _SIGAA_NAO_EFETIVADO:
        return None
    if t in {"CONCLUIDO", "FORMADO"}:
        return FORMADO
    if t == "CANCELADO":
        return EVASAO
    if t.startswith("ATIVO"):
        return ATIVO
    if t == "TRANCADO":
        return TRANCADO
    return OUTRO


PRIORIDADE_STATUS = {FORMADO: 0, TROCA: 1, EVASAO: 2, TRANCADO: 3, ATIVO: 4, OUTRO: 5}


# ---------------------------------------------------------------- tempo

def semestre_de_data(data: str | None) -> tuple[int, int] | None:
    """(ano, período) de uma data dd/mm/aaaa: janeiro a julho = 1, agosto a dezembro = 2."""
    try:
        dia, mes, ano = (int(x) for x in str(data).strip().split("/"))
    except (TypeError, ValueError):
        return None
    return ano, 1 if mes <= 7 else 2


def semestre_de_codigo(codigo: str | None) -> tuple[int, int] | None:
    """(ano, período) de um código AAAAP do SIGRA, como "20182"."""
    c = str(codigo or "").strip()
    if len(c) != 5 or not c.isdigit() or c[4] not in "12":
        return None
    return int(c[:4]), int(c[4])


def semestres_cursados(ano_ingresso: int, saida: tuple[int, int] | None) -> int | None:
    """Semestres do ingresso até a saída, supondo ingresso no 1º semestre.

    Os arquivos só trazem o ANO de ingresso: quem entrou no 2º semestre fica
    com um semestre a mais. É um erro de no máximo 1 semestre, documentado.
    """
    if saida is None:
        return None
    ano, periodo = saida
    n = (ano - ano_ingresso) * 2 + periodo
    return n if 1 <= n <= 40 else None
