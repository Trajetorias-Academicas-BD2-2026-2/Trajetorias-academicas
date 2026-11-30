# Catálogo e linhagem: da fonte pública ao consumo (E4)

## Catálogo publicado

O catálogo é o **dbt docs**, publicado junto com o painel em <https://trajetorias-academicas-bd2-2026-2.github.io/Trajetorias-academicas/catalogo/>.

- **Descrição:** toda fonte, modelo, snapshot e coluna têm descrição. O CI roda `tests/catalogo_cobertura.py`, que falha se faltar alguma (160 colunas conferidas).
- **Metadados:** cada item traz `meta` com `dado_pessoal`, `fonte_publica` (página do SIGAA), arquivo do lote e se tem RLS.
- **Exposições:** os consumidores (painel da FCTE, portal das trajetórias, camada vetorial) estão em `analytics/models/exposures.yml`. São o ponto final do grafo de linhagem.
- **Tabelas fora do dbt:** as gravadas pela camada semântica (`metricas_oficiais`, `metricas_definicoes`) entram como *sources*. A fila do ETL reverso saiu na V017 (ADR-0009). Assim, a linhagem não tem buracos.

## Linhagem de ponta a ponta

```mermaid
flowchart LR
    subgraph Fonte pública
        S1[SIGAA · Turmas do curso<br/>campo Vgs Reservadas]
        S2[SIGAA · Estruturas curriculares]
        S3[SIGAA · Catálogo de componentes]
    end
    subgraph Lote versionado
        L1[ofertas_por_curso.csv<br/>SHA-256]
        L2[curso_disciplina_por_curriculo.csv]
        L3[componentes_catalogo.csv]
    end
    subgraph OLTP
        O1[(reserva_vaga)]
        O2[(turma)]
        O3[(curriculo_componente)]
        O4[(disciplina)]
    end
    subgraph Analítico
        A1[stg_reservas]
        A2[fct_reservas]
        A3[snap_disciplina → dim_disciplina]
        A4[mart_cobertura_curriculo]
        A5[[MetricFlow<br/>semantica.yml]]
        A6[(metricas_oficiais)]
    end
    subgraph Consumo
        C1[Painel]
    end
    S1 --> L1 --> O1 & O2
    S2 --> L2 --> O3
    S3 --> L3 --> O4
    O1 & O2 & O3 & O4 --> A1 --> A2
    O4 --> A3
    A2 & A3 --> A4
    A2 & A4 --> A5 --> A6
    A6 --> C1
    L1 -. E2 .-> D1[(Delta do lote)]
    O1 -. E2 CDC .-> D2[(Delta do CDC)]
```

## Seguindo uma coluna do painel até a origem

**"3.816 lugares guardados para Software no 1º semestre de 2026"** (cena 3 do painel):

| Passo | Onde | O que acontece | Como conferir |
|---|---|---|---|
| 1 | Painel, cena 3 | mostra `serie[].vagas_reservadas` de `/api/observatorio` | abrir `observatorio.json` no Pages |
| 2 | `dashboard/app.py`, consulta `serie` | lê `analytics.metricas_oficiais` onde `metrica = 'lugares_guardados'`, `recorte = 'total'` | `SELECT * FROM analytics.metricas_oficiais WHERE metrica='lugares_guardados' AND curso_codigo='FGA_SOFT' AND semestre='2026.1'` |
| 3 | `analytics/semantica.py` | grava o que o MetricFlow devolve | `mf query --metrics lugares_guardados --group-by reserva__curso_codigo,reserva__semestre` |
| 4 | `models/semantic/semantica.yml` | `lugares_guardados` = soma da medida `vagas` com o filtro `obrigatoria = true` | definição versionada (`meta.versao: 1`) |
| 5 | `fct_reservas.vagas_reservadas` | uma linha por turma × curso; `obrigatoria` vem do currículo de referência de 2026.1 | catálogo, coluna `vagas_reservadas` |
| 6 | `stg_reservas` | junta `reserva_vaga`, `turma`, `curso`, `disciplina` e a natureza no currículo de referência | catálogo, linhagem do modelo |
| 7 | `public.reserva_vaga.vagas_reservadas` | carregado pelo `loader/load_to_db.py`, insert-only | `tests/sanity_checks.sql` |
| 8 | `data/coleta_publica_2026-09-28/ofertas_por_curso.csv`, coluna `vagas_reservadas` | arquivo conferido por SHA-256 antes da carga | `SHA256SUMS.txt` |
| 9 | **SIGAA › Turmas do curso › "Vgs Reservadas"** | página pública da UnB, coletada em 28/09/2026 | `evidencias/sigaa_oferta_curso.jsonl` (URL e horário de cada consulta) |

O mesmo caminho vale para a linha "Estruturas de Dados 2: 280 lugares" da lista "Vale conferir" do painel. Ela usa `lugares_guardados` com `recorte = 'disciplina:FGA0030'` (passo 2 → `dashboard/app.py`) e segue igual dali para trás.

**"43 de 55 matérias obrigatórias nunca guardaram lugar" (Eletrônica, cena 6)** segue estes passos:

1. As métricas `obrigatorias_no_curriculo` e `obrigatorias_cobertas` vêm do semantic model `cobertura`.
2. Ele lê `mart_cobertura_curriculo`.
3. O mart vem de `dim_curriculo_componente` (versão de referência) e de `mart_disciplina_semestre`.
4. Esses vêm de `public.curriculo_componente` e `public.curriculo`.
5. Os dois vêm de `curso_disciplina_por_curriculo.csv` e `curriculos.csv`.
6. A origem é **SIGAA › Estruturas curriculares** do curso.

## Linhagem das trajetórias e do Inep (ADR-0008)

```mermaid
flowchart LR
    subgraph Fonte
        U1[Dados Abertos da UnB<br/>SIGRA.csv, SIGAA.csv]
        U2[Cadastro de cursos<br/>curso_graduacao.csv]
        I1[Inep: Indicadores de Trajetória<br/>ZIPs 2015 e 2016]
    end
    subgraph Lote
        L4[(data/trajetorias_unb_2025-06-17<br/>vinculos.csv.gz, cursos.csv)]
        L5[(data/inep_indicadores_trajetoria<br/>curso_coorte.csv.gz)]
    end
    subgraph OLTP
        T1[(trajetoria.vinculo<br/>insert-only por lote)]
        T2[(trajetoria.curso)]
        T3[(inep.curso_coorte)]
    end
    subgraph Analítico
        S1[stg_vinculos] --> F1[fct_vinculos] --> M1[mart_trajetoria_coorte<br/>mart_trajetoria_recorte<br/>mart_trajetoria_tempo]
        D1[dim_curso_unb]
        S2[stg_inep_curso_coorte] --> M2[mart_comparacao_inep<br/>mart_inep_panorama]
    end
    U1 -->|coletar_trajetorias.py<br/>hash, faixa etária| L4
    U2 --> L4
    I1 -->|coletar_inep.py<br/>MD5 conferido| L5
    L4 -->|carregar_trajetorias.py| T1 & T2
    L5 -->|carregar_inep.py| T3
    T1 --> S1
    T2 --> D1
    D1 --> F1
    T3 --> S2
    D1 -->|código e-MEC| M2
    M1 & M2 & D1 --> P[Portal: trajetorias.json]
```

**Seguindo "53 em cada 100 colaram grau" até a origem:**

| Passo | Onde | O que acontece |
|---|---|---|
| 1 | Portal, cena 2 | A turma de 100 é a taxa arredondada pelo maior resto (`cem()` no `index.html`) |
| 2 | `analytics.mart_trajetoria_recorte`, escopo `unb`, dimensão `total` | `taxa_conclusao` = formados ÷ base, nas coortes 2010–2016, com supressão k = 10 (macro `trajetoria_publicar`) |
| 3 | `analytics.fct_vinculos` | Um vínculo por linha, com o desfecho harmonizado e sem a entrada genérica excluída |
| 4 | `trajetoria.vinculo` | Retrato insert-only do lote, carregado com o SHA-256 conferido |
| 5 | `data/trajetorias_unb_2025-06-17/vinculos.csv.gz` | Lote minimizado. O desfecho vem de `desfecho_sigra()` / `desfecho_sigaa()` (`loader/trajetorias_regras.py`, com testes) |
| 6 | Dados Abertos da UnB, `SIGRA.csv` (`forma_saida`) e `SIGAA.csv` (`status_aluno`) | Arquivos de 15/07/2024; o SHA-256 de cada um está no `MANIFESTO.json` do lote |

## Onde cada tipo de dado mora

| Camada | Schema / local | Quem lê | Dado pessoal |
|---|---|---|---|
| Fonte | SIGAA (público) | qualquer pessoa | nome de docente |
| Lote | `data/` no git | quem clona o repositório | nome de docente (ver [LGPD](lgpd.md)) |
| OLTP | `public` | só o dono do banco; `auditor_lgpd` vê `docente.id` | nome de docente (coluna bloqueada) |
| Aberto (E2) | `analytical/` (Delta/Parquet, fora do git) | pipeline | não (`qtd_docentes`) |
| Analítico | `analytics` | `painel` e coordenadores **só do próprio curso** (RLS) | não |
| Operacional | `operations` (acesso por curso, registro de descartes) | dono do banco | não |
| Trajetórias: brutos | `data/brutos/` (fora do git) | quem coleta | pseudonimizado pela UnB, com data de nascimento (apagar depois da coleta) |
| Trajetórias: lote e OLTP | `data/trajetorias_unb_*`, schema `trajetoria` | quem clona; no banco, só o dono | pseudonimizado (hash, faixa etária) |
| Trajetórias: analítico | `analytics.fct_vinculos` (sem acesso do consumo), marts | `painel` só nos marts com supressão k = 10 | não nos marts |
| Inep | `data/inep_indicadores_trajetoria`, schema `inep`, marts | quem clona; `painel` nos marts | não (agregado por curso) |
