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
| Temas | Cada imagem é escrita em duas variantes, com os sufixos `#gh-light-mode-only` / `#gh-dark-mode-only`. `<picture prefers-color-scheme>` foi descartado: na visualização atual de repositórios do GitHub, ele segue o tema do sistema operacional, e não o do GitHub (discussão #210983, out/2026) |
| Celular | Versões compactas de 480 px (hero, toolbox, path, aries, life, colophon) via `<picture>` apenas com `max-width: 600px`, avaliado pelo navegador; fallback para a versão larga |
| Automação | `profile.yml` em dois jobs: `build` (somente leitura; roda o pipeline, os testes e a Snake) e `publish` (escrita; sem checkout e sem código de terceiros). Publica em branches órfãs: `output` (main) e `output-preview` (claude/**). `ci.yml` roda testes e verifica a sincronia dos READMEs. Dependabot mensal |
| Removidos | `cobrinha.yml` (quebrado), cards da Vercel, ícones sem evidência, e-mails e Instagram, layouts D1/D3, divisores em imagem |

## Testes e validações realizados

Localmente:
* 33 testes unitários: contraste, segurança (sem scripts ou recursos externos), primeiro quadro completo, texto ≥ 12 px, limites de tamanho por arquivo e de peso da página, regras do Life (blinker, block, streaming), validação do `profile.toml`, cache do calendário, contribuições privadas, `ctx` nunca exibido, títulos nativos, temas via sufixos, READMEs sincronizados, actions fixadas por SHA, permissões mínimas, cores da Snake iguais às do tema.
* `actionlint` sem avisos; fallback do calendário testado (falha da API com e sem cache).

No GitHub (branch `claude/nice-mendel-qcox3s`):
* `ci` e `profile` verdes nos 3 pushes.
* `output-preview` publicado como um único commit órfão, com 42 SVGs, `calendar.json` e `manifest.json`.
* **Dados reais:** 366 dias, 554 contribuições, das quais 526 privadas (a opção *Include private contributions* já está ativa no perfil), 128 dias ativos, maior sequência de 12 dias. A Snake gerou a grade completa.
* **HTML renderizado pelo GitHub** (API `application/vnd.github.html`): os 28 `<img>` mantêm os sufixos de tema; as 12 fontes `max-width` são preservadas; `<details>` e os 5 títulos com âncoras (`#-about`, `#-activity`, …) estão presentes. O GitHub **remove** `loading="lazy"`, então as duas variantes de tema são baixadas.
* **Peso medido com dados reais:** ≈ 480 kB de SVG no desktop (as duas variantes) e ≈ 360 kB no celular; ≈ 0,7 MB incluindo a seção recolhível.

Ainda depende de olho humano (ver `VALIDATION.md`): troca de tema real no github.com, animações, uso das versões compactas no app e no navegador do celular, e a página de perfil propriamente dita (só existe após o merge).

## Pendências

1. ~~Acesso ao GitHub~~: resolvido; a branch está publicada.
2. **Validação visual no GitHub:** abrir `preview/README.md` na branch e seguir a seção 2 de `docs/VALIDATION.md`.
3. ~~Contribuições privadas~~: já estão ativas (526 de 554).
4. **Ajustes pontuais** após ver a página no GitHub.
5. **Publicação** somente com aprovação: seguir `docs/RELEASE.md` (tag de segurança, remoção dos arquivos temporários, squash merge, rollback).
6. Futuro (fora do escopo): extrair o Game of Life como projeto open source independente (ver o roadmap em `ARCHITECTURE.md`).
