# Análise de LGPD do que foi construído (E4, ampliada com as trajetórias)

Esta análise olha artefato por artefato, não só o banco. Para cada dado pessoal, responde: onde está, sob que base legal é tratado, por quanto tempo fica, como é descartado e quem pode ver.

## 1. Inventário

Há dois dados pessoais no projeto:

- **Nome de docente**, que o SIGAA publica na página de turmas (reservas da FCTE, seções 1 a 7).
- **Trajetória de estudante**, desde o ADR-0008: um vínculo por aluno e curso, vindo dos Dados Abertos da UnB, já pseudonimizado pela universidade e minimizado por nós na coleta. Está na **seção 8**.

| Artefato | Onde | Dado pessoal? | Situação depois da E4 |
|---|---|---|---|
| `public.docente.nome` | OLTP | **Sim**: 98 nomes | Mantido só para conferir divergência entre lotes; **coluna bloqueada** para todos os papéis de consumo (V012) |
| `public.turma_docente` | OLTP | Indireto: liga turma a docente por id | Visível só ao dono e ao `auditor_lgpd`, que não vê o nome |
| `data/coleta_publica_2026-09-28/ofertas_por_curso.csv`, coluna `docentes` | Repositório público | **Sim** | Necessário para a carga reprodutível (E1). Ver o que **não** se apaga (seção 5) |
| `evidencias/sigaa_turmas_coleta.json`, `sigaa_oferta_curso.jsonl`, `sigaa_detalhe_FGA0242.json`, `sigaa_detalhes_coleta.jsonl` | Repositório público | **Sim** | Provas da coleta (ADR-0004); mesma situação do CSV |
| Delta `analytical/batch/ofertas` (E2) | Armazenamento analítico | **Era sim** (coluna `docentes`) | **Removido na E4**: agora só `qtd_docentes` (minimização). Não vai para o git (`.gitignore`) |
| Outbox do CDC (`e2_cdc_outbox`), Delta do CDC | Analítico | Não | Captura `reserva_vaga`, `disciplina` e `curriculo_componente`; nenhuma delas tem nome de pessoa |
| Schema `analytics` (marts, fato, métricas) | Analítico | Não | Nenhuma coluna de pessoa (o catálogo marca `dado_pessoal: false` em cada modelo) |
| Painel, `observatorio.json` no Pages | Consumo | Não | Só curso, disciplina, semestre e números |
| Camada vetorial (`ml`) | Analítico | Não | Vetoriza nomes de disciplina e curso |
| `debug/rejeitados.csv`, `debug/divergencias.csv` | Disco local do pipeline | **Pode ter** | Fora do git (`.gitignore`); apagados junto com o ambiente (`docker compose down -v` não os apaga, apague a pasta `debug/`) |
| Evidências em `docs/evidencias/` | Repositório público | Não | A evidência do descarte mostra o nome **mascarado** (só a inicial) |

## 2. Base legal e finalidade

- **Finalidade:** estudo acadêmico sobre a oferta de vagas para os cursos de engenharia da FCTE, na disciplina Sistemas de Banco de Dados 2. O nome do docente **não é necessário** para nenhuma métrica. Ele entra só porque vem na mesma página da reserva e serve para detectar divergência entre lotes.
- **Base legal:**
  - **LGPD, art. 7º, §§ 3º e 4º.** O dado foi tornado manifestamente público pela própria UnB no SIGAA. O tratamento respeita a finalidade, a boa-fé e o interesse público que justificaram a publicação, que é a transparência da oferta acadêmica.
  - **Lei 12.527/2011 (LAI).** A atuação do servidor público, como "quem ministra qual turma", é informação de interesse público.
  - **LGPD, art. 7º, IV (estudos por órgão de pesquisa).** Cabe se o projeto for assumido pela UnB. **Ressalva:** essa base precisa ser confirmada pela universidade e pelo encarregado de dados antes de qualquer uso institucional.
- **O que não fazemos:**
  - não cruzamos o nome do docente com outra base;
  - não publicamos o nome em nenhuma tela;
  - não usamos o nome para avaliar o docente.

## 3. Minimização aplicada no código

| Onde | Antes | Depois (E4) |
|---|---|---|
| Lote Delta da E2 (`ingestion/batch_to_delta.py`) | coluna `docentes` com os nomes | `qtd_docentes` (só a contagem) |
| Painel (`dashboard/app.py`) | conectava como `g2`, que lia tudo | papel `painel`, sem acesso a `public` |
| ETL reverso | conectava como `g2` | papel `etl_reverso` (E4); retirado com a Pauta na V017 (ADR-0009) |
| Auditoria | — | `auditor_lgpd`: conta docentes por id, `permission denied` na coluna `nome` |

Evidência do recorte de coluna: [`e4-acesso.txt`](evidencias/e4-acesso.txt).

## 4. Retenção e descarte

- **Retenção:** até **30/06/2027**, que é o fim da disciplina (31/12/2026) mais 6 meses para eventual revisão de nota.
- **Descarte no banco:** `operations.descartar_dados_pessoais(motivo, true)` (V014) **pseudonimiza** `docente.nome` para `DOCENTE-<id>`.
  - Os vínculos `turma_docente` continuam, com a contagem de docentes por turma, mas sem identificar ninguém.
  - Cada execução é registrada em `operations.descartes`, com quando, quem, motivo e quantas linhas.
  - Com `false`, a função só simula.
- **Demonstração:** [`e4-descarte.txt`](evidencias/e4-descarte.txt). Simulação: 98 nomes. Descarte: 0 nomes reais restantes, 773 vínculos preservados e painel inalterado (22.943 lugares). Para não apagar o banco de desenvolvimento, a demonstração roda numa transação revertida; no fim da retenção, a chamada é a mesma, com COMMIT.
- **Delta do lote:** já não tem nomes. **Delta do CDC:** nunca teve.

## 5. O que **não** se apaga, e o que faríamos

- **O lote e as evidências estão no histórico público do git.** Pseudonimizar o arquivo na `main` não apaga os commits antigos. O descarte completo exige reescrever o histórico (`git filter-repo` no `ofertas_por_curso.csv` e nas evidências JSON) e pedir aos forks e clones que apaguem as cópias.
  - **Decisão da Squad:** não reescrever agora, porque a E1 depende do lote para ser reproduzível e a correção da disciplina usa as tags.
  - **Ao fim da retenção:** substituir o lote por uma versão pseudonimizada, reescrever o histórico e avisar a monitoria. Os passos estão descritos aqui, mas não foram executados.
- **O dado continua público no SIGAA.** A Squad não controla essa fonte. O descarte vale para as nossas cópias.
- **Recarga depois do descarte (corrigido em 30/11):**
    - **O defeito:** quando os nomes no banco viravam `DOCENTE-<id>`, o loader comparava esses pseudônimos com os nomes do lote original. Acusava 732 divergências, recusava a carga e quebrava o pipeline. Pior: gravava os nomes reais no `debug/divergencias.csv`.
    - **A correção:** com docentes pseudonimizados, o loader compara só a quantidade de docentes por turma (`parsing.docentes_conferem`, com teste), e o `divergencias.csv` nunca grava nomes, só quantidades.
    - **Conferido:** depois de um descarte confirmado, a recarga sai como "idêntica (reprocessamento)".

## 6. Risco de reidentificação

Duas bases "inofensivas" podem identificar alguém juntas.

| Combinação | Risco | Mitigação |
|---|---|---|
| Painel (curso, disciplina, semestre) + oferta pública do SIGAA (turma, horário, docente) | Com turma e horário seria possível saber qual docente teve a reserva | O painel **não mostra turma nem horário**, só agregados por curso, disciplina e semestre |
| Disciplina com uma única turma no semestre | Com uma turma só, "disciplina × semestre" aponta para a turma e, com o SIGAA, para o docente | O número é sobre vagas reservadas da turma, que a UnB já publica junto com o nome; **não acrescentamos** informação sobre a pessoa. Não publicamos nada sobre desempenho ou carga do docente |
| Reservas muito pequenas (1–2 vagas) | Em dados de estudantes, valores pequenos permitem reidentificar; aqui não há estudante | Não se aplica a estudantes, porque não há dado deles. Se a plataforma ganhar dado de matrícula, aplicar supressão de células pequenas (k ≥ 5) antes de publicar |
| Delta do lote com nomes + painel | Existia até a E3 | Eliminado na E4 (`qtd_docentes`) |

## 7. Direitos do titular

- **Pedido de acesso, correção ou eliminação de um docente:** ele pode procurar o encarregado de dados da UnB ou a Squad, pelos contatos no repositório.
- **O que fazemos:** pseudonimizar o docente em todas as cópias sob nosso controle, usando a mesma função de descarte filtrada pelo id, e registrar o pedido em `operations.descartes`.
- **Prazo:** 15 dias, por analogia com o art. 19 da LGPD.

## 8. Trajetórias discentes (ADR-0008)

### Inventário

| Artefato | Onde | Dado pessoal? | Tratamento |
|---|---|---|---|
| `data/brutos/trajetorias/SIGRA.csv`, `SIGAA.csv` | Disco local de quem coleta, **fora do git** (`.gitignore`) | **Sim**, pseudonimizado pela UnB: código do aluno, data de nascimento, sexo, raça/cor, cota, curso, desfecho | Só para auditar a coleta; apagar depois de gerar o lote (`rm -r data/brutos/`) |
| `data/brutos/trajetorias/curso_graduacao.csv` | Fora do git | Sim: nome do coordenador de cada curso | O lote descarta a coluna |
| `data/trajetorias_unb_2025-06-17/vinculos.csv.gz` | Repositório | **Pseudonimizado**: hash do vínculo, faixa etária, sexo, raça/cor, cota, curso, desfecho | Sem código da UnB, sem data de nascimento, sem auxílio detalhado |
| `trajetoria.vinculo` | OLTP | Pseudonimizado | Insert-only; schema sem acesso para nenhum papel de consumo; teste falha se surgir coluna de nome, nascimento, CPF ou matrícula |
| `analytics.stg_vinculos`, `analytics.fct_vinculos` | Analítico | Pseudonimizado | **Revogado** do `painel` e dos coordenadores (V016) |
| `mart_trajetoria_coorte`, `mart_trajetoria_recorte`, `dim_curso_unb` | Analítico | Não: agregados com supressão | Grupo com menos de 10 alunos: todos os números nulos |
| Portal, `trajetorias.json` no Pages | Consumo | Não | O CI recusa publicar se algum grupo publicado tiver menos de 10 alunos |

### Base legal e finalidade

- **Base legal:**
  - **LGPD, art. 7º, §§ 3º e 4º:** os dados foram tornados públicos pela UnB no seu portal de Dados Abertos (licença CC-BY), com a finalidade de transparência da gestão acadêmica.
  - **Art. 7º, IV, e art. 11, II, "c" (estudos por órgão de pesquisa):** raça/cor é dado sensível (art. 5º, II). A UnB já publica esse dado, e nós só o usamos de forma agregada. Isso precisa ser confirmado pelo encarregado de dados antes de qualquer uso institucional.
- **Finalidade:** mostrar, por curso, quanto tempo leva para se formar e quantos concluem, saem ou trocam de curso, inclusive por cota, para coordenações e futuros estudantes.
- **O que não fazemos:**
  - não tentamos reidentificar ninguém;
  - não cruzamos com outra base de pessoas (o Inep entra só com agregados por curso);
  - não publicamos microdado;
  - não usamos raça/cor fora dos agregados.

### Minimização aplicada na coleta (`loader/coletar_trajetorias.py`)

| Campo original | No lote | Por quê |
|---|---|---|
| `aluno` (código da UnB) | `id_vinculo` = SHA-256(sal público + sistema + código + curso + ano), 20 caracteres | O lote precisa de uma chave estável para ser insert-only. O sal é público para que qualquer pessoa regenere o mesmo lote (projeto aberto); ver o risco abaixo |
| `data_nascimento` | faixa etária no ingresso (5 faixas) | A data exata é o quase-identificador mais forte; a faixa basta para a análise |
| `bolsa` (uma linha por auxílio) | `assistencia_estudantil` sim/não | O tipo de auxílio revela situação socioeconômica individual |
| `coordenador`, `id_coordenador` (cadastro de cursos) | descartados | Não servem à análise |
| `unidade`, `curso`, `cota`, `sexo`, `raca_cor`, `forma_saida` | mantidos, harmonizados | Necessários para a análise; o risco é tratado na supressão |

### Retenção e descarte

- **Brutos:** apagar depois da coleta. Uma nova coleta baixa de novo do portal da UnB.
- **Lote e banco:** retidos enquanto o projeto existir, porque o dado é público na fonte e o lote reproduz os números.
- **Sal:** se for perdido, os lotes antigos continuam válidos, mas um lote novo terá outros hashes (um lote novo é um retrato novo).

### Risco de reidentificação

| Combinação | Risco | Mitigação |
|---|---|---|
| Curso pequeno + ano + cota + raça (ex.: 2 alunos indígenas de um curso numa coorte) | Alto: alguém da turma reconheceria a pessoa e o desfecho | **Supressão k = 10** em toda contagem e taxa publicada, em todos os recortes. Teste dbt e checagem no CI |
| Lote do repositório + arquivo público da UnB | Ligar cada linha ao código do aluno da UnB recalculando o hash (o sal é público) | **Risco aceito:** a ligação leva a um arquivo que a própria UnB publica, com mais detalhe que o lote; não revela nada novo. Decisão de 30/11, para o projeto ser aberto e reprodutível por qualquer pessoa (ADR-0008) |
| Lote do repositório sozinho (perfil × curso × ano) | Médio: perfis raros em cursos pequenos | O microdado não é lido por nenhum papel de consumo nem aparece no portal. O lote fica no repositório para reproduzir a carga, como o lote das reservas |
| Diferença entre dois recortes publicados (ex.: total − ampla concorrência) | Isolar um grupo pequeno por subtração | Todos os recortes são das mesmas coortes e cada grupo tem k ≥ 10, mas um grupo complementar pequeno pode ser deduzido. **Risco residual aceito:** o dado é aberto pela UnB, com mais detalhe |

## 9. Indicadores de Trajetória do Inep (ADR-0008)

**Não há dado pessoal.** O Inep publica uma linha por curso e coorte, com contagens e taxas agregadas. O lote `data/inep_indicadores_trajetoria/` guarda só isso, e os ZIPs originais ficam fora do git. O Inep não é cruzado com nenhuma base de pessoas: a única ligação é o código do curso (e-MEC) do cadastro da UnB.
