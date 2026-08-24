# Plano — TUI Ubuntu e organização do projeto

## Escopo

Manter duas interfaces sobre o mesmo pipeline `scribd2pdf.py`:

1. **TUI Ubuntu**: substitui integralmente `cli.py`.
2. **GUI Windows**: permanece empacotada pelo PyInstaller e Inno Setup.

Não haverá uma terceira CLI. O pipeline compartilhado continuará independente das interfaces.

## Requisitos

| ID | Requisito | Verificação |
|---|---|---|
| R1 | Remover a CLI antiga | `cli.py` ausente e README sem instruções da CLI |
| R2 | TUI aceitar URL, destino, idiomas e opção sem OCR | Campos e controles visíveis |
| R3 | Exibir claramente o destino padrão | Campo inicia em `~/Downloads` e rodapé o identifica |
| R4 | Mostrar etapa, progresso e log | Atualização durante `scribd2pdf.download()` |
| R5 | Permitir cancelar | Botão/tecla aciona `scribd2pdf.CANCEL` |
| R6 | Não bloquear a interface durante download | Pipeline executado em worker thread |
| R7 | Preservar instalador Windows | workflow, `gui.py`, spec e Inno Setup continuam funcionais |
| R8 | Documentar as duas versões | README com tabela comparativa e instruções separadas |

## Decisão técnica

**Framework: Textual.**

| Critério | Textual | `curses` (stdlib) |
|---|---|---|
| Campos, botões e foco | Nativos | Implementação manual |
| Worker e atualização segura | API nativa | Filas/polling manual |
| Layout responsivo | CSS declarativo | Cálculo manual |
| Dependência adicional | Sim | Não |
| Código de aplicação | Menor | Maior |

A dependência é justificada porque evita recriar um framework de UI. Não serão criadas abstrações intermediárias: a TUI chamará diretamente o pipeline existente.

## Organização

```text
scribd2pdf.py              pipeline compartilhado
interfaces/
├── tui.py                  aplicação terminal Ubuntu
└── windows.py              GUI Tkinter Windows
build/windows/
├── scribd2pdf.spec         configuração PyInstaller
└── installer.iss           instalador Inno Setup
.github/workflows/
└── windows-release.yml     build, teste e publicação Windows
tests/
└── test_scribd2pdf.py      self-check do pipeline
```

Arquivos de build mudam de lugar, sem duplicação de lógica. O workflow será ajustado aos novos caminhos.

## Execução

1. Reorganizar GUI, build e teste; corrigir imports/caminhos derivados.
2. Remover `cli.py`.
3. Adicionar Textual e implementar a TUI mínima.
4. Adicionar um teste pequeno para estado/configuração da TUI.
5. Atualizar README com comparação e uso.
6. Executar self-checks, validação de imports e `git diff --check`.
7. Criar commits atômicos ao concluir.

## Fora do escopo

- Histórico de downloads persistente.
- Seletor gráfico de diretório no terminal.
- Configuração persistente.
- Alteração do pipeline de captura/OCR.
