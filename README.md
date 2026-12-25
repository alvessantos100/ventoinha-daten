<p align="center">
  <img src="docs/img/capa.svg" width="100%" alt="Ventoinha Daten para Xubuntu no DCM3A-4">
</p>

<p align="center">
  <a href="https://github.com/alvessantos100/ventoinha-daten/releases/latest"><img alt="Versão" src="https://img.shields.io/github/v/release/alvessantos100/ventoinha-daten?style=flat-square&color=24b6a4&label=vers%C3%A3o"></a>
  <a href="https://github.com/alvessantos100/ventoinha-daten/actions/workflows/ci.yml"><img alt="Testes" src="https://github.com/alvessantos100/ventoinha-daten/actions/workflows/ci.yml/badge.svg"></a>
  <a href="docs/compatibilidade.md"><img alt="Xubuntu 24.04" src="https://img.shields.io/badge/Xubuntu-24.04-1976b9?style=flat-square&logo=xubuntu&logoColor=white"></a>
  <a href="LICENSE"><img alt="Licença MIT" src="https://img.shields.io/badge/licen%C3%A7a-MIT-465365?style=flat-square"></a>
</p>

<p align="center">
  <a href="https://github.com/alvessantos100/ventoinha-daten/releases/latest"><b>Baixar o aplicativo</b></a> &nbsp; · &nbsp;
  <a href="docs/compatibilidade.md">Compatibilidade</a> &nbsp; · &nbsp;
  <a href="docs/uso.md">Guia de uso</a> &nbsp; · &nbsp;
  <a href="docs/desenvolvimento.md">Desenvolvimento</a>
</p>

O **Ventoinha Daten** coloca os dois modos do <kbd>Fn</kbd> + <kbd>F5</kbd> na barra do Xfce. Escolha **Forte** ou **Silencioso**, acompanhe a temperatura da CPU e consulte a rotação da ventoinha sem sair do Xubuntu.

> [!IMPORTANT]
> Projeto comunitário e experimental para o **Daten DCM3A-4**, placa **DAA4**, BIOS **N.1.00DAT07** e controlador **1.0**. A troca de perfil escreve no controlador do notebook. [Confira o hardware e as limitações](docs/compatibilidade.md) antes de instalar.

<p align="center">
  <img src="docs/img/janela.png" width="520" alt="Janela do Ventoinha Daten no modo Forte, com rotação, temperatura e opções de inicialização">
</p>

<details>
<summary><strong>Ver a janela maximizada</strong></summary>

![Janela maximizada com leituras à esquerda e controles à direita](docs/img/maximizada.png)

</details>

### Como funciona

| No dia a dia | O que o aplicativo faz |
| --- | --- |
| Trabalhando com carga alta | **Forte** seleciona o modo básico do fabricante. O firmware continua ajustando a velocidade. |
| Em uma chamada ou sala silenciosa | **Silencioso** reduz o ruído. A rotação varia com a temperatura. |
| Escolheu pelo teclado | Clique em **Atualizar** para consultar o perfil e a rotação. A temperatura da CPU aparece ao vivo. |
| Vai reiniciar | O aplicativo salva a escolha feita na janela na hora. Ele também consulta o perfil antes de uma suspensão ou de um desligamento normal. |
| Fechou a janela | O controle continua na bandeja. Use **Sair da bandeja** para encerrar. |

### Instalação no Xubuntu

**1. Confira o modelo e as dependências.** Abra um terminal no notebook e compare o resultado com a [tabela de compatibilidade](docs/compatibilidade.md).

```bash
cat /sys/class/dmi/id/{product_name,board_name,bios_version,ec_firmware_release}
```

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 gir1.2-ayatanaappindicator3-0.1 pkexec
```

**2. Baixe os dois arquivos da [versão 1.0.0](https://github.com/alvessantos100/ventoinha-daten/releases/tag/v1.0.0).** Escolha [ventoinha-daten-1.0.0.tar.gz](https://github.com/alvessantos100/ventoinha-daten/releases/download/v1.0.0/ventoinha-daten-1.0.0.tar.gz) e [SHA256SUMS](https://github.com/alvessantos100/ventoinha-daten/releases/download/v1.0.0/SHA256SUMS). Abra um terminal na pasta onde salvou os arquivos.

```bash
sha256sum -c SHA256SUMS && tar -xzf ventoinha-daten-1.0.0.tar.gz
cd ventoinha-daten-1.0.0
./install.sh --check
```

**3. Revise e instale.** O comando anterior confere o modelo e as dependências sem alterar o sistema. Se passou, revise os [arquivos de instalação](scripts/manage.py) e execute como usuário normal.

```bash
./install.sh
ventoinha-daten
```

O instalador pede `sudo` para instalar os arquivos de sistema e validar a leitura ACPI. A primeira inicialização memoriza o perfil atual. O ícone aparece automaticamente no próximo login no Xfce. Guarde a pasta para executar `./uninstall.sh` se quiser remover o aplicativo.

> [!TIP]
> O pacote da versão já contém a interface compilada. Se baixou o código-fonte ou clonou o projeto, siga o [guia de compilação](docs/desenvolvimento.md).

### Conheça o projeto

- [Como usar, consultar pelo terminal e remover](docs/uso.md)
- [Como os perfis foram identificados e testados](docs/compatibilidade.md)
- [Como contribuir e testar sem o notebook](CONTRIBUTING.md)
- [Como comunicar uma falha de segurança](SECURITY.md)

Software independente, sem vínculo com a Daten. Código do projeto sob [licença MIT](LICENSE). Os componentes de terceiros mantêm [suas próprias licenças](THIRD_PARTY.md).
