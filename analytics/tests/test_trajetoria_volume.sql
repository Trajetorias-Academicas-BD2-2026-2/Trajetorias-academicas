-- Volume e cobertura: o fato não encolhe abaixo do lote conhecido (131.563 vínculos em 06/2025),
-- os quatro campi aparecem, e toda coorte de 2010 a 2024 tem ingressantes na UnB.
select 'fato abaixo de 120 mil vínculos' as problema, count(*)::text as detalhe
from {{ ref('fct_vinculos') }} having count(*) < 120000
union all
select 'campus sem curso', c.campus
from (values ('Darcy Ribeiro'), ('Ceilândia'), ('Gama'), ('Planaltina')) as c(campus)
where not exists (select 1 from {{ ref('dim_curso_unb') }} d where d.campus = c.campus)
union all
select 'coorte sem ingressantes', a::text
from generate_series(2010, 2024) a
where not exists (select 1 from {{ ref('mart_trajetoria_coorte') }} m
                  where m.escopo = 'unb' and m.ano_ingresso = a and not m.suprimido)
