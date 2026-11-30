-- Fato das trajetórias. Granularidade: um vínculo aluno–curso (lote mais recente).
-- Não há identificação da pessoa: id_vinculo é hash com sal público, e o lote não traz nome, nascimento nem código da UnB (ADR-0008).
select
    s.id_vinculo,
    d.curso_sk,
    s.campus,
    d.unidade,
    s.ano_ingresso,
    s.coorte_madura,
    s.fonte,
    s.forma_ingresso,
    s.cota,
    s.grupo_cota,
    s.sexo,
    s.raca_cor,
    s.faixa_etaria,
    s.assistencia_estudantil,
    s.desfecho,
    s.ano_saida,
    s.periodo_saida,
    s.saida_aproximada,
    s.semestres_cursados,
    s.lote,
    s.ingerido_em
from {{ ref('stg_vinculos') }} s
join {{ ref('dim_curso_unb') }} d on d.curso_chave = s.curso_chave and d.campus = s.campus
