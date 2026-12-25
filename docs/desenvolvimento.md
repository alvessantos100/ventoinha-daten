# Desenvolvimento

## Compilar e verificar

Use Linux, Python 3.11 ou superior, GNU Make, Node.js 22, npm e `desktop-file-utils`. A compilação e os testes não exigem privilégios administrativos.

```bash
git clone https://github.com/alvessantos100/ventoinha-daten.git
cd ventoinha-daten
make build
make test
```

`make build` instala as dependências fixadas em `web/package-lock.json` e cria `dist/painel.html` e `dist/LICENCAS.txt`. A interface inclui a fonte Geist e roda localmente. `make test` verifica o TypeScript, executa os testes Python com hardware simulado e valida os arquivos desktop e a sintaxe dos scripts de instalação.

O comando abaixo testa o controlador sem compilar a janela.

```bash
python3 -m unittest discover -s tests -p 'test_controller.py' -v
```

Para instalar uma compilação local, leia a [matriz de compatibilidade](compatibilidade.md), instale as [dependências de execução](../README.md) e execute `./install.sh --check` e `./install.sh`. Em um notebook incompatível, limite-se aos testes simulados.

## Organização

| Caminho | Função |
| --- | --- |
| [src/app.py](../src/app.py) | Processo sem privilégios, bandeja Ayatana, barra GTK, janela WebKit e autorização via Polkit. |
| [src/controller.py](../src/controller.py) | Identificação da máquina, consulta de sensores, seleção de perfil e preferência persistente. |
| [web/src](https://github.com/alvessantos100/ventoinha-daten/tree/main/web/src) | Interface React e TypeScript, componentes shadcn/ui e estilos. |
| [packaging](../packaging) | Unidades systemd, entradas do Xfce e ícone do aplicativo. |
| [scripts/manage.py](../scripts/manage.py) | Instalação e remoção em caminhos predefinidos. |
| [tests](https://github.com/alvessantos100/ventoinha-daten/tree/main/tests) | Testes com registros simulados e diretórios temporários. |

## Fluxo de uma troca

1. A janela local envia o nome da ação ao aplicativo GTK. O código aceita apenas ações conhecidas.
2. O aplicativo chama o controlador via `pkexec`. A janela continua sem privilégios.
3. O controlador confere a identificação, a interface ACPI, a presença de outros drivers e a consistência das leituras. Uma seleção já ativa não gera outra escrita.
4. Após uma troca, o controlador verifica o estado e salva o nome do perfil por substituição atômica em `/var/lib/daten-ventoinha/perfil`.

## Gerar uma versão

```bash
make build
make release
(cd release && sha256sum -c SHA256SUMS)
```

A versão vem de `web/package.json`. O empacotador usa uma lista explícita de arquivos e horários fixos no arquivo compactado. Anexe o `.tar.gz` e `SHA256SUMS` à versão correspondente no GitHub. Os arquivos de código-fonte gerados pelo GitHub não incluem o painel compilado.
