# Propostas de composição — validação visual

> Pasta temporária para validação. Após a escolha, a composição aprovada vira o `README.md` da raiz e esta pasta é removida.
> As prévias usam **dados de contribuição de exemplo**; em produção, o workflow reconstrói os calendários diariamente a partir do calendário real.

| Proposta | Identidade | Componentes | Paleta (claro / escuro) |
|:--|:--|:--|:--|
| [A · Professional & Editorial](A-professional-editorial.md) | Tipográfica, sóbria, conteúdo em Markdown | Header editorial · tabelas · Snake modernizada · botão LinkedIn | índigo `#4338CA` / `#A5B4FC` sobre neutros do GitHub |
| [B · Data Engineering & AI](B-data-engineering-ai.md) | Grafos, pipelines e IA | Header em rede · stack como plataforma de dados · ARIES · calendário como *Airflow grid* | ciano `#0E7490` / `#22D3EE` + violeta `#6D28D9` / `#A78BFA` |
| [C · Creative & Interactive](C-creative-interactive.md) | Terminal, código e animação | Terminal digitando · Game of Life semeado pelo calendário · carreira como `git log --graph` · seções recolhíveis | magenta `#BE185D` / `#F472B6` + ciano + lima |
| [D · Híbrida (recomendada)](D-hybrid.md) | B como base, estrutura de A, assinatura de C | Header em rede · plataforma · `git log` · ARIES · projetos · Game of Life · Snake (recolhida) | paleta B |

Todos os componentes são SVGs gerados por `profile_pipeline/` (Python), com versões clara e escura via `<picture>`,
fontes embutidas (subset WOFF2), `<title>`/`<desc>` para leitores de tela e `prefers-reduced-motion`.
O conteúdo vem de um único arquivo: [`profile.toml`](../profile.toml).
