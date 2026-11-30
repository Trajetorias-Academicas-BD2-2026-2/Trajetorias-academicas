# Roteiro da defesa (20 minutos, banca técnica e de gestão), 02/12/2026

**Slides:** [`slides-defesa.pdf`](slides-defesa.pdf), com 14 slides na ordem deste roteiro. São gerados por `docs/defesa/gerar_slides.py` com os números do banco, e quem apresenta abre o PDF direto do repositório.

**Regra do roteiro:** cada bloco abre com o que a plataforma permite saber (para a gestão) e fecha com como o número é garantido (para a banca técnica).

**Preparar antes de entrar:**
- `docker compose up -d --build` uns 10 min antes. Conferir `localhost:8080` (portal) e `localhost:8080/fcte.html` (reservas).
- Abas abertas:
  - portal publicado: <https://trajetorias-academicas-bd2-2026-2.github.io/Trajetorias-academicas/>;
  - página de Engenharia de Software (Gama), no portal;
  - catálogo: `…/catalogo/`;
  - terminal na pasta do projeto.
- **Plano B geral:** se o Docker falhar, o portal e o catálogo publicados no Pages e as evidências gravadas (`docs/evidencias/*.txt`) cobrem todas as demonstrações. Nunca improvisar um comando novo ao vivo.

| Tempo | Bloco | Fala (o essencial) | Mostrar | Plano B |
|---|---|---|---|---|
| 0:00–2:00 | **1. A pergunta** | "Cem calouros entram na UnB. Quantos saem de canudo na mão? Em quanto tempo? E nas outras universidades?" Quem pergunta: coordenações e futuros estudantes. O projeto se chama Trajetórias Acadêmicas, e voltou ao nome dele (ADR-0008) | Portal, abertura | Slide 1–2 |
| 2:00–5:00 | **2. A turma de 100** | 128.842 trajetórias reais dos Dados Abertos da UnB, de 2010 a 2024. Nas turmas que já terminaram, **53 colaram grau, 36 deixaram a UnB, 9 trocaram de curso**. Trocar de campus nos botões. **Limite dito em voz alta:** a situação é a de 15/07/2024, e as turmas recentes ainda estão em andamento | Portal, cenas 1, 2 e 4 | Slides 3–4 |
| 5:00–7:00 | **3. O tempo e as cotas** | Só **35 de cada 100** formados pegam o diploma em até 10 semestres; metade leva 12 ou mais (arrastar o controle). Cotistas: 51 de cada 100 colam grau; ampla concorrência, 53. Comparação descritiva | Portal, cenas 3 e 5 | Slide 5 |
| 7:00–9:30 | **4. Fora da UnB (Inep)** | Indicadores de Trajetória do Inep, coortes 2015 e 2016, de todo o país. A UnB forma **47,8%**, contra 42,1% nas federais e 38,4% no Brasil, **mas forma menos no prazo** (23,9% contra 31,6%). **A régua confere:** 47,8% pelo Inep e 48,7% pelos dados da UnB. Abrir Engenharia de Software: 48% na UnB, contra 30% nas federais | Portal, cena 7 e página do curso | Slides 6–7, `inep-comparacao.txt` |
| 9:30–11:30 | **5. A história das reservas (FCTE)** | A outra história do portal: Software foi de 544 para 3.816 lugares guardados (7×), e as outras quatro engenharias caíram de 29% a 74%. Lugar guardado não é aluno | `fcte.html`, cenas 2–4 | Slide 8 |
| 11:30–14:30 | **6. Como o dado chega (engenharia)** | Três lotes versionados com SHA-256 (SIGAA, UnB, Inep), PostgreSQL insert-only, CDC por outbox com MERGE no Delta, dbt com SCD e 72 testes, retry com o banco derrubado, EXPLAIN de 5.721 para 188 buffers. **Ao vivo:** `analytics-tests` | Terminal + catálogo (linhagem) | Slides 9–10, `retry.txt` |
| 14:30–17:00 | **7. Proteção de dados** | O dado de estudante chega pseudonimizado pela UnB, e nós minimizamos na coleta: hash no lugar do código, faixa etária no lugar do nascimento, auxílio como sim/não. **Nenhum grupo com menos de 10 alunos aparece**, e o CI recusa publicar se escapar um. O painel não lê o microdado. **Ao vivo:** `acesso-tests` | Terminal | Slide 11, `trajetorias-supressao.txt` |
| 17:00–18:30 | **8. As decisões** | ADRs 0003 a 0009. Dois gatilhos dispararam na E1; a volta às trajetórias (0008); **a retirada da Pauta (0009)**: os itens eram sobre semestres encerrados, sem oferta prevista para comparar. A opção nula ganhou com número três vezes | Slide do portfólio | Slide 12 |
| 18:30–20:00 | **9. Limites e próximo passo** | Situação de 07/2024; só o ano de ingresso (±1 semestre); o Inep conta troca de curso como desistência; não há ocupação de turma. Próximo passo: lote novo quando a UnB publicar, e a oferta prevista via LAI. Fecho: "um futuro calouro vê, num só lugar, quanto tempo leva e quantos chegam ao fim do curso que escolheu" | Slide final | Slides 13–14 |

**Divisão sugerida:** um apresentador por bloco ou dois, com uma pessoa só no terminal. Ensaiar duas vezes cronometrado. Se passar de 21 min, encurtar o bloco 5; a história das reservas fica para a arguição.

**Comandos ao vivo** (copiar de um arquivo, não digitar):

```bash
docker compose --profile test run --rm --no-deps analytics-tests                     # inclui a supressão das trajetórias
docker compose --profile test run --rm --no-deps acesso-tests                         # painel sem acesso ao microdado
docker compose run --rm --no-deps analytics python /workspace/tests/metricas_consistentes.py
```
