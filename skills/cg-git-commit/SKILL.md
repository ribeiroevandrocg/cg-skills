---
name: cg-git-commit
description: >-
  Criação de commits atômicos padronizados para a ChatGuru: mensagens sempre em inglês no
  imperativo com escopo do arquivo sem extensão (`<type>(<arquivo>): <description>`), checagem
  pré-commit de código residual e proibição estrita de Co-Authored-By ou menções de IA. Use
  sempre que o usuário pedir para commitar alterações, organizar commits atômicos ou gerar
  mensagens de commit no padrão ChatGuru.
---

# ChatGuru Git Commit (`cg-git-commit`)

Skill responsável por inspecionar alterações locais, validar higiene do código e criar commits semânticos atômicos seguindo rigorosamente o padrão de engenharia da ChatGuru.

## ⚡ Model Tiering & Economia de Contexto

- **Modelo Recomendado (`Model: 'flash'` ou `'flash_lite'`):** A inspeção de diffs e geração de commits atômicos é uma tarefa estruturada e determinística. Quando delegada via `invoke_subagent`, utilize sempre `Model: "flash"`.
- **Escopo Estrito de Leitura (Zero-Bloat):**
  - Leia **exclusivamente** a saída de `git status` e `git diff` dos arquivos alterados.
  - **NUNCA** leia arquivos inteiros não modificados nem faça buscas amplas pelo repositório apenas para gerar mensagens de commit.
  - Caso precise pontualmente entender a assinatura ou contexto imediato de um símbolo alterado em projetos indexados (`.codegraph/`), consulte via MCP `codegraph_explore` em vez de abrir o arquivo completo.

---

## Regras Inegociáveis

1. **Idioma e Formato:**
   - **Sempre em inglês**, no modo imperativo, letra minúscula após os dois pontos e **sem ponto final**.
   - Formato: `<type>(<scope_sem_extensao>): <imperative_description>`
   - O `<scope_sem_extensao>` deve ser o nome do arquivo principal modificado sem extensão ou o módulo lógico direto.
   - Exemplos reais validados:
     - `feat(routes_templates): add phone filter support`
     - `fix(filters_bar): resolve selection binding`
     - `refactor(list): remove placeholder button`
2. **Tipos Semânticos Permitidos (`<type>`):**
   - `feat`: Nova funcionalidade ou comportamento.
   - `fix`: Correção de bug ou regressão.
   - `refactor`: Refatoração de código sem alterar comportamento externo.
   - `style`: Ajustes visuais, CSS, formatação ou templates sem impacto lógico.
   - `test`: Adição ou correção de testes automatizados.
   - `chore`: Configurações, dependências ou manutenção interna.
   - `docs`: Documentação Técnica ou de API.
3. **Commits Atômicos:**
   - Agrupe as alterações por responsabilidade única.
   - Nunca misture refatorações desconexas, correções de layout e novas rotas em um único commit massivo se puderem ser separadas por arquivo/responsabilidade.
4. **Proibição de Créditos de IA:**
   - **NUNCA** adicione `Co-Authored-By`, emojis ou qualquer menção a IA/LLM nas mensagens de commit.

---

## Passo a Passo de Execução

### 1. Inspeção e Higiene Pré-Commit
1. Execute `git status` e `git diff` (staged e unstaged) para mapear todas as mudanças.
2. Verifique se há artefatos acidentais nos arquivos modificados:
   - Restos de debug (`print(`, `pdb`, `breakpoint()`, `console.log`, `debugger`).
   - Marcadores de conflito de merge (`<<<<<<<`, `=======`, `>>>>>>>`).
   - Arquivos temporários ou `.env` não rastreados que não deveriam entrar no controle de versão.
3. Se encontrar qualquer problema acima, alerte o usuário antes de realizar o commit.

### 2. Agrupamento e Execução dos Commits
1. Divida os arquivos modificados em unidades lógicas e atômicas.
2. Para cada grupo atômico, execute:
   ```bash
   git add <arquivos_do_grupo> && git commit -m "<type>(<arquivo_sem_extensao>): <imperative_description>"
   ```
3. Ao finalizar, exiba o resumo dos commits gerados (`git log -n <N> --oneline`) para conferência do usuário.
