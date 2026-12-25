# Guia de uso

Comece pela [compatibilidade](compatibilidade.md) e pelas [instruções de instalação](https://github.com/alvessantos100/ventoinha-daten#instalação-no-xubuntu).

## Primeira abertura

Procure **Ventoinha Daten** no menu do Xubuntu. A janela usa o tema escuro do aplicativo e o ícone fica na área de indicadores do Xfce. Se preferir abrir só o ícone, use `ventoinha-daten --bandeja`.

| Ação | Onde encontrar |
| --- | --- |
| Consultar a placa | **Atualizar**, na barra de título. O sistema pode solicitar a senha local. |
| Trocar o perfil | Selecione **Forte** ou **Silencioso** na janela ou no menu do ícone. |
| Maximizar e restaurar | Use o botão ao lado do X ou dê dois cliques na barra de título. |
| Voltar à bandeja | Use o X ou Esc. Para abrir novamente, clique no ícone e em **Abrir controles**. |
| Encerrar o aplicativo | Selecione **Sair da bandeja** no menu do ícone. |

## Como interpretar as leituras

A temperatura da CPU é atualizada a cada dois segundos com a janela aberta. O menu da bandeja consulta esse sensor periodicamente. A leitura da ventoinha vem do controlador e mostra o horário da última consulta. No início, a janela pode recuperar a leitura mais recente dos serviços de sistema da inicialização atual.

A rotação demora alguns segundos para acompanhar a troca. Depois de usar **Fn+F5**, clique em **Atualizar** para saber o modo que a placa informa agora. O menu mostra o **modo salvo**, que pode diferir do atual até o próximo salvamento.

## Duas opções independentes

- **Restaurar o último modo** controla os serviços do sistema. Ao desligar normalmente ou suspender, o controlador lê o modo atual, inclusive uma mudança feita pelo teclado. Ao ligar ou retomar, restaura o perfil salvo. Essa preferência afeta o notebook inteiro.
- **Iniciar na barra superior** altera somente a entrada de início automático do usuário atual. Desativar a opção não fecha a janela que já está aberta.

## Terminal

Abra o aplicativo como usuário normal. Os comandos de hardware abaixo pedem acesso administrativo.

```bash
sudo /usr/local/sbin/daten-ventoinha status
sudo /usr/local/sbin/daten-ventoinha forte
sudo /usr/local/sbin/daten-ventoinha silencioso
```

`status` apenas consulta. Os dois comandos seguintes selecionam e salvam o respectivo perfil. Execute o que corresponde à sua escolha.

## Solução de problemas

| Sintoma | O que verificar |
| --- | --- |
| O ícone não aparece | Abra o aplicativo. Confira se o painel do Xfce tem a área de notificações ou o plugin de indicadores. |
| A rotação aparece como um traço | Ainda não há uma amostra disponível. Clique em **Atualizar**. |
| O sistema não pede a senha | Abra o aplicativo na sessão gráfica do Xubuntu e confira o agente do Polkit. |
| A BIOS mudou, a placa foi recusada ou o ACPI está indisponível | Pare a tentativa e use o Fn+F5. Não force o acesso. |
| O perfil não voltou | Veja os registros abaixo. Um desligamento forçado pode interromper o salvamento. |

```bash
systemctl is-enabled daten-ventoinha.service daten-ventoinha-sono.service
journalctl -b -u daten-ventoinha.service -u daten-ventoinha-sono.service --no-pager -n 30
```

O serviço de inicialização usa `oneshot` e pode aparecer como `active (exited)`. O serviço de suspensão normalmente fica inativo entre suspensões. Antes de publicar um erro, remova dados pessoais do trecho relevante.

## Remoção

Escolha o modo que deseja manter e use **Sair da bandeja**. Execute o comando abaixo na pasta do pacote instalado como usuário normal.

```bash
./uninstall.sh
```

A remoção desabilita os serviços, apaga os arquivos do aplicativo, a preferência salva e a entrada de início automático do usuário atual. O programa de remoção só reconhece instalações feitas pelo instalador desta versão. Dependências instaladas pelo gerenciador de pacotes são preservadas.
