# Estado do projeto (temporário, remover no merge)

Branch `claude/nice-mendel-qcox3s`, base `74d8b14` (última `main`). A `main` não foi alterada.

## Decisões tomadas

| Tema | Decisão |
|:--|:--|
| Composição | **D2 · Pipeline narrative**: cabeçalho e cinco seções com títulos nativos do Markdown (About, Toolbox & path, Research & projects, Activity, Behind this page), cada uma com um selo da etapa do pipeline (01 extract … 05 orchestrate) |
| Identidade | Ciano (dados), violeta (IA) e âmbar como destaque único; moldura, cabeçalho e escala tipográfica compartilhados; claro e escuro a partir dos mesmos tokens |
| Cabeçalho | Linha de identidade "data engineering · artificial intelligence · cloud computing" e a frase "Engineering data systems and intelligent solutions." Alternativas registradas no `profile.toml` |
| Profile as Code | Explicado no colophon e em `docs/ARCHITECTURE.md`, não no cabeçalho |
| Toolbox | Grupos por domínio (Data Engineering & Big Data; Cloud Computing & Data Platforms; AI & ML; Software Engineering & Automation; CS Foundations). `ctx` (work/research/academic/familiar) fica apenas no `profile.toml` como governança e não é exibido. Sem níveis de proficiência |
| Trajetória | `git log --graph --topo-order`: sem datas, sem cronologia entre ramos |
| ARIES | Visão conceitual (fontes → sistema multiagente LLM → vigilância One Health), sem dados, resultados ou detalhes internos |
| Projetos | vehicle-parts-graph, Compiler, Rainbow Game of Life, Order picking (coautoria explícita) |
| Calendário | Game of Life com o gradiente da identidade como assinatura; versão arco-íris como link; grade do Airflow e Snake numa seção recolhível, para evitar redundância |
| Celular | Versões compactas de 480 px (hero, toolbox, path, aries, life, colophon) via `<picture media>`, com fallback para a versão larga |
| Automação | `profile.yml` publica em branches órfãs: `output` (main) e `output-preview` (claude/**). `ci.yml` roda testes e verifica a sincronia dos READMEs. Dependabot mensal |
| Removidos | `cobrinha.yml` (quebrado), cards da Vercel, ícones sem evidência, e-mails e Instagram, layouts D1/D3, divisores em imagem |

## Testes realizados (local)

* 32 testes unitários passando: contraste, segurança (sem scripts ou recursos externos), primeiro quadro completo, texto ≥ 12 px, orçamentos de tamanho e de peso da página, regras do Life (blinker, block, streaming), validação do `profile.toml`, cache do calendário, contribuições privadas, `ctx` nunca exibido, títulos nativos, READMEs sincronizados, actions fixadas por SHA, permissões mínimas, cores da Snake iguais às do tema.
* `actionlint` sem avisos nos dois workflows.
* Fallback do calendário: falha da API com e sem cache (usa o cache / falha alto).
* Prévias renderizadas no Chromium: desktop claro e escuro e celular a 390 px.
* Peso das imagens: ≈ 320 kB ao carregar (≈ 460 kB com a seção recolhível aberta).

## Pendências

1. **Acesso ao GitHub (bloqueante).** O push dá HTTP 403. Reconectar o GitHub ou instalar o app do Claude no repositório, ou publicar a partir do bundle (ver `IMPORTAR.md`).
2. **Validação real no GitHub:** seguir `docs/VALIDATION.md` (workflows, renderização, imagens responsivas, `<details>`, temas, celular, dados reais, contribuições privadas, peso).
3. **Contribuições privadas:** ativar *Include private contributions on my profile*, se desejado.
4. **Ajustes pontuais** após ver a página no GitHub.
5. **Merge** somente com aprovação: remover `preview/` e `docs/STATUS.md`; depois do merge, apagar a branch `output-preview`.
6. Futuro (fora do escopo): extrair o Game of Life como projeto open source independente (ver o roadmap em `ARCHITECTURE.md`).
