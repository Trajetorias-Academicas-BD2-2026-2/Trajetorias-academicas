#!/usr/bin/env bash
# Gera as evidências das trajetórias e do Inep (ADR-0008) em docs/evidencias/.
# Pré-requisito: docker compose up --build (banco carregado e dbt rodado).
#   ./orchestration/evidencias_trajetorias.sh
set -euo pipefail
cd "$(dirname "$0")/.."
EV=docs/evidencias
psql() { docker compose exec -T db psql -U g2 -d ofertas_unb -X -P footer=off "$@"; }
cabecalho() { printf '# %s\n# Gerado por orchestration/evidencias_trajetorias.sh em %s\n\n' "$1" "$(date -u +%Y-%m-%dT%H:%MZ)"; }

{
  cabecalho "Trajetórias: carga do lote minimizado, reprocessamento e insert-only"
  echo '$ sha256sum -c (conferência do lote, como o loader faz)'
  (cd data/trajetorias_unb_2025-06-17 && sha256sum -c SHA256SUMS.txt)
  echo; echo '$ docker compose run --rm --no-deps loader python carregar_trajetorias.py   # segunda execução'
  docker compose run --rm --no-deps loader python carregar_trajetorias.py 2>&1 | grep -v Container
  echo; echo '-- desfecho dos vínculos do lote'
  psql -c "select desfecho, count(*) as vinculos from trajetoria.vinculo group by desfecho order by 2 desc"
  echo '-- insert-only: tentar alterar um vínculo'
  psql -c "update trajetoria.vinculo set desfecho = 'formado' where id_vinculo = (select id_vinculo from trajetoria.vinculo limit 1)" 2>&1 || true
  echo; echo '-- nenhuma coluna que identifique a pessoa no schema trajetoria'
  psql -c "select table_name, string_agg(column_name, ', ' order by ordinal_position) as colunas from information_schema.columns where table_schema = 'trajetoria' and table_name = 'vinculo' group by table_name"
} > $EV/trajetorias-carga.txt

{
  cabecalho "Trajetórias: supressão de grupos com menos de 10 alunos e acesso do painel"
  echo '-- grupos publicados e suprimidos nos marts'
  psql -c "select 'recorte' as mart, count(*) filter (where not suprimido) as publicados, count(*) filter (where suprimido) as suprimidos, min(base) filter (where not suprimido) as menor_base_publicada from analytics.mart_trajetoria_recorte union all select 'coorte', count(*) filter (where not suprimido), count(*) filter (where suprimido), min(base) filter (where not suprimido) from analytics.mart_trajetoria_coorte"
  echo '-- exemplo: um curso com um grupo de cota suprimido (aparece sem número)'
  psql -c "select d.curso_nome, r.categoria, r.suprimido, r.ingressantes, r.taxa_conclusao from analytics.mart_trajetoria_recorte r join analytics.dim_curso_unb d on d.curso_sk = r.escopo_id where r.escopo = 'curso' and r.dimensao = 'grupo_cota' and r.escopo_id = (select x.escopo_id from analytics.mart_trajetoria_recorte x join analytics.dim_curso_unb y on y.curso_sk = x.escopo_id where x.escopo = 'curso' and x.dimensao = 'grupo_cota' and x.suprimido and y.em_cadastro order by y.vinculos desc limit 1) order by r.categoria"
  echo '-- o papel painel lê os marts, mas não o microdado (V016)'
  psql -c "set role painel; select count(*) as linhas_do_mart_lidas_pelo_painel from analytics.mart_trajetoria_recorte;"
  psql -c "set role painel; select count(*) from analytics.fct_vinculos;" 2>&1 | grep -i "permission denied" || true
  echo; echo '$ docker compose --profile test run --rm --no-deps analytics-tests'
  docker compose --profile test run --rm --no-deps analytics-tests 2>&1 | grep -v Container
} > $EV/trajetorias-supressao.txt

{
  cabecalho "Inep: carga dos Indicadores de Trajetória e comparação da UnB"
  echo '$ cat data/inep_indicadores_trajetoria/MANIFESTO.json'
  cat data/inep_indicadores_trajetoria/MANIFESTO.json
  echo; echo '$ docker compose run --rm --no-deps loader python carregar_inep.py   # segunda execução'
  docker compose run --rm --no-deps loader python carregar_inep.py 2>&1 | grep -v Container
  echo; echo '-- panorama: presencial, bacharelado e licenciatura (taxas em %)'
  psql -c "select ano_ingresso as coorte, grupo, cursos, instituicoes, ingressantes, round(taxa_conclusao*100,1) as concluiram, round(taxa_conclusao_no_prazo*100,1) as no_prazo, round(taxa_desistencia*100,1) as desistiram from analytics.mart_inep_panorama where area = 'Todas as áreas' order by 1, ordem"
  echo '-- a régua confere: conclusão da UnB pelo Inep e pelos dados da própria UnB'
  psql -c "select p.ano_ingresso as coorte, round(p.taxa_conclusao*100,1) as unb_pelo_inep, round(c.taxa_conclusao*100,1) as unb_pelos_dados_da_unb from analytics.mart_inep_panorama p join analytics.mart_trajetoria_coorte c on c.escopo = 'unb' and c.ano_ingresso = p.ano_ingresso where p.area = 'Todas as áreas' and p.grupo = 'UnB' order by 1"
  echo '-- cursos da UnB comparados e exemplos (coorte 2016)'
  psql -c "select count(distinct curso_sk) as cursos_da_unb_comparados from analytics.mart_comparacao_inep"
  psql -c "select d.curso_nome, d.campus, m.grupo, m.cursos, round(m.taxa_conclusao*100,1) as concluiram, round(m.taxa_desistencia*100,1) as desistiram from analytics.mart_comparacao_inep m join analytics.dim_curso_unb d using (curso_sk) where m.ano_ingresso = 2016 and d.curso_nome in ('ENGENHARIA DE SOFTWARE', 'MEDICINA', 'DIREITO') and m.comparavel order by 1, 2, m.ordem"
} > $EV/inep-comparacao.txt
echo "evidências gravadas em $EV/"
